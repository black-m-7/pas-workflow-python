"""
User management services for PAS Publication Workflow System.
"""

from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.contrib.sites.models import Site
from .models import User, UserProfile, UserActivityLog, LoginAttempt
import logging
import secrets
import string

logger = logging.getLogger('pas')

User = get_user_model()


class UserRegistrationService:
    """
    Service for handling user registration and account setup.
    """
    
    @staticmethod
    @transaction.atomic
    def register_user(form_data, request=None):
        """
        Register a new user with proper validation and setup.
        
        Args:
            form_data (dict): Validated form data from registration form
            request (HttpRequest, optional): HTTP request object for logging
            
        Returns:
            User: The created user instance
            
        Raises:
            ValidationError: If registration data is invalid
        """
        try:
            # Create user from form data
            user = User.objects.create_user(
                username=form_data['username'],
                email=form_data['email'],
                password=form_data['password1'],
                first_name=form_data['first_name'],
                last_name=form_data['last_name'],
                role=form_data['role'],
                institution=form_data['institution'],
                department=form_data.get('department', ''),
                position=form_data.get('position', ''),
                phone=form_data.get('phone', ''),
                expertise_keywords=form_data.get('expertise_keywords', ''),
                research_areas=form_data.get('research_areas', ''),
            )
            
            # Set role-specific defaults
            if form_data['role'] == 'reviewer':
                user.max_concurrent_reviews = form_data.get('max_concurrent_reviews', 3)
                user.is_available = True
            
            # User starts inactive until email verification
            user.is_active = True  # Allow login but mark email as unverified
            user.email_verified = False
            user.save()
            
            # Create user profile
            UserProfile.objects.create(user=user)
            
            # Log registration activity
            if request:
                UserActivityLog.log_activity(
                    user=user,
                    action='register',
                    description=f'User registered with role: {form_data["role"]}',
                    ip_address=UserRegistrationService._get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
            
            # Send verification email
            UserRegistrationService.send_verification_email(user, request)
            
            logger.info(f"User registration successful: {user.username} ({user.email})")
            return user
            
        except Exception as e:
            logger.error(f"User registration failed: {e}", exc_info=True)
            raise ValidationError(f"Registration failed: {str(e)}")
    
    @staticmethod
    def send_verification_email(user, request=None):
        """
        Send email verification link to user.
        
        Args:
            user (User): User instance to send verification email to
            request (HttpRequest, optional): HTTP request for building absolute URL
        """
        try:
            # Generate verification token
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            
            # Get current site
            current_site = Site.objects.get_current() if request else Site.objects.first()
            
            # Build verification URL
            verification_url = f"http://{current_site.domain}/users/verify-email/{uid}/{token}/"
            if request:
                verification_url = request.build_absolute_uri(f'/users/verify-email/{uid}/{token}/')
            
            # Render email templates
            subject = f"Verify your email for {current_site.name}"
            
            html_message = render_to_string('users/emails/email_verification.html', {
                'user': user,
                'site_name': current_site.name,
                'verification_url': verification_url,
                'expiration_hours': 24,
            })
            
            plain_message = render_to_string('users/emails/email_verification.txt', {
                'user': user,
                'site_name': current_site.name,
                'verification_url': verification_url,
                'expiration_hours': 24,
            })
            
            # Send email
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )
            
            logger.info(f"Verification email sent to: {user.email}")
            
        except Exception as e:
            logger.error(f"Failed to send verification email to {user.email}: {e}")
            raise
    
    @staticmethod
    def verify_email(uidb64, token):
        """
        Verify user email with token.
        
        Args:
            uidb64 (str): Base64 encoded user ID
            token (str): Verification token
            
        Returns:
            tuple: (success: bool, user: User|None, message: str)
        """
        try:
            # Decode user ID
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
            
            # Check if already verified
            if user.email_verified:
                return False, user, "Email address is already verified."
            
            # Verify token
            if default_token_generator.check_token(user, token):
                user.email_verified = True
                user.save(update_fields=['email_verified'])
                
                # Log verification activity
                UserActivityLog.log_activity(
                    user=user,
                    action='email_verified',
                    description='Email address verified successfully'
                )
                
                logger.info(f"Email verification successful: {user.email}")
                return True, user, "Email address verified successfully."
            else:
                logger.warning(f"Invalid verification token for user: {user.email}")
                return False, user, "Verification link is invalid or has expired."
                
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            logger.warning(f"Invalid verification attempt with uidb64: {uidb64}")
            return False, None, "Invalid verification link."
    
    @staticmethod
    def resend_verification_email(email, request=None):
        """
        Resend verification email to user.
        
        Args:
            email (str): User's email address
            request (HttpRequest, optional): HTTP request object
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            user = User.objects.get(email=email)
            
            if user.email_verified:
                return False, "Email address is already verified."
            
            UserRegistrationService.send_verification_email(user, request)
            return True, "Verification email sent successfully."
            
        except User.DoesNotExist:
            logger.warning(f"Verification resend attempted for non-existent email: {email}")
            return False, "No account found with this email address."
        except Exception as e:
            logger.error(f"Failed to resend verification email: {e}")
            return False, "Failed to send verification email. Please try again later."
    
    @staticmethod
    def complete_profile(user, profile_data):
        """
        Complete user profile with additional information.
        
        Args:
            user (User): User instance
            profile_data (dict): Profile completion data
            
        Returns:
            UserProfile: Updated profile instance
        """
        try:
            profile = user.profile
            
            # Update profile fields
            for field, value in profile_data.items():
                setattr(profile, field, value)
            
            profile.save()
            
            # Mark profile as completed
            user.profile_completed = True
            user.save(update_fields=['profile_completed'])
            
            logger.info(f"Profile completed for user: {user.username}")
            return profile
            
        except Exception as e:
            logger.error(f"Failed to complete profile for {user.username}: {e}")
            raise
    
    @staticmethod
    def _get_client_ip(request):
        """Get client IP address from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class UserProfileService:
    """
    Service for managing user profiles and settings.
    """
    
    @staticmethod
    def update_profile(user, profile_data, user_data=None):
        """
        Update user profile and basic user information.
        
        Args:
            user (User): User instance to update
            profile_data (dict): Profile data to update
            user_data (dict, optional): Basic user data to update
            
        Returns:
            tuple: (user: User, profile: UserProfile)
        """
        try:
            with transaction.atomic():
                # Update basic user information
                if user_data:
                    for field, value in user_data.items():
                        if hasattr(user, field):
                            setattr(user, field, value)
                    user.save()
                
                # Update profile
                profile = user.profile
                for field, value in profile_data.items():
                    if hasattr(profile, field):
                        setattr(profile, field, value)
                profile.save()
                
                logger.info(f"Profile updated for user: {user.username}")
                return user, profile
                
        except Exception as e:
            logger.error(f"Failed to update profile for {user.username}: {e}")
            raise
    
    @staticmethod
    def update_reviewer_availability(user, availability_data):
        """
        Update reviewer availability and capacity settings.
        
        Args:
            user (User): Reviewer user instance
            availability_data (dict): Availability settings
            
        Returns:
            User: Updated user instance
        """
        if user.role not in ['reviewer', 'section_editor']:
            raise ValidationError("Only reviewers can update availability settings.")
        
        try:
            # Update availability fields
            user.is_available = availability_data.get('is_available', user.is_available)
            user.max_concurrent_reviews = availability_data.get('max_concurrent_reviews', user.max_concurrent_reviews)
            user.expertise_keywords = availability_data.get('expertise_keywords', user.expertise_keywords)
            user.research_areas = availability_data.get('research_areas', user.research_areas)
            
            user.save(update_fields=[
                'is_available', 'max_concurrent_reviews', 'expertise_keywords', 'research_areas'
            ])
            
            logger.info(f"Reviewer availability updated for: {user.username}")
            return user
            
        except Exception as e:
            logger.error(f"Failed to update reviewer availability for {user.username}: {e}")
            raise


class ProfileService:
    """
    Comprehensive service for profile management and expertise handling.
    """
    
    @staticmethod
    def calculate_completion_percentage(user):
        """
        Calculate profile completion percentage based on role requirements.
        
        Args:
            user (User): User instance
            
        Returns:
            dict: Completion data with percentage and missing fields
        """
        try:
            completion_data = {
                'percentage': 0,
                'missing_fields': [],
                'completed_fields': [],
                'role_specific_requirements': []
            }
            
            # Basic required fields for all roles
            basic_fields = ['first_name', 'last_name', 'institution', 'email']
            # Profile fields
            profile_fields = ['bio'] if user.role in ['author', 'reviewer'] else []
            # Role-specific requirements
            role_fields = ProfileService._get_role_specific_requirements(user.role)
            
            all_required_fields = basic_fields + profile_fields + role_fields
            completed_count = 0
            
            for field in basic_fields:
                if getattr(user, field, '').strip():
                    completion_data['completed_fields'].append(field)
                    completed_count += 1
                else:
                    completion_data['missing_fields'].append(field)
            
            # Check profile fields
            if hasattr(user, 'profile'):
                for field in profile_fields:
                    if getattr(user.profile, field, '').strip():
                        completion_data['completed_fields'].append(f'profile.{field}')
                        completed_count += 1
                    else:
                        completion_data['missing_fields'].append(f'profile.{field}')
            
            # Check role-specific fields
            for field in role_fields:
                if getattr(user, field, '').strip():
                    completion_data['completed_fields'].append(field)
                    completed_count += 1
                else:
                    completion_data['missing_fields'].append(field)
            
            # Calculate percentage
            if all_required_fields:
                completion_data['percentage'] = round((completed_count / len(all_required_fields)) * 100)
            else:
                completion_data['percentage'] = 100
            
            completion_data['role_specific_requirements'] = role_fields
            
            return completion_data
            
        except Exception as e:
            logger.error(f"Failed to calculate completion for {user.username}: {e}")
            return {
                'percentage': 0,
                'missing_fields': [],
                'completed_fields': [],
                'role_specific_requirements': []
            }
    
    @staticmethod
    def _get_role_specific_requirements(role):
        """Get required fields based on user role."""
        requirements = {
            'author': ['expertise_keywords', 'research_areas'],
            'reviewer': ['expertise_keywords', 'research_areas', 'position'],
            'journal_editor': ['position'],
            'section_editor': ['position'],
            'editor_in_chief': ['position'],
            'administrator': ['position'],
        }
        return requirements.get(role, [])
    
    @staticmethod
    def manage_expertise(user, research_areas, expertise_keywords):
        """
        Manage user expertise areas and keywords with AI-powered suggestions.
        
        Args:
            user (User): User instance
            research_areas (list): List of research area codes
            expertise_keywords (str): Comma-separated expertise keywords
            
        Returns:
            dict: Updated expertise data with suggestions
        """
        try:
            with transaction.atomic():
                # Clean and validate research areas
                valid_areas = []
                from .forms import RESEARCH_AREAS_CHOICES
                valid_area_codes = [choice[0] for choice in RESEARCH_AREAS_CHOICES]
                
                for area in research_areas:
                    if area in valid_area_codes:
                        valid_areas.append(area)
                
                if not valid_areas:
                    raise ValidationError("At least one valid research area must be selected.")
                
                # Process and clean keywords
                keywords = ProfileService._clean_expertise_keywords(expertise_keywords)
                
                # Update user
                user.research_areas = ', '.join(valid_areas)
                user.expertise_keywords = ', '.join(keywords)
                user.save(update_fields=['research_areas', 'expertise_keywords'])
                
                # Log expertise update
                UserActivityLog.log_activity(
                    user=user,
                    action='profile_update',
                    description='Updated research areas and expertise keywords'
                )
                
                # Generate AI suggestions (placeholder for future AI integration)
                suggestions = ProfileService._generate_keyword_suggestions(user, keywords)
                
                logger.info(f"Expertise updated for user: {user.username}")
                
                return {
                    'research_areas': valid_areas,
                    'expertise_keywords': keywords,
                    'suggestions': suggestions,
                    'success': True
                }
                
        except Exception as e:
            logger.error(f"Failed to manage expertise for {user.username}: {e}")
            raise
    
    @staticmethod
    def _clean_expertise_keywords(keywords_string):
        """Clean and validate expertise keywords."""
        if not keywords_string:
            return []
        
        # Split by comma and clean
        keywords = [k.strip().lower() for k in keywords_string.split(',') if k.strip()]
        
        # Remove duplicates while preserving order
        seen = set()
        unique_keywords = []
        for keyword in keywords:
            if keyword not in seen and len(keyword) > 2:  # Minimum length check
                seen.add(keyword)
                unique_keywords.append(keyword)
        
        return unique_keywords[:20]  # Limit to 20 keywords
    
    @staticmethod
    def _generate_keyword_suggestions(user, current_keywords):
        """
        Generate AI-powered keyword suggestions (placeholder implementation).
        
        This is a placeholder for future AI integration.
        """
        # For now, return some basic suggestions based on research areas
        suggestions = []
        
        if user.research_areas:
            area_suggestions = {
                'plant_pathology': ['disease resistance', 'pathogen identification', 'plant immunity'],
                'soil_science': ['soil fertility', 'nutrient cycling', 'soil microbiome'],
                'crop_breeding': ['genetic markers', 'quantitative traits', 'breeding programs'],
                'entomology': ['pest management', 'insect behavior', 'biological control'],
                'agricultural_engineering': ['precision agriculture', 'automation', 'sensor technology'],
            }
            
            areas = user.research_areas.split(',')
            for area in areas[:3]:  # Limit suggestions
                area = area.strip()
                if area in area_suggestions:
                    suggestions.extend(area_suggestions[area][:2])  # 2 suggestions per area
        
        # Filter out existing keywords
        current_set = set(current_keywords)
        suggestions = [s for s in suggestions if s not in current_set]
        
        return suggestions[:5]  # Return top 5 suggestions
    
    @staticmethod
    def get_profile_analytics(user):
        """
        Get profile analytics and insights for the user.
        
        Args:
            user (User): User instance
            
        Returns:
            dict: Profile analytics data
        """
        try:
            analytics = {
                'profile_views': 0,  # Placeholder for future implementation
                'expertise_matches': 0,  # Placeholder for manuscript matching
                'completion_score': ProfileService.calculate_completion_percentage(user),
                'last_updated': user.updated_at,
                'activity_summary': {},
                'suggestions': []
            }
            
            # Get recent activity
            recent_activities = UserActivityLog.objects.filter(
                user=user,
                action__in=['profile_update', 'email_verified']
            ).order_by('-timestamp')[:5]
            
            analytics['activity_summary'] = {
                'recent_updates': len(recent_activities),
                'last_activity': recent_activities.first().timestamp if recent_activities.exists() else None
            }
            
            # Generate improvement suggestions
            completion = analytics['completion_score']
            if completion['percentage'] < 80:
                analytics['suggestions'].append({
                    'type': 'completion',
                    'message': f'Complete your profile to improve visibility and matching accuracy. Currently {completion["percentage"]}% complete.',
                    'action': 'complete_profile'
                })
            
            if user.role in ['author', 'reviewer'] and len(user.expertise_keywords.split(',')) < 5:
                analytics['suggestions'].append({
                    'type': 'expertise',
                    'message': 'Add more expertise keywords to improve manuscript matching.',
                    'action': 'update_expertise'
                })
            
            return analytics
            
        except Exception as e:
            logger.error(f"Failed to get analytics for {user.username}: {e}")
            return {
                'profile_views': 0,
                'expertise_matches': 0,
                'completion_score': {'percentage': 0},
                'last_updated': timezone.now(),
                'activity_summary': {},
                'suggestions': []
            }
    
    @staticmethod
    def update_profile_by_role(user, form_data):
        """
        Update user profile based on role-specific requirements.
        
        Args:
            user (User): User instance
            form_data (dict): Form data from role-specific profile form
            
        Returns:
            dict: Update result with success status and messages
        """
        try:
            with transaction.atomic():
                result = {
                    'success': False,
                    'messages': [],
                    'updated_fields': []
                }
                
                # Update basic user fields
                user_fields = ['first_name', 'last_name', 'position', 'institution', 
                              'department', 'phone', 'expertise_keywords', 'research_areas',
                              'email_notifications', 'notification_frequency', 'is_available',
                              'max_concurrent_reviews']
                
                for field in user_fields:
                    if field in form_data and hasattr(user, field):
                        old_value = getattr(user, field)
                        new_value = form_data[field]
                        if old_value != new_value:
                            setattr(user, field, new_value)
                            result['updated_fields'].append(field)
                
                user.save()
                
                # Update profile fields
                profile, created = UserProfile.objects.get_or_create(user=user)
                profile_fields = ['bio', 'orcid', 'google_scholar', 'website', 'linkedin']
                
                for field in profile_fields:
                    if field in form_data:
                        old_value = getattr(profile, field, '')
                        new_value = form_data[field]
                        if old_value != new_value:
                            setattr(profile, field, new_value)
                            result['updated_fields'].append(f'profile.{field}')
                
                profile.save()
                
                # Update profile completion status
                completion = ProfileService.calculate_completion_percentage(user)
                if completion['percentage'] >= 80 and not user.profile_completed:
                    user.profile_completed = True
                    user.save(update_fields=['profile_completed'])
                    result['messages'].append("Profile marked as completed!")
                elif completion['percentage'] < 80 and user.profile_completed:
                    user.profile_completed = False
                    user.save(update_fields=['profile_completed'])
                
                # Log the update
                UserActivityLog.log_activity(
                    user=user,
                    action='profile_update',
                    description=f'Profile updated - fields: {", ".join(result["updated_fields"])}'
                )
                
                result['success'] = True
                result['completion_percentage'] = completion['percentage']
                
                if result['updated_fields']:
                    result['messages'].append(f"Updated {len(result['updated_fields'])} field(s) successfully.")
                else:
                    result['messages'].append("No changes detected.")
                
                logger.info(f"Profile updated for {user.username}: {result['updated_fields']}")
                return result
                
        except Exception as e:
            logger.error(f"Failed to update profile for {user.username}: {e}")
            return {
                'success': False,
                'messages': [f'Profile update failed: {str(e)}'],
                'updated_fields': []
            }
    
    @staticmethod
    def get_role_profile_form(user, data=None):
        """
        Get the appropriate profile form for user's role.
        
        Args:
            user (User): User instance
            data (dict, optional): Form data
            
        Returns:
            Form: Role-specific profile form instance
        """
        from .forms import (AuthorProfileForm, ReviewerProfileForm, 
                          EditorProfileForm, AdministratorProfileForm)
        
        form_mapping = {
            'author': AuthorProfileForm,
            'reviewer': ReviewerProfileForm,
            'journal_editor': EditorProfileForm,
            'section_editor': EditorProfileForm,
            'editor_in_chief': EditorProfileForm,
            'administrator': AdministratorProfileForm,
        }
        
        form_class = form_mapping.get(user.role, AuthorProfileForm)
        
        # Pre-populate form with current user data
        initial_data = {
            'first_name': user.first_name,
            'last_name': user.last_name,
            'position': user.position,
            'institution': user.institution,
            'department': user.department,
            'phone': user.phone,
            'expertise_keywords': user.expertise_keywords,
            'email_notifications': user.email_notifications,
            'notification_frequency': user.notification_frequency,
        }
        
        # Add role-specific fields
        if user.role in ['reviewer', 'section_editor']:
            initial_data.update({
                'is_available': user.is_available,
                'max_concurrent_reviews': user.max_concurrent_reviews,
            })
        
        if data:
            return form_class(data, user=user, initial=initial_data)
        else:
            return form_class(user=user, initial=initial_data)


class UserAuthenticationService:
    """
    Service for handling user authentication operations.
    """
    
    @staticmethod
    def get_role_based_redirect_url(user):
        """
        Get dashboard URL based on user role.
        
        Args:
            user (User): Authenticated user
            
        Returns:
            str: Dashboard URL for the user's role
        """
        role_dashboard_map = {
            'author': 'dashboard:author',
            'reviewer': 'dashboard:reviewer',
            'journal_editor': 'dashboard:journal_editor',
            'section_editor': 'dashboard:section_editor',
            'editor_in_chief': 'dashboard:editor_in_chief',
            'administrator': 'dashboard:admin',
        }
        
        dashboard_url = role_dashboard_map.get(user.role)
        if not dashboard_url:
            logger.warning(f"No dashboard mapping found for role: {user.role}")
            return 'dashboard:home'
        
        return dashboard_url
    
    @staticmethod
    def handle_user_login(user, request):
        """
        Handle post-login processing for user.
        
        Args:
            user (User): User who logged in
            request (HttpRequest): HTTP request object
        """
        try:
            # Update last activity
            user.update_last_activity()
            
            # Log login activity
            UserActivityLog.log_activity(
                user=user,
                action='login',
                description='User logged in successfully',
                ip_address=UserAuthenticationService._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            logger.info(f"User login successful: {user.username} ({user.role})")
            
        except Exception as e:
            logger.error(f"Error processing user login: {e}", exc_info=True)
    
    @staticmethod
    def handle_user_logout(user, request):
        """
        Handle post-logout processing for user.
        
        Args:
            user (User): User who logged out
            request (HttpRequest): HTTP request object
        """
        try:
            # Log logout activity
            UserActivityLog.log_activity(
                user=user,
                action='logout',
                description='User logged out',
                ip_address=UserAuthenticationService._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            logger.info(f"User logout successful: {user.username}")
            
        except Exception as e:
            logger.error(f"Error processing user logout: {e}", exc_info=True)
    
    @staticmethod
    def validate_login_attempt(username, request):
        """
        Validate login attempt for security with rate limiting.
        
        Args:
            username (str): Username attempting to log in
            request (HttpRequest): HTTP request object
            
        Returns:
            tuple: (is_allowed: bool, message: str)
        """
        try:
            ip_address = UserAuthenticationService._get_client_ip(request)
            
            # Check for rate limiting by IP address
            if LoginAttempt.is_locked_out(ip_address=ip_address):
                logger.warning(f"IP address locked out: {ip_address}")
                return False, "Too many failed login attempts. Please try again in 15 minutes."
            
            # Check for rate limiting by username
            if LoginAttempt.is_locked_out(username=username):
                logger.warning(f"Username locked out: {username}")
                return False, "Too many failed login attempts for this account. Please try again in 15 minutes."
            
            # Check if user exists and is active
            try:
                user = User.objects.get(username=username)
                
                if not user.is_active:
                    logger.warning(f"Login attempt for inactive user: {username}")
                    return False, "Your account has been deactivated. Please contact support."
                
                # Check email verification requirement for certain operations
                # Note: We allow login without email verification but restrict features
                
                return True, "Login allowed"
                
            except User.DoesNotExist:
                # Don't reveal that user doesn't exist
                logger.warning(f"Login attempt for non-existent user: {username}")
                return False, "Invalid username or password."
            
        except Exception as e:
            logger.error(f"Error validating login attempt: {e}")
            return False, "Login validation failed. Please try again."
    
    @staticmethod
    def record_login_attempt(username, request, success, failure_reason=''):
        """
        Record login attempt for security monitoring.
        
        Args:
            username (str): Username used in login attempt
            request (HttpRequest): HTTP request object
            success (bool): Whether login was successful
            failure_reason (str): Reason for failure if unsuccessful
        """
        try:
            LoginAttempt.record_attempt(
                username=username,
                ip_address=UserAuthenticationService._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                success=success,
                failure_reason=failure_reason
            )
            
            if not success:
                # Also log failed login as user activity if user exists
                try:
                    user = User.objects.get(username=username)
                    UserActivityLog.log_activity(
                        user=user,
                        action='login_failed',
                        description=f'Failed login attempt: {failure_reason}',
                        ip_address=UserAuthenticationService._get_client_ip(request),
                        user_agent=request.META.get('HTTP_USER_AGENT', '')
                    )
                except User.DoesNotExist:
                    pass  # Don't create activity log for non-existent users
                    
        except Exception as e:
            logger.error(f"Error recording login attempt: {e}")
    
    @staticmethod
    def get_account_security_info(user):
        """
        Get security information for user account.
        
        Args:
            user (User): User instance
            
        Returns:
            dict: Security information
        """
        try:
            recent_attempts = LoginAttempt.objects.filter(
                username=user.username
            ).order_by('-timestamp')[:10]
            
            return {
                'recent_login_attempts': recent_attempts,
                'failed_attempts_count': LoginAttempt.get_recent_failed_attempts(username=user.username),
                'is_locked_out': LoginAttempt.is_locked_out(username=user.username),
                'last_successful_login': user.last_activity,
                'account_status': 'active' if user.is_active else 'inactive',
                'email_verified': user.email_verified,
            }
        except Exception as e:
            logger.error(f"Error getting security info: {e}")
            return {}
    
    @staticmethod
    def get_login_redirect_considerations(user):
        """
        Get considerations for login redirect (warnings, required actions).
        
        Args:
            user (User): Authenticated user
            
        Returns:
            dict: Considerations for redirect
        """
        considerations = {
            'email_verification_required': not user.email_verified,
            'profile_completion_required': not user.profile_completed,
            'messages': []
        }
        
        if not user.email_verified:
            considerations['messages'].append(
                "Please verify your email address to access all features."
            )
        
        if not user.profile_completed:
            considerations['messages'].append(
                "Complete your profile to get the most out of the system."
            )
        
        return considerations
    
    @staticmethod
    def _get_client_ip(request):
        """Get client IP address from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class PasswordResetService:
    """
    Service for handling secure password reset operations.
    """
    
    # Rate limiting configuration
    RESET_ATTEMPT_LIMIT = 3  # Max reset attempts per hour
    RESET_ATTEMPT_WINDOW = 3600  # 1 hour in seconds
    TOKEN_EXPIRY_HOURS = 24  # Token valid for 24 hours
    
    @staticmethod
    def initiate_reset(email, request=None):
        """
        Initiate password reset process with security checks.
        
        Args:
            email (str): User's email address
            request (HttpRequest, optional): HTTP request for IP tracking
            
        Returns:
            tuple: (success: bool, message: str, user: User|None)
        """
        try:
            # Get client IP for rate limiting
            ip_address = None
            if request:
                ip_address = PasswordResetService._get_client_ip(request)
            
            # Check rate limiting by email
            if PasswordResetService._is_rate_limited(email, 'email'):
                logger.warning(f"Rate limited password reset attempt for email: {email}")
                return False, (
                    "Too many password reset attempts. Please try again in 1 hour."
                ), None
            
            # Check rate limiting by IP
            if ip_address and PasswordResetService._is_rate_limited(ip_address, 'ip'):
                logger.warning(f"Rate limited password reset attempt from IP: {ip_address}")
                return False, (
                    "Too many password reset attempts from this location. Please try again in 1 hour."
                ), None
            
            # Find user
            try:
                user = User.objects.get(email=email, is_active=True)
            except User.DoesNotExist:
                # Record attempt for non-existent user but don't reveal
                PasswordResetService._record_reset_attempt(email, ip_address, success=False, reason='user_not_found')
                logger.warning(f"Password reset attempted for non-existent email: {email}")
                # Return success message to prevent email enumeration
                return True, (
                    "If this email address exists in our system, you will receive a password reset link within a few minutes."
                ), None
            
            # Check if user account is locked or inactive
            if not user.is_active:
                PasswordResetService._record_reset_attempt(email, ip_address, success=False, reason='account_inactive')
                return False, (
                    "This account has been deactivated. Please contact support for assistance."
                ), None
            
            # Generate and send reset email
            success = PasswordResetService._send_reset_email(user, request)
            
            if success:
                # Record successful attempt
                PasswordResetService._record_reset_attempt(email, ip_address, success=True)
                
                # Log activity
                UserActivityLog.log_activity(
                    user=user,
                    action='password_reset',
                    description='Password reset email sent',
                    ip_address=ip_address,
                    user_agent=request.META.get('HTTP_USER_AGENT', '') if request else ''
                )
                
                logger.info(f"Password reset email sent to: {email}")
                return True, (
                    "Password reset instructions have been sent to your email address. "
                    "Please check your inbox and follow the link to reset your password."
                ), user
            else:
                PasswordResetService._record_reset_attempt(email, ip_address, success=False, reason='email_failed')
                return False, (
                    "Failed to send password reset email. Please try again later or contact support."
                ), user
                
        except Exception as e:
            logger.error(f"Password reset initiation failed: {e}", exc_info=True)
            return False, (
                "An error occurred while processing your request. Please try again later."
            ), None
    
    @staticmethod
    def validate_token(uidb64, token):
        """
        Validate password reset token and return user.
        
        Args:
            uidb64 (str): Base64 encoded user ID
            token (str): Password reset token
            
        Returns:
            tuple: (valid: bool, user: User|None, message: str)
        """
        try:
            # Decode user ID
            from django.utils.http import urlsafe_base64_decode
            from django.utils.encoding import force_str
            from django.contrib.auth.tokens import default_token_generator
            
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
            
            # Check if user is still active
            if not user.is_active:
                logger.warning(f"Token validation for inactive user: {user.username}")
                return False, None, "This account has been deactivated. Please contact support."
            
            # Validate token
            if default_token_generator.check_token(user, token):
                logger.info(f"Valid password reset token for user: {user.username}")
                return True, user, "Token is valid."
            else:
                logger.warning(f"Invalid or expired password reset token for user: {user.username}")
                return False, user, "This password reset link has expired or is invalid. Please request a new one."
                
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            logger.warning(f"Invalid password reset token: uidb64={uidb64}")
            return False, None, "This password reset link is invalid. Please request a new one."
        except Exception as e:
            logger.error(f"Token validation error: {e}", exc_info=True)
            return False, None, "An error occurred while validating the reset link."
    
    @staticmethod
    def complete_reset(user, new_password, request=None):
        """
        Complete password reset process.
        
        Args:
            user (User): User instance
            new_password (str): New password
            request (HttpRequest, optional): HTTP request for logging
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            with transaction.atomic():
                # Set new password
                user.set_password(new_password)
                user.save()
                
                # Get client IP
                ip_address = None
                if request:
                    ip_address = PasswordResetService._get_client_ip(request)
                
                # Log password change activity
                UserActivityLog.log_activity(
                    user=user,
                    action='password_reset',
                    description='Password reset completed successfully',
                    ip_address=ip_address,
                    user_agent=request.META.get('HTTP_USER_AGENT', '') if request else ''
                )
                
                # Send confirmation email
                PasswordResetService._send_confirmation_email(user, request)
                
                # Clear any existing reset attempts for this user
                PasswordResetService._clear_reset_attempts(user.email)
                
                logger.info(f"Password reset completed for user: {user.username}")
                
                return True, (
                    "Your password has been reset successfully. You can now log in with your new password."
                )
                
        except Exception as e:
            logger.error(f"Password reset completion failed for {user.username}: {e}", exc_info=True)
            return False, (
                "An error occurred while resetting your password. Please try again or contact support."
            )
    
    @staticmethod
    def _send_reset_email(user, request=None):
        """Send password reset email to user."""
        try:
            from django.contrib.auth.tokens import default_token_generator
            from django.utils.http import urlsafe_base64_encode
            from django.utils.encoding import force_bytes
            from django.template.loader import render_to_string
            from django.core.mail import send_mail
            from django.contrib.sites.models import Site
            from datetime import timedelta
            
            # Generate token and uid
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            
            # Get current site
            current_site = Site.objects.get_current() if request else Site.objects.first()
            
            # Build reset URL
            reset_url = f"http://{current_site.domain}/users/reset/{uid}/{token}/"
            if request:
                reset_url = request.build_absolute_uri(f'/users/reset/{uid}/{token}/')
            
            # Render email templates
            context = {
                'user': user,
                'site_name': current_site.name,
                'reset_url': reset_url,
                'expiration_hours': PasswordResetService.TOKEN_EXPIRY_HOURS,
                'support_email': settings.DEFAULT_FROM_EMAIL,
            }
            
            subject = f"Reset your password for {current_site.name}"
            
            html_message = render_to_string('users/emails/password_reset.html', context)
            plain_message = render_to_string('users/emails/password_reset.txt', context)
            
            # Send email
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send password reset email to {user.email}: {e}", exc_info=True)
            return False
    
    @staticmethod
    def _send_confirmation_email(user, request=None):
        """Send password change confirmation email."""
        try:
            from django.template.loader import render_to_string
            from django.core.mail import send_mail
            from django.contrib.sites.models import Site
            from django.utils import timezone
            
            # Get current site
            current_site = Site.objects.get_current() if request else Site.objects.first()
            
            # Get client info
            ip_address = PasswordResetService._get_client_ip(request) if request else 'Unknown'
            user_agent = request.META.get('HTTP_USER_AGENT', 'Unknown') if request else 'Unknown'
            
            # Render email templates
            context = {
                'user': user,
                'site_name': current_site.name,
                'change_time': timezone.now(),
                'ip_address': ip_address,
                'user_agent': user_agent,
                'support_email': settings.DEFAULT_FROM_EMAIL,
            }
            
            subject = f"Your password has been changed - {current_site.name}"
            
            html_message = render_to_string('users/emails/password_changed.html', context)
            plain_message = render_to_string('users/emails/password_changed.txt', context)
            
            # Send email
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=True,  # Don't fail the reset if confirmation email fails
            )
            
        except Exception as e:
            logger.error(f"Failed to send password change confirmation to {user.email}: {e}")
            # Don't raise exception as this is non-critical
    
    @staticmethod
    def _is_rate_limited(identifier, identifier_type):
        """Check if identifier (email/IP) is rate limited."""
        try:
            from django.core.cache import cache
            from django.utils import timezone
            
            cache_key = f"password_reset_attempts_{identifier_type}_{identifier}"
            attempts = cache.get(cache_key, [])
            
            # Clean old attempts
            current_time = timezone.now().timestamp()
            attempts = [
                attempt_time for attempt_time in attempts 
                if current_time - attempt_time < PasswordResetService.RESET_ATTEMPT_WINDOW
            ]
            
            return len(attempts) >= PasswordResetService.RESET_ATTEMPT_LIMIT
            
        except Exception as e:
            logger.error(f"Rate limiting check failed: {e}")
            return False  # Allow attempt if rate limiting fails
    
    @staticmethod
    def _record_reset_attempt(email, ip_address, success=False, reason=''):
        """Record password reset attempt for rate limiting."""
        try:
            from django.core.cache import cache
            from django.utils import timezone
            
            current_time = timezone.now().timestamp()
            
            # Record by email
            if email:
                email_cache_key = f"password_reset_attempts_email_{email}"
                email_attempts = cache.get(email_cache_key, [])
                email_attempts.append(current_time)
                cache.set(email_cache_key, email_attempts, PasswordResetService.RESET_ATTEMPT_WINDOW)
            
            # Record by IP
            if ip_address:
                ip_cache_key = f"password_reset_attempts_ip_{ip_address}"
                ip_attempts = cache.get(ip_cache_key, [])
                ip_attempts.append(current_time)
                cache.set(ip_cache_key, ip_attempts, PasswordResetService.RESET_ATTEMPT_WINDOW)
            
            # Log attempt
            logger.info(f"Password reset attempt recorded: email={email}, ip={ip_address}, success={success}, reason={reason}")
            
        except Exception as e:
            logger.error(f"Failed to record reset attempt: {e}")
    
    @staticmethod
    def _clear_reset_attempts(email):
        """Clear reset attempts for successful password reset."""
        try:
            from django.core.cache import cache
            
            cache_key = f"password_reset_attempts_email_{email}"
            cache.delete(cache_key)
            
        except Exception as e:
            logger.error(f"Failed to clear reset attempts: {e}")
    
    @staticmethod
    def _get_client_ip(request):
        """Get client IP address from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    @staticmethod
    def get_reset_statistics():
        """Get password reset statistics for monitoring."""
        try:
            from datetime import timedelta
            from django.utils import timezone
            
            # Get stats from the last 24 hours
            yesterday = timezone.now() - timedelta(hours=24)
            
            reset_activities = UserActivityLog.objects.filter(
                action='password_reset',
                timestamp__gte=yesterday
            )
            
            stats = {
                'total_resets_24h': reset_activities.count(),
                'unique_users_24h': reset_activities.values('user').distinct().count(),
                'successful_resets': reset_activities.filter(
                    description__icontains='completed'
                ).count(),
                'reset_emails_sent': reset_activities.filter(
                    description__icontains='email sent'
                ).count(),
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get reset statistics: {e}")
            return {
                'total_resets_24h': 0,
                'unique_users_24h': 0,
                'successful_resets': 0,
                'reset_emails_sent': 0,
            }


class UserManagementService:
    """
    Service for administrative user management operations.
    """
    
    @staticmethod
    def create_user_quick(user_data):
        """
        Quick user creation for administrative purposes.
        
        Args:
            user_data (dict): User creation data
            
        Returns:
            User: Created user instance
        """
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=user_data['username'],
                    email=user_data['email'],
                    password=user_data['password1'],
                    first_name=user_data['first_name'],
                    last_name=user_data['last_name'],
                    role=user_data['role'],
                    institution=user_data['institution'],
                    email_verified=True,  # Admin-created users are pre-verified
                )
                
                # Create profile
                UserProfile.objects.create(user=user)
                
                logger.info(f"User created by admin: {user.username}")
                return user
                
        except Exception as e:
            logger.error(f"Failed to create user: {e}")
            raise
    
    @staticmethod
    def get_user_statistics():
        """
        Get user statistics for admin dashboard.
        
        Returns:
            dict: User statistics by role and status
        """
        try:
            stats = {
                'total_users': User.objects.count(),
                'verified_users': User.objects.filter(email_verified=True).count(),
                'active_users': User.objects.filter(is_active=True).count(),
                'roles': {}
            }
            
            # Count by role
            for role_code, role_name in User.ROLE_CHOICES:
                stats['roles'][role_name] = User.objects.filter(role=role_code).count()
            
            # Available reviewers
            stats['available_reviewers'] = User.objects.filter(
                role='reviewer', 
                is_available=True, 
                email_verified=True
            ).count()
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get user statistics: {e}")
            raise
    
    @staticmethod
    def bulk_update_users(user_ids, update_data):
        """
        Bulk update multiple users.
        
        Args:
            user_ids (list): List of user IDs to update
            update_data (dict): Fields to update
            
        Returns:
            int: Number of users updated
        """
        try:
            updated_count = User.objects.filter(id__in=user_ids).update(**update_data)
            logger.info(f"Bulk updated {updated_count} users")
            return updated_count
            
        except Exception as e:
            logger.error(f"Failed to bulk update users: {e}")
            raise