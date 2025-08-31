"""
User authentication and profile views for PAS Publication Workflow System.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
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
    EmailVerificationResendForm, ReviewerAvailabilityForm, UserEditForm
)
from .services import (
    UserRegistrationService, UserProfileService, UserManagementService
)
from apps.common.mixins import RoleRequiredMixin
import logging

logger = logging.getLogger('pas')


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
