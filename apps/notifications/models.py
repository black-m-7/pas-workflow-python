from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.validators import EmailValidator
from django.template.loader import render_to_string
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
import json
import logging

User = get_user_model()
logger = logging.getLogger('pas')


class NotificationTemplate(models.Model):
    """
    Configurable notification templates for different types of system alerts.
    Supports email, in-app notifications, and future channels like SMS/push.
    """
    
    TEMPLATE_TYPE_CHOICES = [
        # Manuscript workflow notifications
        ('manuscript_submitted', 'Manuscript Submitted'),
        ('manuscript_acknowledged', 'Submission Acknowledged'),
        ('je_assigned', 'Journal Editor Assigned'),
        ('je_assessment_complete', 'Journal Editor Assessment Complete'),
        ('se_assigned', 'Section Editor Assigned'),
        ('se_evaluation_complete', 'Section Editor Evaluation Complete'),
        
        # Review process notifications
        ('reviewer_invitation', 'Reviewer Invitation'),
        ('reviewer_accepted', 'Review Assignment Accepted'),
        ('reviewer_declined', 'Review Assignment Declined'),
        ('review_submitted', 'Review Submitted'),
        ('review_overdue', 'Review Overdue'),
        ('review_reminder', 'Review Reminder'),
        
        # Decision notifications
        ('manuscript_accepted', 'Manuscript Accepted'),
        ('manuscript_rejected', 'Manuscript Rejected'),
        ('revision_requested', 'Revision Requested'),
        ('final_decision', 'Final Editorial Decision'),
        
        # System notifications
        ('account_created', 'Account Created'),
        ('password_reset', 'Password Reset'),
        ('deadline_approaching', 'Deadline Approaching'),
        ('system_maintenance', 'System Maintenance'),
        ('performance_report', 'Performance Report'),
        
        # Custom notifications
        ('custom_message', 'Custom Message'),
        ('announcement', 'System Announcement'),
    ]
    
    CHANNEL_CHOICES = [
        ('email', 'Email'),
        ('in_app', 'In-App Notification'),
        ('both', 'Both Email and In-App'),
        ('sms', 'SMS (Future)'),
        ('push', 'Push Notification (Future)'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low Priority'),
        ('normal', 'Normal Priority'),
        ('high', 'High Priority'),
        ('urgent', 'Urgent'),
    ]
    
    template_type = models.CharField(
        max_length=50,
        choices=TEMPLATE_TYPE_CHOICES,
        unique=True,
        help_text="Unique identifier for this notification template"
    )
    
    name = models.CharField(
        max_length=200,
        help_text="Human-readable name for the template"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Description of when and how this template is used"
    )
    
    # Email template content
    email_subject = models.CharField(
        max_length=200,
        blank=True,
        help_text="Email subject line template with variable support"
    )
    
    email_body_html = models.TextField(
        blank=True,
        help_text="HTML email body template"
    )
    
    email_body_text = models.TextField(
        blank=True,
        help_text="Plain text email body template"
    )
    
    # In-app notification content
    notification_title = models.CharField(
        max_length=200,
        blank=True,
        help_text="In-app notification title"
    )
    
    notification_message = models.TextField(
        blank=True,
        help_text="In-app notification message"
    )
    
    # Configuration
    default_channel = models.CharField(
        max_length=20,
        choices=CHANNEL_CHOICES,
        default='email',
        help_text="Default delivery channel for this template"
    )
    
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='normal',
        help_text="Default priority level"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this template is currently active"
    )
    
    # Template variables documentation
    available_variables = models.JSONField(
        default=dict,
        help_text="Dictionary of available template variables and their descriptions"
    )
    
    # Usage tracking
    usage_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of times this template has been used"
    )
    
    last_used = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last time this template was used"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_notification_templates',
        help_text="User who created this template"
    )
    
    class Meta:
        db_table = 'pas_notification_templates'
        indexes = [
            models.Index(fields=['template_type']),
            models.Index(fields=['is_active', 'priority']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['template_type']
    
    def __str__(self):
        return f"{self.name} ({self.get_template_type_display()})"
    
    def increment_usage(self):
        """Increment usage count and update last_used timestamp."""
        self.usage_count += 1
        self.last_used = timezone.now()
        self.save(update_fields=['usage_count', 'last_used'])
    
    def render_email_subject(self, context):
        """Render email subject with context variables."""
        if not self.email_subject:
            return f"PAS Notification: {self.name}"
        
        try:
            from django.template import Context, Template
            template = Template(self.email_subject)
            return template.render(Context(context))
        except Exception as e:
            logger.error(f"Error rendering email subject for template {self.template_type}: {e}")
            return f"PAS Notification: {self.name}"
    
    def render_email_body(self, context, use_html=True):
        """Render email body with context variables."""
        body = self.email_body_html if use_html and self.email_body_html else self.email_body_text
        
        if not body:
            return "This is a notification from the PAS Publication Workflow System."
        
        try:
            from django.template import Context, Template
            template = Template(body)
            return template.render(Context(context))
        except Exception as e:
            logger.error(f"Error rendering email body for template {self.template_type}: {e}")
            return "This is a notification from the PAS Publication Workflow System."
    
    def render_notification_content(self, context):
        """Render in-app notification content."""
        try:
            from django.template import Context, Template
            
            title = self.notification_title or self.name
            message = self.notification_message or "You have a new notification."
            
            title_template = Template(title)
            message_template = Template(message)
            
            return {
                'title': title_template.render(Context(context)),
                'message': message_template.render(Context(context))
            }
        except Exception as e:
            logger.error(f"Error rendering notification content for template {self.template_type}: {e}")
            return {
                'title': self.name,
                'message': "You have a new notification."
            }


class Notification(models.Model):
    """
    Individual notification instances sent to users.
    Supports multiple delivery channels and tracks delivery status.
    """
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    CHANNEL_CHOICES = [
        ('email', 'Email'),
        ('in_app', 'In-App Notification'),
        ('sms', 'SMS'),
        ('push', 'Push Notification'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low Priority'),
        ('normal', 'Normal Priority'),
        ('high', 'High Priority'),
        ('urgent', 'Urgent'),
    ]
    
    # Core notification data
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications',
        help_text="User who will receive this notification"
    )
    
    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.CASCADE,
        related_name='notifications',
        help_text="Template used to generate this notification"
    )
    
    # Generic foreign key for related objects (manuscript, review, etc.)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="Type of the related object"
    )
    
    object_id = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="ID of the related object"
    )
    
    related_object = GenericForeignKey('content_type', 'object_id')
    
    # Delivery configuration
    channel = models.CharField(
        max_length=20,
        choices=CHANNEL_CHOICES,
        help_text="Delivery channel for this notification"
    )
    
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='normal',
        help_text="Priority level for delivery"
    )
    
    # Content (rendered from template)
    subject = models.CharField(
        max_length=200,
        blank=True,
        help_text="Rendered subject/title"
    )
    
    message = models.TextField(
        help_text="Rendered notification message"
    )
    
    # Context data used for rendering
    context_data = models.JSONField(
        default=dict,
        help_text="Context variables used to render the notification"
    )
    
    # Delivery tracking
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Current delivery status"
    )
    
    scheduled_for = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When to send this notification (null = send immediately)"
    )
    
    sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the notification was sent"
    )
    
    delivered_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the notification was delivered"
    )
    
    # User interaction tracking
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the user read the notification (in-app only)"
    )
    
    clicked_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the user clicked on the notification"
    )
    
    # Error tracking
    error_message = models.TextField(
        blank=True,
        help_text="Error message if delivery failed"
    )
    
    retry_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of delivery attempts"
    )
    
    max_retries = models.PositiveIntegerField(
        default=3,
        help_text="Maximum number of retry attempts"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_notifications'
        indexes = [
            models.Index(fields=['recipient', '-created_at']),
            models.Index(fields=['status', 'scheduled_for']),
            models.Index(fields=['channel', 'priority']),
            models.Index(fields=['template', 'status']),
            models.Index(fields=['content_type', 'object_id']),
            models.Index(fields=['-created_at']),
        ]
        ordering = ['-created_at']
        
        # Constraints
        constraints = [
            models.CheckConstraint(
                check=models.Q(retry_count__gte=0),
                name='positive_retry_count'
            ),
            models.CheckConstraint(
                check=models.Q(max_retries__gte=1),
                name='min_max_retries'
            ),
        ]
    
    def __str__(self):
        return f"{self.template.name} to {self.recipient.get_full_name() or self.recipient.username}"
    
    @property
    def is_read(self):
        """Check if the notification has been read."""
        return self.read_at is not None
    
    @property
    def is_overdue(self):
        """Check if a scheduled notification is overdue."""
        if not self.scheduled_for or self.status != 'pending':
            return False
        return timezone.now() > self.scheduled_for
    
    @property
    def can_retry(self):
        """Check if the notification can be retried."""
        return self.status == 'failed' and self.retry_count < self.max_retries
    
    def mark_as_read(self):
        """Mark the notification as read."""
        if not self.read_at:
            self.read_at = timezone.now()
            self.save(update_fields=['read_at'])
    
    def mark_as_clicked(self):
        """Mark the notification as clicked."""
        if not self.clicked_at:
            self.clicked_at = timezone.now()
            self.save(update_fields=['clicked_at'])
        
        # Also mark as read if not already
        if not self.read_at:
            self.mark_as_read()
    
    def mark_as_sent(self):
        """Mark the notification as sent."""
        self.status = 'sent'
        self.sent_at = timezone.now()
        self.save(update_fields=['status', 'sent_at'])
    
    def mark_as_delivered(self):
        """Mark the notification as delivered."""
        self.status = 'delivered'
        self.delivered_at = timezone.now()
        self.save(update_fields=['status', 'delivered_at'])
    
    def mark_as_failed(self, error_message=''):
        """Mark the notification as failed."""
        self.status = 'failed'
        self.error_message = error_message
        self.retry_count += 1
        self.save(update_fields=['status', 'error_message', 'retry_count'])
    
    def reschedule(self, new_time):
        """Reschedule the notification for a new time."""
        self.scheduled_for = new_time
        self.status = 'pending'
        self.save(update_fields=['scheduled_for', 'status'])


class NotificationPreference(models.Model):
    """
    User preferences for notification delivery and frequency.
    Allows users to control how and when they receive notifications.
    """
    
    FREQUENCY_CHOICES = [
        ('immediate', 'Immediate'),
        ('hourly', 'Hourly Digest'),
        ('daily', 'Daily Digest'),
        ('weekly', 'Weekly Digest'),
        ('never', 'Never'),
    ]
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='notification_preferences',
        help_text="User these preferences belong to"
    )
    
    # Channel preferences
    email_enabled = models.BooleanField(
        default=True,
        help_text="Enable email notifications"
    )
    
    in_app_enabled = models.BooleanField(
        default=True,
        help_text="Enable in-app notifications"
    )
    
    sms_enabled = models.BooleanField(
        default=False,
        help_text="Enable SMS notifications (future feature)"
    )
    
    push_enabled = models.BooleanField(
        default=True,
        help_text="Enable push notifications (future feature)"
    )
    
    # Frequency preferences by category
    manuscript_updates_frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        default='immediate',
        help_text="Frequency for manuscript status updates"
    )
    
    review_requests_frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        default='immediate',
        help_text="Frequency for review assignment requests"
    )
    
    deadline_reminders_frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        default='immediate',
        help_text="Frequency for deadline reminders"
    )
    
    system_announcements_frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        default='daily',
        help_text="Frequency for system announcements"
    )
    
    # Quiet hours
    quiet_hours_enabled = models.BooleanField(
        default=False,
        help_text="Enable quiet hours (no notifications during specified times)"
    )
    
    quiet_hours_start = models.TimeField(
        null=True,
        blank=True,
        help_text="Start time for quiet hours (24-hour format)"
    )
    
    quiet_hours_end = models.TimeField(
        null=True,
        blank=True,
        help_text="End time for quiet hours (24-hour format)"
    )
    
    timezone = models.CharField(
        max_length=50,
        default='UTC',
        help_text="User's timezone for scheduling notifications"
    )
    
    # Template-specific preferences
    template_preferences = models.JSONField(
        default=dict,
        help_text="Dictionary of {template_type: {enabled: bool, channel: str, frequency: str}}"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_notification_preferences'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['email_enabled']),
            models.Index(fields=['in_app_enabled']),
        ]
    
    def __str__(self):
        return f"Notification preferences for {self.user.get_full_name() or self.user.username}"
    
    def is_in_quiet_hours(self, check_time=None):
        """Check if the current time is within quiet hours."""
        if not self.quiet_hours_enabled or not self.quiet_hours_start or not self.quiet_hours_end:
            return False
        
        if check_time is None:
            check_time = timezone.now().time()
        
        # Handle quiet hours that span midnight
        if self.quiet_hours_start <= self.quiet_hours_end:
            return self.quiet_hours_start <= check_time <= self.quiet_hours_end
        else:
            return check_time >= self.quiet_hours_start or check_time <= self.quiet_hours_end
    
    def should_send_notification(self, template_type, channel='email'):
        """Check if a notification should be sent based on preferences."""
        # Check if in quiet hours
        if self.is_in_quiet_hours():
            return False
        
        # Check channel preferences
        if channel == 'email' and not self.email_enabled:
            return False
        elif channel == 'in_app' and not self.in_app_enabled:
            return False
        elif channel == 'sms' and not self.sms_enabled:
            return False
        elif channel == 'push' and not self.push_enabled:
            return False
        
        # Check template-specific preferences
        if template_type in self.template_preferences:
            template_pref = self.template_preferences[template_type]
            if not template_pref.get('enabled', True):
                return False
            if template_pref.get('frequency') == 'never':
                return False
        
        return True
    
    def get_preferred_channel(self, template_type):
        """Get the preferred delivery channel for a template type."""
        # Check template-specific preferences first
        if template_type in self.template_preferences:
            preferred = self.template_preferences[template_type].get('channel')
            if preferred and self.should_send_notification(template_type, preferred):
                return preferred
        
        # Fall back to default preferences
        if self.email_enabled:
            return 'email'
        elif self.in_app_enabled:
            return 'in_app'
        elif self.push_enabled:
            return 'push'
        elif self.sms_enabled:
            return 'sms'
        
        return None
    
    def get_delivery_frequency(self, template_type):
        """Get the preferred delivery frequency for a template type."""
        # Check template-specific preferences
        if template_type in self.template_preferences:
            return self.template_preferences[template_type].get('frequency', 'immediate')
        
        # Map template types to default frequency preferences
        frequency_mapping = {
            'manuscript_submitted': self.manuscript_updates_frequency,
            'manuscript_accepted': self.manuscript_updates_frequency,
            'manuscript_rejected': self.manuscript_updates_frequency,
            'revision_requested': self.manuscript_updates_frequency,
            'reviewer_invitation': self.review_requests_frequency,
            'review_overdue': self.deadline_reminders_frequency,
            'deadline_approaching': self.deadline_reminders_frequency,
            'system_maintenance': self.system_announcements_frequency,
            'announcement': self.system_announcements_frequency,
        }
        
        return frequency_mapping.get(template_type, 'immediate')


class NotificationDigest(models.Model):
    """
    Digest notifications for users who prefer batched delivery.
    Aggregates multiple notifications into single digest emails.
    """
    
    DIGEST_TYPE_CHOICES = [
        ('hourly', 'Hourly Digest'),
        ('daily', 'Daily Digest'),
        ('weekly', 'Weekly Digest'),
    ]
    
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notification_digests',
        help_text="User who will receive this digest"
    )
    
    digest_type = models.CharField(
        max_length=20,
        choices=DIGEST_TYPE_CHOICES,
        help_text="Type of digest (frequency)"
    )
    
    period_start = models.DateTimeField(
        help_text="Start of the digest period"
    )
    
    period_end = models.DateTimeField(
        help_text="End of the digest period"
    )
    
    notifications = models.ManyToManyField(
        Notification,
        related_name='digests',
        help_text="Notifications included in this digest"
    )
    
    notification_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of notifications in this digest"
    )
    
    # Digest content
    subject = models.CharField(
        max_length=200,
        help_text="Digest email subject"
    )
    
    content = models.TextField(
        help_text="Rendered digest content"
    )
    
    # Delivery tracking
    sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the digest was sent"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'pas_notification_digests'
        indexes = [
            models.Index(fields=['recipient', 'digest_type', '-period_end']),
            models.Index(fields=['period_start', 'period_end']),
            models.Index(fields=['-created_at']),
        ]
        ordering = ['-period_end']
        
        # Ensure unique digests per user per period
        unique_together = ['recipient', 'digest_type', 'period_start']
    
    def __str__(self):
        return f"{self.get_digest_type_display()} for {self.recipient.get_full_name() or self.recipient.username} ({self.period_start.date()})"
    
    def add_notification(self, notification):
        """Add a notification to this digest."""
        self.notifications.add(notification)
        self.notification_count = self.notifications.count()
        self.save(update_fields=['notification_count'])
    
    def generate_content(self):
        """Generate the digest content from included notifications."""
        notifications = self.notifications.order_by('-created_at')
        
        # Group notifications by category
        categories = {
            'Manuscript Updates': [],
            'Review Requests': [],
            'Deadlines': [],
            'System Messages': [],
            'Other': []
        }
        
        category_mapping = {
            'manuscript_submitted': 'Manuscript Updates',
            'manuscript_accepted': 'Manuscript Updates',
            'manuscript_rejected': 'Manuscript Updates',
            'revision_requested': 'Manuscript Updates',
            'reviewer_invitation': 'Review Requests',
            'reviewer_accepted': 'Review Requests',
            'review_submitted': 'Review Requests',
            'deadline_approaching': 'Deadlines',
            'review_overdue': 'Deadlines',
            'system_maintenance': 'System Messages',
            'announcement': 'System Messages',
        }
        
        for notification in notifications:
            category = category_mapping.get(notification.template.template_type, 'Other')
            categories[category].append(notification)
        
        # Generate subject
        self.subject = f"PAS Digest: {self.notification_count} notifications for {self.period_end.date()}"
        
        # Generate content
        content_parts = [f"Dear {self.recipient.get_full_name() or self.recipient.username},"]
        content_parts.append(f"\nHere's your {self.get_digest_type_display().lower()} summary of notifications from the PAS Publication Workflow System.")
        content_parts.append(f"\nPeriod: {self.period_start.strftime('%B %d, %Y %I:%M %p')} - {self.period_end.strftime('%B %d, %Y %I:%M %p')}")
        
        for category_name, category_notifications in categories.items():
            if category_notifications:
                content_parts.append(f"\n\n=== {category_name} ===")
                for notification in category_notifications:
                    content_parts.append(f"• {notification.subject or notification.template.name}")
                    if notification.message:
                        # Truncate long messages
                        message = notification.message[:200] + '...' if len(notification.message) > 200 else notification.message
                        content_parts.append(f"  {message}")
        
        content_parts.append("\n\nBest regards,\nThe PAS Team")
        content_parts.append("\n\nTo change your notification preferences, visit your account settings.")
        
        self.content = ''.join(content_parts)
        self.save(update_fields=['subject', 'content'])
        
        return self.content