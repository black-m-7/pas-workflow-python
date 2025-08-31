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
from .models import User, UserProfile, UserActivityLog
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