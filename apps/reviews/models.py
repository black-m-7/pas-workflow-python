"""
Review models for PAS Publication Workflow System.

This module contains all models related to the peer review process, including
review assignments, reviewer evaluations, review criteria, and templates.
Supports the complete external review workflow with multiple reviewers per manuscript.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, ValidationError
from django.utils import timezone
from django.conf import settings
from django.db import transaction
from datetime import timedelta
import json
import logging

logger = logging.getLogger('pas')


class ReviewCriteria(models.Model):
    """
    Configurable review criteria for different journal types and manuscript categories.
    
    This model defines the scoring criteria used by reviewers to evaluate manuscripts,
    supporting weighted scoring and journal-specific customization.
    """
    
    CRITERIA_CATEGORY_CHOICES = [
        ('methodology', 'Research Methodology'),
        ('significance', 'Scientific Significance'),
        ('clarity', 'Clarity and Presentation'),
        ('originality', 'Originality and Innovation'),
        ('literature_review', 'Literature Review'),
        ('data_quality', 'Data Quality and Analysis'),
        ('conclusions', 'Conclusions and Implications'),
        ('ethics', 'Ethical Considerations'),
        ('statistical', 'Statistical Analysis'),
        ('reproducibility', 'Reproducibility'),
    ]
    
    SCORING_SCALE_CHOICES = [
        ('1_5', '1-5 Scale'),
        ('1_10', '1-10 Scale'),
        ('excellent_poor', 'Excellent to Poor (5 point)'),
        ('binary', 'Yes/No'),
        ('custom', 'Custom Scale'),
    ]
    
    name = models.CharField(
        max_length=100,
        help_text="Name of the review criteria"
    )
    
    description = models.TextField(
        help_text="Detailed description of what this criteria evaluates"
    )
    
    category = models.CharField(
        max_length=30,
        choices=CRITERIA_CATEGORY_CHOICES,
        help_text="Category/type of the review criteria"
    )
    
    scoring_scale = models.CharField(
        max_length=20,
        choices=SCORING_SCALE_CHOICES,
        default='1_5',
        help_text="Scoring scale used for this criteria"
    )
    
    min_score = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="Minimum possible score"
    )
    
    max_score = models.IntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Maximum possible score"
    )
    
    weight = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.1), MaxValueValidator(10.0)],
        help_text="Weight of this criteria in overall scoring (1.0 = normal weight)"
    )
    
    # Configuration
    is_required = models.BooleanField(
        default=True,
        help_text="Whether reviewers must provide a score for this criteria"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this criteria is currently active and available"
    )
    
    allows_comments = models.BooleanField(
        default=True,
        help_text="Whether reviewers can provide comments for this criteria"
    )
    
    # Usage tracking
    usage_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of times this criteria has been used in reviews"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_criteria',
        help_text="User who created this criteria"
    )
    
    class Meta:
        db_table = 'pas_review_criteria'
        ordering = ['category', 'name']
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['is_active']),
            models.Index(fields=['scoring_scale']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(max_score__gte=models.F('min_score')),
                name='max_score_gte_min_score'
            ),
            models.CheckConstraint(
                check=models.Q(weight__gt=0),
                name='positive_weight'
            ),
        ]
        verbose_name_plural = 'Review Criteria'
    
    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"
    
    def get_score_range_display(self):
        """Return formatted score range display."""
        return f"{self.min_score}-{self.max_score}"
    
    def get_scale_labels(self):
        """Return labels for scoring scale."""
        scale_labels = {
            '1_5': ['Poor', 'Fair', 'Good', 'Very Good', 'Excellent'],
            '1_10': [str(i) for i in range(1, 11)],
            'excellent_poor': ['Excellent', 'Good', 'Satisfactory', 'Poor', 'Very Poor'],
            'binary': ['No', 'Yes'],
            'custom': [str(i) for i in range(self.min_score, self.max_score + 1)],
        }
        return scale_labels.get(self.scoring_scale, [])
    
    def validate_score(self, score):
        """Validate if a score is within the allowed range."""
        if not isinstance(score, (int, float)):
            raise ValidationError("Score must be a number")
        
        if not (self.min_score <= score <= self.max_score):
            raise ValidationError(
                f"Score must be between {self.min_score} and {self.max_score}"
            )
        
        return True
    
    @classmethod
    def get_default_criteria_set(cls):
        """Return the default set of review criteria for standard review."""
        return cls.objects.filter(
            is_active=True,
            is_required=True
        ).order_by('category', 'name')
    
    def increment_usage(self):
        """Increment the usage count for analytics."""
        self.usage_count = models.F('usage_count') + 1
        self.save(update_fields=['usage_count'])


class ReviewTemplate(models.Model):
    """
    Review form templates for different types of reviews and journals.
    
    This model allows creation of customized review forms with specific
    criteria, questions, and requirements for different review contexts.
    """
    
    TEMPLATE_TYPE_CHOICES = [
        ('standard', 'Standard Peer Review'),
        ('statistical', 'Statistical Review'),
        ('ethics', 'Ethics Review'),
        ('methodology', 'Methodology Review'),
        ('fast_track', 'Fast Track Review'),
        ('invited_review', 'Invited Review'),
        ('special_issue', 'Special Issue Review'),
    ]
    
    QUESTION_TYPE_CHOICES = [
        ('rating', 'Rating Scale'),
        ('text', 'Text Area'),
        ('boolean', 'Yes/No'),
        ('multiple_choice', 'Multiple Choice'),
        ('file_upload', 'File Upload'),
    ]
    
    name = models.CharField(
        max_length=100,
        help_text="Name of the review template"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Description of when and how to use this template"
    )
    
    template_type = models.CharField(
        max_length=20,
        choices=TEMPLATE_TYPE_CHOICES,
        default='standard',
        help_text="Type of review this template is designed for"
    )
    
    # Template configuration
    criteria = models.ManyToManyField(
        ReviewCriteria,
        through='ReviewTemplateCriteria',
        related_name='templates',
        help_text="Review criteria included in this template"
    )
    
    instructions = models.TextField(
        blank=True,
        help_text="Instructions for reviewers using this template"
    )
    
    estimated_time_hours = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Estimated time to complete review using this template (in hours)"
    )
    
    # Template settings
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this template is currently active"
    )
    
    is_default = models.BooleanField(
        default=False,
        help_text="Whether this is the default template for its type"
    )
    
    requires_files = models.BooleanField(
        default=False,
        help_text="Whether reviewers must upload files with their review"
    )
    
    allows_anonymous = models.BooleanField(
        default=True,
        help_text="Whether reviews using this template can be anonymous"
    )
    
    # Version control
    version = models.CharField(
        max_length=20,
        default='1.0',
        help_text="Version number of the template"
    )
    
    # Usage tracking
    usage_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of reviews that have used this template"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_templates',
        help_text="User who created this template"
    )
    
    class Meta:
        db_table = 'pas_review_templates'
        ordering = ['template_type', 'name']
        indexes = [
            models.Index(fields=['template_type']),
            models.Index(fields=['is_active']),
            models.Index(fields=['is_default']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['template_type', 'is_default'],
                condition=models.Q(is_default=True),
                name='unique_default_template_per_type'
            ),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_template_type_display()})"
    
    def get_criteria_list(self):
        """Return ordered list of criteria for this template."""
        return self.criteria.filter(
            reviewtemplatecriteria__is_active=True
        ).order_by('reviewtemplatecriteria__order')
    
    def calculate_max_score(self):
        """Calculate maximum possible score for this template."""
        total_score = 0
        for criteria_rel in self.reviewtemplatecriteria_set.filter(is_active=True):
            total_score += criteria_rel.criteria.max_score * criteria_rel.criteria.weight
        return total_score
    
    def increment_usage(self):
        """Increment the usage count for analytics."""
        self.usage_count = models.F('usage_count') + 1
        self.save(update_fields=['usage_count'])
    
    @classmethod
    def get_default_template(cls, template_type='standard'):
        """Get the default template for a given type."""
        try:
            return cls.objects.get(
                template_type=template_type,
                is_default=True,
                is_active=True
            )
        except cls.DoesNotExist:
            # Fallback to first active template of that type
            return cls.objects.filter(
                template_type=template_type,
                is_active=True
            ).first()


class ReviewTemplateCriteria(models.Model):
    """
    Through model for ReviewTemplate and ReviewCriteria relationship.
    
    This model manages the association between templates and criteria,
    including ordering and template-specific configurations.
    """
    
    template = models.ForeignKey(
        ReviewTemplate,
        on_delete=models.CASCADE,
        help_text="The review template"
    )
    
    criteria = models.ForeignKey(
        ReviewCriteria,
        on_delete=models.CASCADE,
        help_text="The review criteria"
    )
    
    order = models.PositiveIntegerField(
        help_text="Order of criteria in the template (1 = first)"
    )
    
    is_required = models.BooleanField(
        default=True,
        help_text="Whether this criteria is required in this template"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this criteria is active in this template"
    )
    
    custom_instructions = models.TextField(
        blank=True,
        help_text="Template-specific instructions for this criteria"
    )
    
    class Meta:
        db_table = 'pas_review_template_criteria'
        ordering = ['template', 'order']
        indexes = [
            models.Index(fields=['template', 'order']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['template', 'criteria'],
                name='unique_template_criteria'
            ),
            models.UniqueConstraint(
                fields=['template', 'order'],
                name='unique_template_order'
            ),
        ]
    
    def __str__(self):
        return f"{self.template.name} - {self.criteria.name}"


class ReviewAssignment(models.Model):
    """
    External reviewer assignments for manuscripts.
    
    This model manages the complete lifecycle of review assignments,
    from invitation through completion, including reviewer replacement workflow.
    """
    
    STATUS_CHOICES = [
        ('invited', 'Invited'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
        ('replaced', 'Replaced'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low Priority'),
        ('normal', 'Normal Priority'),
        ('high', 'High Priority'),
        ('urgent', 'Urgent'),
    ]
    
    manuscript = models.ForeignKey(
        'manuscripts.Manuscript',
        on_delete=models.CASCADE,
        related_name='review_assignments',
        help_text="The manuscript being reviewed"
    )
    
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='review_assignments',
        help_text="The assigned reviewer"
    )
    
    # Assignment details
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='invited',
        db_index=True,
        help_text="Current status of the review assignment"
    )
    
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='normal',
        help_text="Priority level of this review assignment"
    )
    
    # AI matching information
    ai_match_score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="AI-calculated match score between reviewer and manuscript (0.0-1.0)"
    )
    
    ai_match_reasoning = models.TextField(
        blank=True,
        help_text="AI-generated explanation for the match score"
    )
    
    # Assignment workflow
    assigned_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the reviewer was assigned"
    )
    
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='assigned_reviews',
        help_text="Editor who made the assignment"
    )
    
    invitation_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the invitation email was sent"
    )
    
    # Response tracking
    response_deadline = models.DateTimeField(
        help_text="Deadline for reviewer to accept or decline invitation"
    )
    
    review_deadline = models.DateTimeField(
        help_text="Deadline for completing the review"
    )
    
    accepted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the reviewer accepted the assignment"
    )
    
    declined_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the reviewer declined the assignment"
    )
    
    decline_reason = models.CharField(
        max_length=100,
        blank=True,
        choices=[
            ('conflict_of_interest', 'Conflict of Interest'),
            ('insufficient_expertise', 'Insufficient Expertise'),
            ('time_constraints', 'Time Constraints'),
            ('workload', 'Current Workload Too High'),
            ('technical_issues', 'Technical/Language Issues'),
            ('other', 'Other Reason'),
        ],
        help_text="Reason for declining the review (if declined)"
    )
    
    decline_notes = models.TextField(
        blank=True,
        help_text="Additional notes about declining (private to editors)"
    )
    
    # Completion tracking
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the review was completed"
    )
    
    days_to_complete = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Number of days taken to complete the review"
    )
    
    # Reminder system
    reminder_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of reminder emails sent"
    )
    
    last_reminder_sent = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the last reminder was sent"
    )
    
    # Replacement workflow
    replaced_by = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replaces',
        help_text="The assignment that replaced this one"
    )
    
    replacement_reason = models.TextField(
        blank=True,
        help_text="Reason for reviewer replacement"
    )
    
    # Performance metrics
    quality_score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)],
        help_text="Editor-assigned quality score for the review (0.0-5.0)"
    )
    
    timeliness_score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)],
        help_text="Calculated timeliness score based on deadline adherence"
    )
    
    class Meta:
        db_table = 'pas_review_assignments'
        ordering = ['-assigned_at']
        indexes = [
            models.Index(fields=['manuscript', 'status']),
            models.Index(fields=['reviewer', 'status']),
            models.Index(fields=['status', 'assigned_at']),
            models.Index(fields=['response_deadline']),
            models.Index(fields=['review_deadline']),
            models.Index(fields=['ai_match_score']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['manuscript', 'reviewer'],
                condition=models.Q(status__in=['invited', 'accepted', 'in_progress']),
                name='unique_active_reviewer_per_manuscript'
            ),
            models.CheckConstraint(
                check=models.Q(review_deadline__gt=models.F('response_deadline')),
                name='review_deadline_after_response_deadline'
            ),
        ]
    
    def __str__(self):
        return f"Review Assignment: {self.reviewer.get_full_name()} - {self.manuscript.tracking_id}"
    
    def save(self, *args, **kwargs):
        """Override save to calculate completion time and timeliness score."""
        # Calculate days to complete if just completed
        if self.status == 'completed' and self.completed_at and not self.days_to_complete:
            if self.accepted_at:
                delta = self.completed_at - self.accepted_at
                self.days_to_complete = delta.days
            
            # Calculate timeliness score
            if self.review_deadline:
                if self.completed_at <= self.review_deadline:
                    # Early completion gets higher score
                    days_early = (self.review_deadline - self.completed_at).days
                    self.timeliness_score = min(5.0, 4.0 + (days_early / 7) * 1.0)
                else:
                    # Late completion gets lower score
                    days_late = (self.completed_at - self.review_deadline).days
                    self.timeliness_score = max(1.0, 4.0 - (days_late / 7) * 1.0)
        
        super().save(*args, **kwargs)
    
    def is_overdue(self):
        """Check if the assignment is past its deadline."""
        if self.status in ['completed', 'cancelled', 'replaced', 'declined']:
            return False
        
        now = timezone.now()
        
        if self.status == 'invited':
            return now > self.response_deadline
        else:
            return now > self.review_deadline
    
    def get_days_until_deadline(self):
        """Calculate days until relevant deadline."""
        now = timezone.now()
        
        if self.status == 'invited':
            deadline = self.response_deadline
        else:
            deadline = self.review_deadline
        
        if deadline:
            delta = deadline - now
            return delta.days if delta.days >= 0 else 0
        return None
    
    def can_accept(self):
        """Check if the assignment can still be accepted."""
        return (
            self.status == 'invited' and
            not self.is_overdue() and
            self.reviewer.can_accept_review()
        )
    
    def can_decline(self):
        """Check if the assignment can be declined."""
        return self.status in ['invited', 'accepted']
    
    def can_complete(self):
        """Check if the review can be completed."""
        return self.status in ['accepted', 'in_progress']
    
    def accept_assignment(self, user=None):
        """Accept the review assignment."""
        if not self.can_accept():
            raise ValidationError("Assignment cannot be accepted in current state")
        
        with transaction.atomic():
            self.status = 'accepted'
            self.accepted_at = timezone.now()
            self.save()
            
            # Log activity
            if user:
                from apps.users.models import UserActivityLog
                UserActivityLog.log_activity(
                    user=user,
                    action='review_accepted',
                    description=f'Accepted review for manuscript {self.manuscript.tracking_id}'
                )
    
    def decline_assignment(self, reason='', notes='', user=None):
        """Decline the review assignment."""
        if not self.can_decline():
            raise ValidationError("Assignment cannot be declined in current state")
        
        with transaction.atomic():
            self.status = 'declined'
            self.declined_at = timezone.now()
            self.decline_reason = reason
            self.decline_notes = notes
            self.save()
            
            # Log activity
            if user:
                from apps.users.models import UserActivityLog
                UserActivityLog.log_activity(
                    user=user,
                    action='review_declined',
                    description=f'Declined review for manuscript {self.manuscript.tracking_id}: {reason}'
                )
    
    def start_review(self, user=None):
        """Mark review as in progress."""
        if self.status != 'accepted':
            raise ValidationError("Can only start accepted reviews")
        
        self.status = 'in_progress'
        self.save()
        
        if user:
            from apps.users.models import UserActivityLog
            UserActivityLog.log_activity(
                user=user,
                action='review_started',
                description=f'Started review for manuscript {self.manuscript.tracking_id}'
            )
    
    def complete_review(self, user=None):
        """Mark review as completed."""
        if not self.can_complete():
            raise ValidationError("Review cannot be completed in current state")
        
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()
        
        if user:
            from apps.users.models import UserActivityLog
            UserActivityLog.log_activity(
                user=user,
                action='review_completed',
                description=f'Completed review for manuscript {self.manuscript.tracking_id}'
            )
    
    def send_reminder(self):
        """Send reminder email and update tracking."""
        # This will be implemented in the notification service
        self.reminder_count += 1
        self.last_reminder_sent = timezone.now()
        self.save(update_fields=['reminder_count', 'last_reminder_sent'])
    
    @classmethod
    def get_overdue_assignments(cls, days_overdue=1):
        """Get assignments that are overdue by specified days."""
        cutoff_date = timezone.now() - timedelta(days=days_overdue)
        
        return cls.objects.filter(
            models.Q(
                status='invited',
                response_deadline__lt=cutoff_date
            ) | models.Q(
                status__in=['accepted', 'in_progress'],
                review_deadline__lt=cutoff_date
            )
        )
    
    @classmethod
    def get_reviewer_workload(cls, reviewer, status_filter=None):
        """Get current workload for a reviewer."""
        queryset = cls.objects.filter(reviewer=reviewer)
        
        if status_filter:
            if isinstance(status_filter, str):
                status_filter = [status_filter]
            queryset = queryset.filter(status__in=status_filter)
        else:
            # Default to active assignments
            queryset = queryset.filter(status__in=['accepted', 'in_progress'])
        
        return queryset.count()


class Review(models.Model):
    """
    Peer review data and evaluations submitted by external reviewers.
    
    This model contains the actual review content, scores, recommendations,
    and comments provided by reviewers for manuscript evaluation.
    """
    
    RECOMMENDATION_CHOICES = [
        ('accept', 'Accept'),
        ('minor_revisions', 'Accept with Minor Revisions'),
        ('major_revisions', 'Major Revisions Required'),
        ('reject', 'Reject'),
        ('reject_encourage_resubmit', 'Reject - Encourage Resubmission'),
    ]
    
    CONFIDENCE_LEVEL_CHOICES = [
        ('low', 'Low Confidence'),
        ('medium', 'Medium Confidence'),
        ('high', 'High Confidence'),
        ('expert', 'Expert Knowledge'),
    ]
    
    assignment = models.OneToOneField(
        ReviewAssignment,
        on_delete=models.CASCADE,
        related_name='review',
        help_text="The review assignment this review belongs to"
    )
    
    template = models.ForeignKey(
        ReviewTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviews',
        help_text="The review template used for this review"
    )
    
    # Overall recommendation
    recommendation = models.CharField(
        max_length=30,
        choices=RECOMMENDATION_CHOICES,
        help_text="Overall recommendation for the manuscript"
    )
    
    confidence_level = models.CharField(
        max_length=10,
        choices=CONFIDENCE_LEVEL_CHOICES,
        default='medium',
        help_text="Reviewer's confidence level in their assessment"
    )
    
    # Review content
    summary = models.TextField(
        help_text="Summary of the manuscript and key findings"
    )
    
    strengths = models.TextField(
        help_text="Major strengths of the manuscript"
    )
    
    weaknesses = models.TextField(
        help_text="Major weaknesses and areas for improvement"
    )
    
    # Comments (separate public/confidential)
    comments_to_authors = models.TextField(
        blank=True,
        help_text="Comments that will be shared with authors"
    )
    
    confidential_comments = models.TextField(
        blank=True,
        help_text="Confidential comments for editors only"
    )
    
    # Detailed feedback
    methodology_comments = models.TextField(
        blank=True,
        help_text="Specific comments on methodology"
    )
    
    results_comments = models.TextField(
        blank=True,
        help_text="Comments on results and analysis"
    )
    
    discussion_comments = models.TextField(
        blank=True,
        help_text="Comments on discussion and conclusions"
    )
    
    # Scoring
    overall_score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)],
        help_text="Overall numerical score (calculated from criteria scores)"
    )
    
    # Specific assessments
    originality_score = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Originality and significance (1-5)"
    )
    
    methodology_score = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Research methodology quality (1-5)"
    )
    
    clarity_score = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Clarity of presentation (1-5)"
    )
    
    significance_score = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Scientific significance (1-5)"
    )
    
    # Quality metrics
    completeness_score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Completeness of the review (0.0-1.0, calculated)"
    )
    
    word_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Total word count of review text"
    )
    
    # Review flags
    is_anonymous = models.BooleanField(
        default=True,
        help_text="Whether this review should remain anonymous to authors"
    )
    
    has_conflicts = models.BooleanField(
        default=False,
        help_text="Whether reviewer disclosed any conflicts of interest"
    )
    
    conflict_details = models.TextField(
        blank=True,
        help_text="Details about conflicts of interest (if any)"
    )
    
    # Recommendations for authors
    requires_statistics_review = models.BooleanField(
        default=False,
        help_text="Whether manuscript requires additional statistical review"
    )
    
    requires_ethics_review = models.BooleanField(
        default=False,
        help_text="Whether manuscript requires ethics committee review"
    )
    
    requires_language_editing = models.BooleanField(
        default=False,
        help_text="Whether manuscript requires professional language editing"
    )
    
    # Metadata
    submitted_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the review was submitted"
    )
    
    last_modified = models.DateTimeField(
        auto_now=True,
        help_text="When the review was last modified"
    )
    
    is_draft = models.BooleanField(
        default=True,
        help_text="Whether this review is still in draft status"
    )
    
    # Version control for revisions
    version = models.PositiveIntegerField(
        default=1,
        help_text="Version number of this review"
    )
    
    class Meta:
        db_table = 'pas_reviews'
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['assignment']),
            models.Index(fields=['recommendation']),
            models.Index(fields=['overall_score']),
            models.Index(fields=['submitted_at']),
            models.Index(fields=['is_draft']),
            models.Index(fields=['confidence_level']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(overall_score__isnull=True) | models.Q(
                    overall_score__gte=0.0, overall_score__lte=10.0
                ),
                name='valid_overall_score_range'
            ),
        ]
    
    def __str__(self):
        return f"Review: {self.assignment.manuscript.tracking_id} by {self.assignment.reviewer.get_full_name()}"
    
    def save(self, *args, **kwargs):
        """Override save to calculate derived metrics."""
        # Calculate completeness score
        self.completeness_score = self.calculate_completeness()
        
        # Calculate word count
        self.word_count = self.calculate_word_count()
        
        # Calculate overall score from individual scores
        if not self.overall_score:
            self.overall_score = self.calculate_overall_score()
        
        super().save(*args, **kwargs)
    
    def calculate_completeness(self):
        """Calculate how complete the review is (0.0-1.0)."""
        required_fields = [
            'recommendation', 'summary', 'strengths', 'weaknesses'
        ]
        
        optional_fields = [
            'comments_to_authors', 'methodology_comments', 
            'results_comments', 'discussion_comments'
        ]
        
        required_score = 0
        for field in required_fields:
            if getattr(self, field, None):
                required_score += 1
        
        optional_score = 0
        for field in optional_fields:
            if getattr(self, field, None):
                optional_score += 1
        
        # Required fields count for 80%, optional for 20%
        completeness = (required_score / len(required_fields)) * 0.8
        completeness += (optional_score / len(optional_fields)) * 0.2
        
        return round(completeness, 2)
    
    def calculate_word_count(self):
        """Calculate total word count of review text."""
        text_fields = [
            'summary', 'strengths', 'weaknesses', 'comments_to_authors',
            'methodology_comments', 'results_comments', 'discussion_comments'
        ]
        
        total_words = 0
        for field in text_fields:
            text = getattr(self, field, '') or ''
            total_words += len(text.split())
        
        return total_words
    
    def calculate_overall_score(self):
        """Calculate overall score from individual criteria scores."""
        scores = [
            self.originality_score,
            self.methodology_score,
            self.clarity_score,
            self.significance_score,
        ]
        
        valid_scores = [s for s in scores if s is not None]
        
        if valid_scores:
            return round(sum(valid_scores) / len(valid_scores) * 2, 1)  # Convert 1-5 to 1-10 scale
        
        return None
    
    def get_recommendation_display_class(self):
        """Return CSS class for recommendation display."""
        classes = {
            'accept': 'pas-status-approved',
            'minor_revisions': 'pas-status-revision',
            'major_revisions': 'pas-status-warning',
            'reject': 'pas-status-rejected',
            'reject_encourage_resubmit': 'pas-status-rejected',
        }
        return classes.get(self.recommendation, 'pas-status-badge')
    
    def get_scores_summary(self):
        """Return a summary of all scores."""
        scores = {
            'Originality': self.originality_score,
            'Methodology': self.methodology_score,
            'Clarity': self.clarity_score,
            'Significance': self.significance_score,
        }
        
        return {k: v for k, v in scores.items() if v is not None}
    
    def is_positive_review(self):
        """Check if this is a positive recommendation."""
        return self.recommendation in ['accept', 'minor_revisions']
    
    def is_negative_review(self):
        """Check if this is a negative recommendation."""
        return self.recommendation in ['reject', 'reject_encourage_resubmit']
    
    def requires_revision(self):
        """Check if review recommends revisions."""
        return self.recommendation in ['minor_revisions', 'major_revisions']
    
    def finalize_review(self):
        """Mark review as final and complete the assignment."""
        if self.is_draft:
            self.is_draft = False
            self.save()
            
            # Complete the assignment
            self.assignment.complete_review()
    
    @classmethod
    def get_manuscript_review_summary(cls, manuscript):
        """Get aggregated review data for a manuscript."""
        reviews = cls.objects.filter(
            assignment__manuscript=manuscript,
            is_draft=False
        )
        
        if not reviews.exists():
            return None
        
        # Calculate aggregated metrics
        recommendations = {}
        scores = []
        
        for review in reviews:
            rec = review.recommendation
            recommendations[rec] = recommendations.get(rec, 0) + 1
            
            if review.overall_score:
                scores.append(review.overall_score)
        
        return {
            'total_reviews': reviews.count(),
            'recommendations': recommendations,
            'average_score': round(sum(scores) / len(scores), 1) if scores else None,
            'score_range': [min(scores), max(scores)] if scores else None,
        }


class ReviewCriteriaScore(models.Model):
    """
    Individual scores for specific review criteria within a review.
    
    This model stores the detailed scoring for each criteria in a review,
    supporting the structured evaluation process and weighted scoring.
    """
    
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name='criteria_scores',
        help_text="The review this score belongs to"
    )
    
    criteria = models.ForeignKey(
        ReviewCriteria,
        on_delete=models.CASCADE,
        related_name='scores',
        help_text="The criteria being scored"
    )
    
    score = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)],
        help_text="Numerical score for this criteria"
    )
    
    comments = models.TextField(
        blank=True,
        help_text="Specific comments for this criteria"
    )
    
    # Confidence in this specific assessment
    confidence = models.CharField(
        max_length=10,
        choices=Review.CONFIDENCE_LEVEL_CHOICES,
        default='medium',
        help_text="Reviewer's confidence in this specific assessment"
    )
    
    class Meta:
        db_table = 'pas_review_criteria_scores'
        ordering = ['review', 'criteria']
        indexes = [
            models.Index(fields=['review']),
            models.Index(fields=['criteria']),
            models.Index(fields=['score']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['review', 'criteria'],
                name='unique_review_criteria_score'
            ),
        ]
    
    def __str__(self):
        return f"{self.review.assignment.manuscript.tracking_id} - {self.criteria.name}: {self.score}"
    
    def clean(self):
        """Custom validation for scores."""
        super().clean()
        
        if self.criteria:
            try:
                self.criteria.validate_score(self.score)
            except ValidationError as e:
                raise ValidationError({'score': e.message})
    
    def get_weighted_score(self):
        """Calculate weighted score using criteria weight."""
        return self.score * self.criteria.weight
    
    def get_score_label(self):
        """Get human-readable label for the score."""
        labels = self.criteria.get_scale_labels()
        if labels and isinstance(self.score, int) and 1 <= self.score <= len(labels):
            return labels[int(self.score) - 1]
        return str(self.score)


class ReviewFile(models.Model):
    """
    Files uploaded by reviewers as part of their review.
    
    This model manages reviewer-provided files such as annotated manuscripts,
    additional data, or supplementary review materials.
    """
    
    FILE_TYPE_CHOICES = [
        ('annotated_manuscript', 'Annotated Manuscript'),
        ('review_report', 'Review Report'),
        ('supplementary_data', 'Supplementary Data'),
        ('figures', 'Figures/Charts'),
        ('references', 'Additional References'),
        ('other', 'Other'),
    ]
    
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name='files',
        help_text="The review this file belongs to"
    )
    
    file_type = models.CharField(
        max_length=30,
        choices=FILE_TYPE_CHOICES,
        help_text="Type/category of the uploaded file"
    )
    
    # File information
    original_filename = models.CharField(
        max_length=255,
        help_text="Original name of the uploaded file"
    )
    
    stored_filename = models.CharField(
        max_length=255,
        help_text="Name of the file as stored in the system"
    )
    
    file_path = models.CharField(
        max_length=500,
        help_text="Full path to the stored file"
    )
    
    file_size = models.PositiveIntegerField(
        help_text="Size of the file in bytes"
    )
    
    file_extension = models.CharField(
        max_length=10,
        help_text="File extension (without dot)"
    )
    
    mime_type = models.CharField(
        max_length=100,
        blank=True,
        help_text="MIME type of the file"
    )
    
    # File description
    description = models.TextField(
        blank=True,
        help_text="Description of the file and its relevance to the review"
    )
    
    # Security and access
    file_hash = models.CharField(
        max_length=64,
        help_text="SHA-256 hash of the file for integrity checking"
    )
    
    is_confidential = models.BooleanField(
        default=True,
        help_text="Whether file is confidential to editors only"
    )
    
    # Upload information
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the file was uploaded"
    )
    
    class Meta:
        db_table = 'pas_review_files'
        ordering = ['review', 'uploaded_at']
        indexes = [
            models.Index(fields=['review']),
            models.Index(fields=['file_type']),
            models.Index(fields=['uploaded_at']),
        ]
    
    def __str__(self):
        return f"{self.original_filename} ({self.get_file_type_display()})"
    
    def get_file_size_display(self):
        """Return human-readable file size."""
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        elif self.file_size < 1024 * 1024 * 1024:
            return f"{self.file_size / (1024 * 1024):.1f} MB"
        else:
            return f"{self.file_size / (1024 * 1024 * 1024):.1f} GB"
    
    def can_access(self, user):
        """Check if user can access this file."""
        if user.is_anonymous:
            return False
        
        # Reviewer who uploaded the file can always access
        if user == self.review.assignment.reviewer:
            return True
        
        # Editors can access all review files
        if user.role in ['administrator', 'editor_in_chief', 'journal_editor', 'section_editor']:
            return True
        
        # Authors can access non-confidential files only
        if not self.is_confidential:
            manuscript = self.review.assignment.manuscript
            if manuscript.can_view(user):
                return True
        
        return False


class ReviewerPerformance(models.Model):
    """
    Reviewer performance tracking and analytics.
    
    This model maintains performance metrics for reviewers to support
    future assignment decisions and reviewer management.
    """
    
    reviewer = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='performance',
        help_text="The reviewer whose performance is being tracked"
    )
    
    # Review statistics
    total_assignments = models.PositiveIntegerField(
        default=0,
        help_text="Total number of review assignments received"
    )
    
    completed_reviews = models.PositiveIntegerField(
        default=0,
        help_text="Number of reviews completed"
    )
    
    declined_reviews = models.PositiveIntegerField(
        default=0,
        help_text="Number of reviews declined"
    )
    
    overdue_reviews = models.PositiveIntegerField(
        default=0,
        help_text="Number of reviews completed late"
    )
    
    # Performance metrics
    average_completion_days = models.FloatField(
        null=True,
        blank=True,
        help_text="Average days to complete a review"
    )
    
    average_quality_score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)],
        help_text="Average quality score from editors (0.0-5.0)"
    )
    
    average_timeliness_score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)],
        help_text="Average timeliness score (0.0-5.0)"
    )
    
    # Reliability metrics
    completion_rate = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Percentage of assigned reviews completed (0.0-1.0)"
    )
    
    on_time_rate = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Percentage of reviews completed on time (0.0-1.0)"
    )
    
    decline_rate = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Percentage of assignments declined (0.0-1.0)"
    )
    
    # Recent activity
    last_assignment_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date of most recent review assignment"
    )
    
    last_completed_review = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date of most recently completed review"
    )
    
    # Performance rating
    overall_rating = models.CharField(
        max_length=20,
        choices=[
            ('excellent', 'Excellent'),
            ('good', 'Good'),
            ('satisfactory', 'Satisfactory'),
            ('needs_improvement', 'Needs Improvement'),
            ('poor', 'Poor'),
        ],
        default='satisfactory',
        help_text="Overall performance rating"
    )
    
    # Expertise tracking
    review_areas = models.JSONField(
        default=dict,
        help_text="Dictionary of research areas and review counts"
    )
    
    # Metadata
    last_updated = models.DateTimeField(
        auto_now=True,
        help_text="When performance metrics were last updated"
    )
    
    class Meta:
        db_table = 'pas_reviewer_performance'
        indexes = [
            models.Index(fields=['reviewer']),
            models.Index(fields=['overall_rating']),
            models.Index(fields=['completion_rate']),
            models.Index(fields=['average_quality_score']),
        ]
    
    def __str__(self):
        return f"Performance: {self.reviewer.get_full_name()} ({self.overall_rating})"
    
    def update_metrics(self):
        """Recalculate all performance metrics based on current data."""
        assignments = ReviewAssignment.objects.filter(reviewer=self.reviewer)
        
        # Update basic counts
        self.total_assignments = assignments.count()
        self.completed_reviews = assignments.filter(status='completed').count()
        self.declined_reviews = assignments.filter(status='declined').count()
        self.overdue_reviews = assignments.filter(
            status='completed',
            completed_at__gt=models.F('review_deadline')
        ).count()
        
        # Calculate rates
        if self.total_assignments > 0:
            self.completion_rate = self.completed_reviews / self.total_assignments
            self.decline_rate = self.declined_reviews / self.total_assignments
            
            if self.completed_reviews > 0:
                self.on_time_rate = (self.completed_reviews - self.overdue_reviews) / self.completed_reviews
        
        # Calculate average completion days
        completed_assignments = assignments.filter(
            status='completed',
            days_to_complete__isnull=False
        )
        
        if completed_assignments.exists():
            total_days = sum(a.days_to_complete for a in completed_assignments)
            self.average_completion_days = total_days / completed_assignments.count()
        
        # Calculate average scores
        scored_assignments = assignments.filter(
            status='completed',
            quality_score__isnull=False
        )
        
        if scored_assignments.exists():
            total_quality = sum(a.quality_score for a in scored_assignments)
            self.average_quality_score = total_quality / scored_assignments.count()
        
        timed_assignments = assignments.filter(
            status='completed',
            timeliness_score__isnull=False
        )
        
        if timed_assignments.exists():
            total_timeliness = sum(a.timeliness_score for a in timed_assignments)
            self.average_timeliness_score = total_timeliness / timed_assignments.count()
        
        # Update dates
        latest_assignment = assignments.order_by('-assigned_at').first()
        if latest_assignment:
            self.last_assignment_date = latest_assignment.assigned_at
        
        latest_completed = assignments.filter(status='completed').order_by('-completed_at').first()
        if latest_completed:
            self.last_completed_review = latest_completed.completed_at
        
        # Calculate overall rating
        self.overall_rating = self.calculate_overall_rating()
        
        self.save()
    
    def calculate_overall_rating(self):
        """Calculate overall performance rating based on metrics."""
        if self.total_assignments < 3:
            return 'satisfactory'  # Not enough data
        
        # Weight different factors
        completion_weight = 0.4
        timeliness_weight = 0.3
        quality_weight = 0.3
        
        score = 0
        
        # Completion rate factor
        if self.completion_rate >= 0.9:
            score += completion_weight * 1.0
        elif self.completion_rate >= 0.8:
            score += completion_weight * 0.8
        elif self.completion_rate >= 0.7:
            score += completion_weight * 0.6
        else:
            score += completion_weight * 0.4
        
        # Timeliness factor
        if self.on_time_rate >= 0.9:
            score += timeliness_weight * 1.0
        elif self.on_time_rate >= 0.8:
            score += timeliness_weight * 0.8
        elif self.on_time_rate >= 0.7:
            score += timeliness_weight * 0.6
        else:
            score += timeliness_weight * 0.4
        
        # Quality factor
        if self.average_quality_score:
            if self.average_quality_score >= 4.5:
                score += quality_weight * 1.0
            elif self.average_quality_score >= 4.0:
                score += quality_weight * 0.8
            elif self.average_quality_score >= 3.5:
                score += quality_weight * 0.6
            else:
                score += quality_weight * 0.4
        else:
            score += quality_weight * 0.7  # Neutral for no quality data
        
        # Convert to rating
        if score >= 0.9:
            return 'excellent'
        elif score >= 0.8:
            return 'good'
        elif score >= 0.6:
            return 'satisfactory'
        elif score >= 0.4:
            return 'needs_improvement'
        else:
            return 'poor'
    
    def get_rating_color_class(self):
        """Return CSS class for rating display."""
        colors = {
            'excellent': 'pas-status-approved',
            'good': 'pas-status-success',
            'satisfactory': 'pas-status-info',
            'needs_improvement': 'pas-status-warning',
            'poor': 'pas-status-rejected',
        }
        return colors.get(self.overall_rating, 'pas-status-badge')
    
    def is_available_for_assignment(self):
        """Check if reviewer should be considered for new assignments."""
        # Basic availability check
        if not self.reviewer.is_available or not self.reviewer.can_review():
            return False
        
        # Performance-based availability
        if self.overall_rating == 'poor':
            return False
        
        # Check recent decline rate
        if self.decline_rate > 0.7:  # Declining more than 70%
            return False
        
        return True
    
    @classmethod
    def update_all_metrics(cls):
        """Update performance metrics for all reviewers."""
        for performance in cls.objects.all():
            performance.update_metrics()
    
    @classmethod
    def get_top_performers(cls, limit=10):
        """Get top-performing reviewers."""
        return cls.objects.filter(
            overall_rating__in=['excellent', 'good'],
            total_assignments__gte=5
        ).order_by(
            '-average_quality_score',
            '-completion_rate',
            '-on_time_rate'
        )[:limit]