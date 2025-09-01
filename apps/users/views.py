"""
User authentication and profile views for PAS Publication Workflow System.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView as DjangoLoginView, LogoutView as DjangoLogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.views.generic import (
    CreateView, TemplateView, UpdateView, DetailView, 
    ListView, FormView
)
from django.http import JsonResponse
from django.core.exceptions import PermissionDenied
from django.db.models import Q, Count
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from .models import User, UserProfile, UserActivityLog
from .forms import (
    UserRegistrationForm, QuickRegistrationForm, ProfileCompletionForm,
    EmailVerificationResendForm, ReviewerAvailabilityForm, UserEditForm,
    PASLoginForm, AuthorProfileForm, ReviewerProfileForm, EditorProfileForm,
    AdministratorProfileForm, ExpertiseManagementForm, ProfileVisibilityForm,
    PASPasswordResetForm, PASSetPasswordForm, PasswordResetConfirmForm
)
from .services import (
    UserRegistrationService, UserProfileService, UserManagementService,
    UserAuthenticationService, ProfileService, PasswordResetService
)
from apps.common.mixins import RoleRequiredMixin
import logging

logger = logging.getLogger('pas')


class PASLoginView(DjangoLoginView):
    """
    Custom login view with role-based redirects and enhanced functionality.
    """
    form_class = PASLoginForm
    template_name = 'users/login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        """Get role-based redirect URL after successful login."""
        user = self.request.user
        
        # Get role-based dashboard URL
        dashboard_url = UserAuthenticationService.get_role_based_redirect_url(user)
        
        # Check for next parameter
        next_url = self.get_redirect_url()
        if next_url:
            return next_url
        
        return reverse(dashboard_url)
    
    def form_valid(self, form):
        """Handle successful login."""
        # Get the user before calling parent form_valid
        user = form.get_user()
        username = form.cleaned_data.get('username')
        
        # Validate login attempt
        is_allowed, message = UserAuthenticationService.validate_login_attempt(
            username, self.request
        )
        
        if not is_allowed:
            # Record failed attempt
            UserAuthenticationService.record_login_attempt(
                username, self.request, success=False, 
                failure_reason='too_many_attempts'
            )
            form.add_error(None, message)
            return self.form_invalid(form)
        
        # Handle remember me functionality
        if form.cleaned_data.get('remember_me'):
            self.request.session.set_expiry(86400 * 30)  # 30 days
        else:
            self.request.session.set_expiry(0)  # Browser session
        
        # Call parent form_valid to log the user in
        response = super().form_valid(form)
        
        # Record successful login attempt
        UserAuthenticationService.record_login_attempt(
            username, self.request, success=True
        )
        
        # Handle post-login processing
        UserAuthenticationService.handle_user_login(user, self.request)
        
        # Get login considerations for user feedback
        considerations = UserAuthenticationService.get_login_redirect_considerations(user)
        
        # Add messages for user considerations
        for msg in considerations['messages']:
            messages.info(self.request, msg)
        
        # Success message
        messages.success(
            self.request,
            f"Welcome back, {user.get_full_name() or user.username}!"
        )
        
        logger.info(f"Successful login: {user.username} ({user.role})")
        
        return response
    
    def form_invalid(self, form):
        """Handle login form errors."""
        username = form.data.get('username', 'unknown')
        
        # Determine failure reason from form errors
        failure_reason = 'invalid_credentials'
        if form.non_field_errors():
            error_msg = str(form.non_field_errors()[0]).lower()
            if 'too many' in error_msg:
                failure_reason = 'too_many_attempts'
            elif 'inactive' in error_msg:
                failure_reason = 'account_inactive'
        
        # Record failed login attempt
        UserAuthenticationService.record_login_attempt(
            username, self.request, success=False, 
            failure_reason=failure_reason
        )
        
        logger.warning(f"Login failed for username: {username}, reason: {failure_reason}")
        return super().form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Sign In to PAS Workflow System',
            'subtitle': 'Access your manuscript workflow dashboard',
        })
        return context


class PASLogoutView(DjangoLogoutView):
    """
    Custom logout view with session cleanup and activity logging.
    """
    next_page = reverse_lazy('users:logout_success')
    template_name = 'users/logout_success.html'
    
    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        # Store user info before logout for logging
        user = None
        if request.user.is_authenticated:
            user = request.user
        
        # Call parent dispatch to handle logout
        response = super().dispatch(request, *args, **kwargs)
        
        # Handle post-logout processing if we had a user
        if user:
            UserAuthenticationService.handle_user_logout(user, request)
            messages.success(
                request,
                "You have been successfully logged out. Thank you for using PAS!"
            )
        
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Logged Out',
            'message': 'You have been successfully logged out.',
        })
        return context


class RegisterView(CreateView):
    """
    User registration view with role-specific form handling.
    """
    model = User
    form_class = UserRegistrationForm
    template_name = 'users/register.html'
    success_url = reverse_lazy('users:registration_success')
    
    def dispatch(self, request, *args, **kwargs):
        # Redirect authenticated users
        if request.user.is_authenticated:
            return redirect('dashboard:home')
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        """Handle successful registration."""
        try:
            # Use service layer for registration
            user = UserRegistrationService.register_user(
                form.cleaned_data, 
                request=self.request
            )
            
            messages.success(
                self.request,
                f"Registration successful! Please check your email ({user.email}) "
                f"to verify your account before logging in."
            )
            
            logger.info(f"User registration completed: {user.username}")
            
            # For HTMX requests, return partial template
            if self.request.headers.get('HX-Request'):
                return JsonResponse({
                    'success': True,
                    'redirect': str(self.success_url),
                    'message': 'Registration successful! Please check your email to verify your account.'
                })
            
            return redirect(self.success_url)
            
        except Exception as e:
            logger.error(f"Registration failed: {e}")
            form.add_error(None, f"Registration failed: {str(e)}")
            return self.form_invalid(form)
    
    def form_invalid(self, form):
        """Handle registration form errors."""
        # For HTMX requests, return form with errors
        if self.request.headers.get('HX-Request'):
            return render(self.request, 'users/register_form.html', {'form': form})
        
        return super().form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Register for PAS Workflow System',
            'subtitle': 'Create your account to access the manuscript workflow system',
            'role_descriptions': {
                'author': 'Submit and manage your manuscripts',
                'reviewer': 'Review manuscripts in your expertise area',
                'journal_editor': 'Manage journal operations and initial assessments',
                'section_editor': 'Oversee reviews for specific subject areas',
                'editor_in_chief': 'Make final publication decisions',
                'administrator': 'System administration and user management'
            }
        })
        return context


class RegistrationSuccessView(TemplateView):
    """Registration success page."""
    template_name = 'users/registration_success.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Registration Successful'
        return context


class EmailVerifyView(TemplateView):
    """Email verification view."""
    template_name = 'users/email_verify.html'
    
    def get(self, request, uidb64, token):
        """Handle email verification."""
        success, user, message = UserRegistrationService.verify_email(uidb64, token)
        
        context = {
            'success': success,
            'message': message,
            'user': user,
            'title': 'Email Verification'
        }
        
        if success:
            messages.success(request, message)
            if user and not user.profile_completed:
                messages.info(
                    request, 
                    "Please complete your profile to get the most out of the system."
                )
        else:
            messages.error(request, message)
        
        return render(request, self.template_name, context)


class ResendVerificationView(FormView):
    """Resend email verification view."""
    form_class = EmailVerificationResendForm
    template_name = 'users/resend_verification.html'
    success_url = reverse_lazy('users:resend_verification')
    
    def form_valid(self, form):
        """Handle verification resend."""
        email = form.cleaned_data['email']
        success, message = UserRegistrationService.resend_verification_email(
            email, self.request
        )
        
        if success:
            messages.success(self.request, message)
        else:
            messages.error(self.request, message)
        
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Resend Email Verification'
        return context


class ProfileView(LoginRequiredMixin, DetailView):
    """User profile view."""
    model = User
    template_name = 'users/profile.html'
    context_object_name = 'profile_user'
    
    def get_object(self):
        return self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()
        context.update({
            'title': 'My Profile',
            'recent_activity': user.activity_logs.all()[:10],
            'stats': self._get_user_stats(user),
        })
        return context
    
    def _get_user_stats(self, user):
        """Get user-specific statistics."""
        stats = {'manuscripts_count': 0, 'reviews_count': 0}
        
        # Add role-specific stats
        if user.role == 'author':
            # TODO: Add manuscript count when manuscripts app is implemented
            pass
        elif user.role == 'reviewer':
            # TODO: Add review count when reviews app is implemented
            pass
        
        return stats


class ProfileEditView(LoginRequiredMixin, UpdateView):
    """Edit user profile view."""
    model = User
    template_name = 'users/profile_edit.html'
    fields = [
        'first_name', 'last_name', 'institution', 'department', 
        'position', 'phone', 'expertise_keywords', 'research_areas'
    ]
    success_url = reverse_lazy('users:profile')
    
    def get_object(self):
        return self.request.user
    
    def form_valid(self, form):
        """Handle profile update."""
        messages.success(self.request, "Profile updated successfully!")
        
        # Log profile update
        UserActivityLog.log_activity(
            user=self.request.user,
            action='profile_update',
            description='User profile information updated',
            ip_address=self._get_client_ip(),
            user_agent=self.request.META.get('HTTP_USER_AGENT', '')
        )
        
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Edit Profile'
        return context
    
    def _get_client_ip(self):
        """Get client IP address."""
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = self.request.META.get('REMOTE_ADDR')
        return ip


class ProfileCompleteView(LoginRequiredMixin, FormView):
    """Complete user profile view."""
    form_class = ProfileCompletionForm
    template_name = 'users/profile_complete.html'
    success_url = reverse_lazy('users:profile')
    
    def dispatch(self, request, *args, **kwargs):
        # Redirect if profile is already completed
        if request.user.profile_completed:
            return redirect('users:profile')
        return super().dispatch(request, *args, **kwargs)
    
    def get_form(self, form_class=None):
        """Get form instance with user's profile data."""
        form = super().get_form(form_class)
        
        # Pre-populate form with existing profile data
        if hasattr(self.request.user, 'profile'):
            profile = self.request.user.profile
            form.initial = {
                'bio': profile.bio,
                'website': profile.website,
                'orcid': profile.orcid,
                'google_scholar': profile.google_scholar,
                'linkedin': profile.linkedin,
            }
        
        return form
    
    def form_valid(self, form):
        """Handle profile completion."""
        try:
            UserRegistrationService.complete_profile(
                self.request.user, 
                form.cleaned_data
            )
            
            messages.success(
                self.request,
                "Profile completed successfully! Welcome to the PAS Workflow System."
            )
            
            return super().form_valid(form)
            
        except Exception as e:
            logger.error(f"Profile completion failed: {e}")
            messages.error(self.request, "Failed to complete profile. Please try again.")
            return self.form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Complete Your Profile'
        return context


# Reviewer-specific views
class ReviewerAvailabilityView(LoginRequiredMixin, UpdateView):
    """Reviewer availability management view."""
    model = User
    form_class = ReviewerAvailabilityForm
    template_name = 'users/reviewer_availability.html'
    success_url = reverse_lazy('users:reviewer_availability')
    
    def dispatch(self, request, *args, **kwargs):
        # Only reviewers and section editors can access
        if request.user.role not in ['reviewer', 'section_editor']:
            raise PermissionDenied("Only reviewers can access this page.")
        return super().dispatch(request, *args, **kwargs)
    
    def get_object(self):
        return self.request.user
    
    def form_valid(self, form):
        """Handle availability update."""
        try:
            UserProfileService.update_reviewer_availability(
                self.request.user,
                form.cleaned_data
            )
            
            messages.success(self.request, "Availability settings updated successfully!")
            return super().form_valid(form)
            
        except Exception as e:
            logger.error(f"Availability update failed: {e}")
            messages.error(self.request, "Failed to update availability settings.")
            return self.form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Review Availability Settings',
            'current_reviews': self.request.user.current_review_count(),
        })
        return context


# Admin views
class UserListView(RoleRequiredMixin, ListView):
    """Admin user list view."""
    model = User
    template_name = 'users/user_list.html'
    context_object_name = 'users'
    paginate_by = 25
    required_role = 'administrator'
    
    def get_queryset(self):
        """Get filtered and sorted user list."""
        queryset = User.objects.select_related('profile').annotate(
            activity_count=Count('activity_logs')
        )
        
        # Apply filters
        role_filter = self.request.GET.get('role')
        if role_filter:
            queryset = queryset.filter(role=role_filter)
        
        verified_filter = self.request.GET.get('verified')
        if verified_filter == 'true':
            queryset = queryset.filter(email_verified=True)
        elif verified_filter == 'false':
            queryset = queryset.filter(email_verified=False)
        
        # Apply search
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query) |
                Q(username__icontains=search_query) |
                Q(email__icontains=search_query) |
                Q(institution__icontains=search_query)
            )
        
        # Sort
        sort_by = self.request.GET.get('sort', '-date_joined')
        if sort_by in ['username', 'email', 'role', 'date_joined', '-date_joined']:
            queryset = queryset.order_by(sort_by)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'User Management',
            'role_choices': User.ROLE_CHOICES,
            'current_filters': {
                'role': self.request.GET.get('role', ''),
                'verified': self.request.GET.get('verified', ''),
                'search': self.request.GET.get('search', ''),
                'sort': self.request.GET.get('sort', '-date_joined'),
            },
            'stats': UserManagementService.get_user_statistics(),
        })
        return context


class UserDetailView(RoleRequiredMixin, DetailView):
    """Admin user detail view."""
    model = User
    template_name = 'users/user_detail.html'
    context_object_name = 'profile_user'
    required_role = 'administrator'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()
        context.update({
            'title': f'User Details - {user.get_full_name()}',
            'recent_activity': user.activity_logs.all()[:20],
        })
        return context


class UserEditView(RoleRequiredMixin, UpdateView):
    """Admin user edit view."""
    model = User
    form_class = UserEditForm
    template_name = 'users/user_edit.html'
    required_role = 'administrator'
    
    def get_success_url(self):
        return reverse('users:user_detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        """Handle user update."""
        messages.success(self.request, f"User {self.object.username} updated successfully!")
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Edit User - {self.object.get_full_name()}'
        return context


class ReviewerListView(RoleRequiredMixin, ListView):
    """Reviewer management list view."""
    model = User
    template_name = 'users/reviewer_list.html'
    context_object_name = 'reviewers'
    paginate_by = 20
    required_role = ['section_editor', 'journal_editor', 'editor_in_chief', 'administrator']
    
    def get_queryset(self):
        """Get reviewer list with availability info."""
        return User.objects.filter(role='reviewer').select_related('profile')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Reviewer Management',
            'available_count': User.objects.filter(
                role='reviewer', is_available=True, email_verified=True
            ).count(),
        })
        return context


class ReviewerDetailView(RoleRequiredMixin, DetailView):
    """Reviewer detail view for editors."""
    model = User
    template_name = 'users/reviewer_detail.html'
    context_object_name = 'reviewer'
    required_role = ['section_editor', 'journal_editor', 'editor_in_chief', 'administrator']
    
    def get_queryset(self):
        return User.objects.filter(role='reviewer')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        reviewer = self.get_object()
        context.update({
            'title': f'Reviewer - {reviewer.get_full_name()}',
            'expertise_list': reviewer.get_expertise_list(),
            'current_reviews': reviewer.current_review_count(),
            'can_accept_reviews': reviewer.can_accept_review(),
        })
        return context


# Profile Management Views
class ProfileDetailView(LoginRequiredMixin, DetailView):
    """
    Display comprehensive user profile with analytics and completion status.
    """
    model = User
    template_name = 'users/profile_detail.html'
    context_object_name = 'profile_user'
    
    def get_object(self):
        """Get current user's profile."""
        return self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()
        
        # Get profile analytics and completion
        analytics = ProfileService.get_profile_analytics(user)
        completion = ProfileService.calculate_completion_percentage(user)
        
        context.update({
            'title': 'My Profile',
            'analytics': analytics,
            'completion': completion,
            'recent_activity': user.activity_logs.all()[:10],
            'expertise_list': user.get_expertise_list(),
            'research_areas_list': user.research_areas.split(',') if user.research_areas else [],
            'can_edit': True,  # User can always edit their own profile
        })
        
        # Add role-specific context
        if user.role == 'reviewer':
            context.update({
                'current_reviews': user.current_review_count(),
                'max_reviews': user.max_concurrent_reviews,
                'can_accept_reviews': user.can_accept_review(),
            })
        
        return context


class ProfileUpdateView(LoginRequiredMixin, FormView):
    """
    Role-specific profile update view with comprehensive form handling.
    """
    template_name = 'users/profile_update.html'
    success_url = reverse_lazy('users:profile_detail')
    
    def get_form_class(self):
        """Get role-specific form class."""
        role_forms = {
            'author': AuthorProfileForm,
            'reviewer': ReviewerProfileForm,
            'journal_editor': EditorProfileForm,
            'section_editor': EditorProfileForm,
            'editor_in_chief': EditorProfileForm,
            'administrator': AdministratorProfileForm,
        }
        return role_forms.get(self.request.user.role, AuthorProfileForm)
    
    def get_form_kwargs(self):
        """Pass user to form."""
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        """Handle profile update with service layer."""
        try:
            # Use ProfileService to update profile
            result = ProfileService.update_profile_by_role(
                self.request.user, 
                form.cleaned_data
            )
            
            if result['success']:
                messages.success(self.request, ' '.join(result['messages']))
                
                # For HTMX requests, return JSON response
                if self.request.headers.get('HX-Request'):
                    return JsonResponse({
                        'success': True,
                        'message': ' '.join(result['messages']),
                        'completion_percentage': result.get('completion_percentage', 0),
                        'updated_fields': result['updated_fields']
                    })
            else:
                messages.error(self.request, ' '.join(result['messages']))
                return self.form_invalid(form)
                
        except Exception as e:
            logger.error(f"Profile update failed for {self.request.user.username}: {e}")
            messages.error(self.request, "Profile update failed. Please try again.")
            return self.form_invalid(form)
        
        return super().form_valid(form)
    
    def form_invalid(self, form):
        """Handle form validation errors."""
        if self.request.headers.get('HX-Request'):
            return render(self.request, 'users/profile_update_form.html', {
                'form': form,
                'user': self.request.user
            })
        return super().form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        completion = ProfileService.calculate_completion_percentage(user)
        
        context.update({
            'title': 'Update Profile',
            'user': user,
            'completion': completion,
            'role_display': user.get_role_display(),
        })
        return context


class ExpertiseManagementView(LoginRequiredMixin, FormView):
    """
    Manage research areas and expertise keywords with AI suggestions.
    """
    form_class = ExpertiseManagementForm
    template_name = 'users/expertise_management.html'
    success_url = reverse_lazy('users:expertise_management')
    
    def dispatch(self, request, *args, **kwargs):
        """Only allow authors and reviewers."""
        if request.user.role not in ['author', 'reviewer']:
            messages.error(request, "Expertise management is only available for authors and reviewers.")
            return redirect('users:profile_detail')
        return super().dispatch(request, *args, **kwargs)
    
    def get_form_kwargs(self):
        """Pass user to form."""
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        """Handle expertise update."""
        try:
            # Use ProfileService to manage expertise
            result = ProfileService.manage_expertise(
                self.request.user,
                form.cleaned_data.get('research_areas', []),
                form.cleaned_data.get('expertise_keywords', '')
            )
            
            if result['success']:
                messages.success(
                    self.request, 
                    f"Updated {len(result['research_areas'])} research areas and "
                    f"{len(result['expertise_keywords'])} keywords successfully."
                )
                
                # For HTMX requests
                if self.request.headers.get('HX-Request'):
                    return JsonResponse({
                        'success': True,
                        'message': 'Expertise updated successfully.',
                        'suggestions': result['suggestions'],
                        'research_areas': result['research_areas'],
                        'expertise_keywords': result['expertise_keywords']
                    })
            
        except Exception as e:
            logger.error(f"Expertise update failed for {self.request.user.username}: {e}")
            messages.error(self.request, f"Expertise update failed: {str(e)}")
            return self.form_invalid(form)
        
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get AI suggestions
        suggestions = []
        if user.expertise_keywords:
            suggestions = ProfileService._generate_keyword_suggestions(
                user, 
                user.get_expertise_list()
            )
        
        context.update({
            'title': 'Manage Expertise',
            'user': user,
            'suggestions': suggestions,
            'current_keywords': user.get_expertise_list(),
            'research_areas_list': user.research_areas.split(',') if user.research_areas else [],
        })
        return context


class ReviewerAvailabilityManagementView(LoginRequiredMixin, FormView):
    """
    Comprehensive reviewer availability and workload management.
    """
    form_class = ReviewerAvailabilityForm
    template_name = 'users/reviewer_availability_management.html'
    success_url = reverse_lazy('users:reviewer_availability_management')
    
    def dispatch(self, request, *args, **kwargs):
        """Only allow reviewers and section editors."""
        if request.user.role not in ['reviewer', 'section_editor']:
            raise PermissionDenied("Only reviewers can access availability settings.")
        return super().dispatch(request, *args, **kwargs)
    
    def get_form_kwargs(self):
        """Initialize form with current user data."""
        kwargs = super().get_form_kwargs()
        kwargs['instance'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        """Handle availability update."""
        try:
            # Save availability settings
            form.save()
            
            # Log the update
            UserActivityLog.log_activity(
                user=self.request.user,
                action='profile_update',
                description='Updated reviewer availability settings'
            )
            
            messages.success(self.request, "Availability settings updated successfully!")
            
            # For HTMX requests
            if self.request.headers.get('HX-Request'):
                return JsonResponse({
                    'success': True,
                    'message': 'Availability updated successfully.',
                    'is_available': form.cleaned_data['is_available'],
                    'max_concurrent_reviews': form.cleaned_data['max_concurrent_reviews']
                })
            
        except Exception as e:
            logger.error(f"Availability update failed for {self.request.user.username}: {e}")
            messages.error(self.request, "Failed to update availability settings.")
            return self.form_invalid(form)
        
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        context.update({
            'title': 'Reviewer Availability',
            'user': user,
            'current_reviews': user.current_review_count(),
            'can_accept_reviews': user.can_accept_review(),
            'workload_status': self._get_workload_status(user),
        })
        return context
    
    def _get_workload_status(self, user):
        """Calculate workload status."""
        current = user.current_review_count()
        maximum = user.max_concurrent_reviews
        
        if current == 0:
            return {'status': 'available', 'message': 'No active reviews'}
        elif current < maximum:
            return {
                'status': 'partial', 
                'message': f'{current} of {maximum} review slots used'
            }
        else:
            return {'status': 'full', 'message': 'At maximum capacity'}


class ProfileCompletionView(LoginRequiredMixin, TemplateView):
    """
    Guide users through profile completion with role-specific requirements.
    """
    template_name = 'users/profile_completion.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        completion = ProfileService.calculate_completion_percentage(user)
        
        context.update({
            'title': 'Complete Your Profile',
            'user': user,
            'completion': completion,
            'progress_percentage': completion['percentage'],
            'missing_fields': completion['missing_fields'],
            'completed_fields': completion['completed_fields'],
            'role_requirements': completion['role_specific_requirements'],
            'next_steps': self._get_next_steps(user, completion),
        })
        return context
    
    def _get_next_steps(self, user, completion):
        """Generate next steps based on completion status."""
        steps = []
        
        if completion['percentage'] < 50:
            steps.append({
                'title': 'Complete Basic Information',
                'description': 'Fill in your name, institution, and contact details.',
                'url': reverse('users:profile_update'),
                'priority': 'high'
            })
        
        if user.role in ['author', 'reviewer'] and 'expertise_keywords' in completion['missing_fields']:
            steps.append({
                'title': 'Add Expertise Keywords',
                'description': 'Define your research areas and expertise for better matching.',
                'url': reverse('users:expertise_management'),
                'priority': 'high'
            })
        
        if not user.email_verified:
            steps.append({
                'title': 'Verify Email Address',
                'description': 'Check your email and click the verification link.',
                'url': reverse('users:resend_verification'),
                'priority': 'critical'
            })
        
        if user.role == 'reviewer' and user.max_concurrent_reviews == 3:
            steps.append({
                'title': 'Set Review Availability',
                'description': 'Configure your review workload preferences.',
                'url': reverse('users:reviewer_availability_management'),
                'priority': 'medium'
            })
        
        return steps


class ProfileAnalyticsView(LoginRequiredMixin, TemplateView):
    """
    Display profile analytics and insights for the user.
    """
    template_name = 'users/profile_analytics.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        analytics = ProfileService.get_profile_analytics(user)
        
        # Get activity timeline
        recent_activity = UserActivityLog.objects.filter(
            user=user,
            action__in=['profile_update', 'email_verified', 'login']
        ).order_by('-timestamp')[:20]
        
        # Group activity by date for timeline
        activity_timeline = {}
        for activity in recent_activity:
            date_key = activity.timestamp.date()
            if date_key not in activity_timeline:
                activity_timeline[date_key] = []
            activity_timeline[date_key].append(activity)
        
        context.update({
            'title': 'Profile Analytics',
            'user': user,
            'analytics': analytics,
            'activity_timeline': activity_timeline,
            'suggestions': analytics.get('suggestions', []),
        })
        return context


# HTMX partial views for dynamic updates
class ProfileCompletionProgressView(LoginRequiredMixin, TemplateView):
    """
    Return profile completion progress for HTMX updates.
    """
    template_name = 'users/partials/completion_progress.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        completion = ProfileService.calculate_completion_percentage(self.request.user)
        context.update({
            'completion': completion,
            'user': self.request.user
        })
        return context


class ExpertiseKeywordSuggestionsView(LoginRequiredMixin, TemplateView):
    """
    Return AI-generated keyword suggestions for HTMX requests.
    """
    template_name = 'users/partials/keyword_suggestions.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get suggestions based on current keywords
        current_keywords = user.get_expertise_list()
        suggestions = ProfileService._generate_keyword_suggestions(user, current_keywords)
        
        context.update({
            'suggestions': suggestions,
            'user': user
        })
        return context


# Password Reset Views
class PASPasswordResetView(FormView):
    """
    Custom password reset view with enhanced security and rate limiting.
    """
    form_class = PASPasswordResetForm
    template_name = 'users/password_reset.html'
    success_url = reverse_lazy('users:password_reset_done')
    
    def dispatch(self, request, *args, **kwargs):
        # Redirect authenticated users
        if request.user.is_authenticated:
            messages.info(request, "You are already logged in. To change your password, use the profile settings.")
            return redirect('users:password_change')
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        """Handle password reset request."""
        email = form.cleaned_data['email']
        
        try:
            success, message, user = PasswordResetService.initiate_reset(
                email, 
                request=self.request
            )
            
            if success:
                messages.success(self.request, message)
                logger.info(f"Password reset initiated for email: {email}")
            else:
                messages.error(self.request, message)
                logger.warning(f"Password reset failed for email: {email}")
            
            # Always redirect to success page for security (don't reveal if email exists)
            return super().form_valid(form)
            
        except Exception as e:
            logger.error(f"Password reset error: {e}", exc_info=True)
            messages.error(
                self.request, 
                "An error occurred while processing your request. Please try again later."
            )
            return self.form_invalid(form)
    
    def form_invalid(self, form):
        """Handle form errors."""
        # For HTMX requests, return form with errors
        if self.request.headers.get('HX-Request'):
            return render(self.request, 'users/password_reset_form.html', {'form': form})
        
        return super().form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Reset Your Password',
            'subtitle': 'Enter your email address and we\'ll send you a link to reset your password',
        })
        return context


class PASPasswordResetDoneView(TemplateView):
    """Password reset email sent confirmation."""
    template_name = 'users/password_reset_done.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Password Reset Email Sent',
            'message': (
                'We have sent you an email with instructions to reset your password. '
                'Please check your inbox and follow the link to complete the process.'
            ),
        })
        return context


class PASPasswordResetConfirmView(FormView):
    """
    Custom password reset confirmation view with token validation.
    """
    form_class = PASSetPasswordForm
    template_name = 'users/password_reset_confirm.html'
    success_url = reverse_lazy('users:password_reset_complete')
    
    def dispatch(self, request, *args, **kwargs):
        """Validate token before showing form."""
        self.uidb64 = kwargs.get('uidb64')
        self.token = kwargs.get('token')
        
        # Validate token and get user
        self.valid_link, self.user, self.message = PasswordResetService.validate_token(
            self.uidb64, self.token
        )
        
        if not self.valid_link:
            logger.warning(f"Invalid password reset token accessed: {self.uidb64}/{self.token}")
            # Redirect to invalid token page
            return self.render_to_response(self.get_context_data(
                form=None,
                valid_link=False,
                error_message=self.message
            ))
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_form_kwargs(self):
        """Pass user to form."""
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.user
        return kwargs
    
    def form_valid(self, form):
        """Handle password reset completion."""
        new_password = form.cleaned_data['new_password1']
        
        try:
            success, message = PasswordResetService.complete_reset(
                self.user, 
                new_password, 
                request=self.request
            )
            
            if success:
                messages.success(self.request, message)
                logger.info(f"Password reset completed for user: {self.user.username}")
                
                # For HTMX requests
                if self.request.headers.get('HX-Request'):
                    return JsonResponse({
                        'success': True,
                        'message': message,
                        'redirect': str(self.success_url)
                    })
                
                return super().form_valid(form)
            else:
                messages.error(self.request, message)
                return self.form_invalid(form)
                
        except Exception as e:
            logger.error(f"Password reset completion error: {e}", exc_info=True)
            messages.error(
                self.request,
                "An error occurred while resetting your password. Please try again or request a new reset link."
            )
            return self.form_invalid(form)
    
    def form_invalid(self, form):
        """Handle form validation errors."""
        if self.request.headers.get('HX-Request'):
            return render(self.request, 'users/password_reset_confirm_form.html', {
                'form': form,
                'valid_link': self.valid_link,
                'user': self.user
            })
        
        return super().form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Set New Password',
            'subtitle': 'Create a strong password for your account',
            'valid_link': self.valid_link,
            'user': self.user,
            'error_message': getattr(self, 'message', None) if not self.valid_link else None,
        })
        return context


class PASPasswordResetCompleteView(TemplateView):
    """Password reset completion success page."""
    template_name = 'users/password_reset_complete.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Password Reset Complete',
            'message': (
                'Your password has been successfully reset. You can now log in '
                'to your account using your new password.'
            ),
        })
        return context


class SecurityDashboardView(LoginRequiredMixin, TemplateView):
    """
    Security dashboard for users to manage their account security.
    """
    template_name = 'users/security_dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get security information
        security_info = UserAuthenticationService.get_account_security_info(user)
        
        # Get recent activity
        recent_activity = UserActivityLog.objects.filter(
            user=user,
            action__in=['login', 'login_failed', 'password_reset', 'password_change']
        ).order_by('-timestamp')[:20]
        
        context.update({
            'title': 'Account Security',
            'security_info': security_info,
            'recent_activity': recent_activity,
            'user': user,
        })
        return context


# Admin Password Reset Views
class AdminPasswordResetStatsView(RoleRequiredMixin, TemplateView):
    """
    Admin view for password reset statistics and monitoring.
    """
    template_name = 'users/admin_password_reset_stats.html'
    required_role = 'administrator'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get password reset statistics
        reset_stats = PasswordResetService.get_reset_statistics()
        
        # Get recent password reset activities
        recent_resets = UserActivityLog.objects.filter(
            action='password_reset'
        ).select_related('user').order_by('-timestamp')[:50]
        
        context.update({
            'title': 'Password Reset Statistics',
            'reset_stats': reset_stats,
            'recent_resets': recent_resets,
        })
        return context
