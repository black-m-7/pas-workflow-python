"""
User models for PAS Publication Workflow System.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.core.validators import EmailValidator
import logging

logger = logging.getLogger('pas')


class User(AbstractUser):
    """
    Custom User model with role-based permissions for the PAS workflow system.
    """
    
    ROLE_CHOICES = [
        ('author', 'Author'),
        ('reviewer', 'External Reviewer'), 
        ('journal_editor', 'Journal Editor'),
        ('section_editor', 'Section Editor'),
        ('editor_in_chief', 'Editor-in-Chief'),
        ('administrator', 'Administrator'),
    ]
    
    # Role and permissions
    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES, 
        default='author',
        help_text="User's primary role in the publication workflow"
    )
    
    # Professional information
    institution = models.CharField(
        max_length=255,
        blank=True,
        help_text="User's affiliated institution or organization"
    )
    
    department = models.CharField(
        max_length=255,
        blank=True,
        help_text="Department or division within the institution"
    )
    
    position = models.CharField(
        max_length=100,
        blank=True,
        help_text="Professional position or title"
    )
    
    # Contact information
    phone = models.CharField(
        max_length=20,
        blank=True,
        help_text="Contact phone number"
    )
    
    # Research expertise (for reviewers and authors)
    expertise_keywords = models.TextField(
        blank=True,
        help_text="Comma-separated list of research expertise areas and keywords"
    )
    
    research_areas = models.TextField(
        blank=True,
        help_text="Main research areas and specializations"
    )
    
    # Availability and status (primarily for reviewers)
    is_available = models.BooleanField(
        default=True,
        help_text="Whether the user is available for assignments (reviewers/editors)"
    )
    
    max_concurrent_reviews = models.PositiveIntegerField(
        default=3,
        help_text="Maximum number of concurrent review assignments"
    )
    
    # Profile completion and verification
    profile_completed = models.BooleanField(
        default=False,
        help_text="Whether the user has completed their profile setup"
    )
    
    email_verified = models.BooleanField(
        default=False,
        help_text="Whether the user's email address has been verified"
    )
    
    # Activity tracking
    last_activity = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last time user was active in the system"
    )
    
    # Preferences
    email_notifications = models.BooleanField(
        default=True,
        help_text="Whether to receive email notifications"
    )
    
    notification_frequency = models.CharField(
        max_length=20,
        choices=[
            ('immediate', 'Immediate'),
            ('daily', 'Daily digest'),
            ('weekly', 'Weekly digest'),
        ],
        default='immediate',
        help_text="Frequency of email notifications"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_users'
        indexes = [
            models.Index(fields=['role']),
            models.Index(fields=['institution']),
            models.Index(fields=['is_available', 'role']),
            models.Index(fields=['email_verified']),
            models.Index(fields=['last_activity']),
        ]
        
    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"
    
    def get_full_name(self):
        """Return the user's full name."""
        return f"{self.first_name} {self.last_name}".strip() or self.username
    
    def get_short_name(self):
        """Return the user's first name."""
        return self.first_name or self.username
    
    def update_last_activity(self):
        """Update the user's last activity timestamp."""
        self.last_activity = timezone.now()
        self.save(update_fields=['last_activity'])
    
    def get_expertise_list(self):
        """Return expertise keywords as a list."""
        if self.expertise_keywords:
            return [keyword.strip() for keyword in self.expertise_keywords.split(',')]
        return []
    
    def add_expertise_keyword(self, keyword):
        """Add a keyword to the user's expertise."""
        current_keywords = self.get_expertise_list()
        if keyword.lower() not in [k.lower() for k in current_keywords]:
            current_keywords.append(keyword)
            self.expertise_keywords = ', '.join(current_keywords)
            self.save(update_fields=['expertise_keywords'])
    
    def remove_expertise_keyword(self, keyword):
        """Remove a keyword from the user's expertise."""
        current_keywords = self.get_expertise_list()
        updated_keywords = [k for k in current_keywords if k.lower() != keyword.lower()]
        self.expertise_keywords = ', '.join(updated_keywords)
        self.save(update_fields=['expertise_keywords'])
    
    def can_review(self):
        """Check if the user can be assigned reviews."""
        return (
            self.role in ['reviewer', 'section_editor'] and
            self.is_available and
            self.email_verified
        )
    
    def current_review_count(self):
        """Get the number of active review assignments."""
        from apps.reviews.models import ReviewAssignment
        return ReviewAssignment.objects.filter(
            reviewer=self,
            status__in=['assigned', 'in_progress']
        ).count()
    
    def can_accept_review(self):
        """Check if the user can accept another review assignment."""
        return self.can_review() and self.current_review_count() < self.max_concurrent_reviews
    
    def has_role_permissions(self, required_roles):
        """Check if user has any of the required roles."""
        if isinstance(required_roles, str):
            required_roles = [required_roles]
        return self.role in required_roles
    
    def is_editor(self):
        """Check if user has any editor role."""
        return self.role in ['journal_editor', 'section_editor', 'editor_in_chief']
    
    def is_admin(self):
        """Check if user has admin privileges."""
        return self.role == 'administrator' or self.is_superuser


class UserProfile(models.Model):
    """
    Extended user profile information.
    """
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    # Additional profile fields
    bio = models.TextField(
        blank=True,
        help_text="Short biography or description"
    )
    
    website = models.URLField(
        blank=True,
        help_text="Personal or professional website"
    )
    
    orcid = models.CharField(
        max_length=19,  # ORCID format: 0000-0000-0000-0000
        blank=True,
        help_text="ORCID identifier"
    )
    
    google_scholar = models.URLField(
        blank=True,
        help_text="Google Scholar profile URL"
    )
    
    linkedin = models.URLField(
        blank=True,
        help_text="LinkedIn profile URL"
    )
    
    # Avatar/profile image
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        help_text="Profile picture"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_user_profiles'
        
    def __str__(self):
        return f"{self.user.get_full_name()} Profile"


class UserActivityLog(models.Model):
    """
    Track user activity for security and analytics.
    """
    
    ACTION_CHOICES = [
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('manuscript_submit', 'Manuscript Submitted'),
        ('review_submit', 'Review Submitted'),
        ('profile_update', 'Profile Updated'),
        ('password_change', 'Password Changed'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='activity_logs'
    )
    
    action = models.CharField(
        max_length=50,
        choices=ACTION_CHOICES
    )
    
    description = models.TextField(
        blank=True,
        help_text="Additional details about the action"
    )
    
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the user when action was performed"
    )
    
    user_agent = models.TextField(
        blank=True,
        help_text="Browser user agent string"
    )
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'pas_user_activity_logs'
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action']),
            models.Index(fields=['timestamp']),
        ]
        ordering = ['-timestamp']
        
    def __str__(self):
        return f"{self.user.username} - {self.get_action_display()} at {self.timestamp}"
    
    @classmethod
    def log_activity(cls, user, action, description='', ip_address=None, user_agent=''):
        """Create an activity log entry."""
        return cls.objects.create(
            user=user,
            action=action,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent
        )
