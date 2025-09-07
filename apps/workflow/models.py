"""
Workflow models for PAS Publication Workflow System.

This module contains all models related to workflow management, state transitions,
and audit trails for manuscript processing through the publication pipeline.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from datetime import timedelta
import logging
import json

logger = logging.getLogger('pas')


class WorkflowTemplate(models.Model):
    """
    Configurable workflow templates for different journal types and processes.
    
    This model allows customization of workflow steps, deadlines, and requirements
    based on journal-specific needs and manuscript types.
    """
    
    TEMPLATE_TYPE_CHOICES = [
        ('standard', 'Standard Review Process'),
        ('fast_track', 'Fast Track Review'),
        ('expedited', 'Expedited Review'),
        ('editorial_only', 'Editorial Decision Only'),
        ('invited', 'Invited Manuscript'),
        ('special_issue', 'Special Issue'),
    ]
    
    name = models.CharField(
        max_length=100,
        help_text="Name of the workflow template"
    )
    
    template_type = models.CharField(
        max_length=20,
        choices=TEMPLATE_TYPE_CHOICES,
        default='standard',
        help_text="Type of workflow template"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Description of the workflow template and its use cases"
    )
    
    # Template configuration
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this template is active and can be used"
    )
    
    is_default = models.BooleanField(
        default=False,
        help_text="Whether this is the default template for new manuscripts"
    )
    
    # Manuscript type applicability
    applicable_manuscript_types = models.JSONField(
        default=list,
        help_text="List of manuscript types this template applies to"
    )
    
    # Step configuration
    steps_configuration = models.JSONField(
        default=dict,
        help_text="JSON configuration of workflow steps and their properties"
    )
    
    # Default deadlines (in days)
    je_assessment_days = models.PositiveIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
        help_text="Days allocated for Journal Editor assessment"
    )
    
    se_evaluation_days = models.PositiveIntegerField(
        default=14,
        validators=[MinValueValidator(1), MaxValueValidator(60)],
        help_text="Days allocated for Section Editor evaluation"
    )
    
    reviewer_assignment_days = models.PositiveIntegerField(
        default=7,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
        help_text="Days allocated for reviewer assignment"
    )
    
    external_review_days = models.PositiveIntegerField(
        default=21,
        validators=[MinValueValidator(7), MaxValueValidator(90)],
        help_text="Days allocated for external review"
    )
    
    author_revision_days = models.PositiveIntegerField(
        default=30,
        validators=[MinValueValidator(7), MaxValueValidator(180)],
        help_text="Days allocated for author revision"
    )
    
    final_decision_days = models.PositiveIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
        help_text="Days allocated for final decision"
    )
    
    # Quality requirements
    min_reviewers_required = models.PositiveIntegerField(
        default=2,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Minimum number of reviewers required"
    )
    
    require_statistical_review = models.BooleanField(
        default=False,
        help_text="Whether statistical review is required"
    )
    
    require_ethics_review = models.BooleanField(
        default=False,
        help_text="Whether ethics review is required"
    )
    
    # Metadata
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_workflow_templates',
        help_text="User who created this template"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_workflow_templates'
        ordering = ['name']
        indexes = [
            models.Index(fields=['template_type']),
            models.Index(fields=['is_active', 'is_default']),
            models.Index(fields=['created_at']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(min_reviewers_required__gte=1),
                name='positive_min_reviewers'
            ),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_template_type_display()})"
    
    def save(self, *args, **kwargs):
        """Override save to ensure only one default template exists."""
        if self.is_default:
            # Ensure only one default template exists
            WorkflowTemplate.objects.filter(is_default=True).update(is_default=False)
        
        super().save(*args, **kwargs)
    
    def get_step_deadline_days(self, step_type):
        """Get the deadline days for a specific step type."""
        deadline_mapping = {
            'je_assessment': self.je_assessment_days,
            'se_evaluation': self.se_evaluation_days,
            'reviewer_assignment': self.reviewer_assignment_days,
            'external_review': self.external_review_days,
            'author_revision': self.author_revision_days,
            'final_decision': self.final_decision_days,
        }
        return deadline_mapping.get(step_type, 7)  # Default 7 days
    
    def get_total_estimated_days(self):
        """Calculate total estimated processing time for this template."""
        return (
            self.je_assessment_days +
            self.se_evaluation_days +
            self.reviewer_assignment_days +
            self.external_review_days +
            self.final_decision_days
        )
    
    @classmethod
    def get_default_template(cls):
        """Get the default workflow template."""
        try:
            return cls.objects.get(is_default=True, is_active=True)
        except cls.DoesNotExist:
            # Create a default template if none exists
            return cls.objects.create(
                name="Standard Review Process",
                template_type='standard',
                description="Default workflow template for standard manuscript review",
                is_default=True,
                is_active=True
            )
    
    def clean(self):
        """Custom validation for workflow template."""
        super().clean()
        
        # Validate steps configuration if provided
        if self.steps_configuration:
            try:
                if not isinstance(self.steps_configuration, dict):
                    raise ValidationError("Steps configuration must be a dictionary")
            except (TypeError, ValueError):
                raise ValidationError("Invalid steps configuration format")


class WorkflowStep(models.Model):
    """
    Individual workflow stages for manuscript processing.
    
    This model represents each step in the publication workflow with status tracking,
    deadline management, and assignment to specific users.
    """
    
    STEP_TYPE_CHOICES = [
        ('submitted', 'Initial Submission'),
        ('je_assessment', 'Journal Editor Assessment'),
        ('se_evaluation', 'Section Editor Evaluation'),
        ('reviewer_assignment', 'Reviewer Assignment'),
        ('external_review', 'External Review'),
        ('statistical_review', 'Statistical Review'),
        ('ethics_review', 'Ethics Review'),
        ('author_revision', 'Author Revision'),
        ('resubmission_review', 'Resubmission Review'),
        ('final_decision', 'Final Decision'),
        ('copyediting', 'Copyediting'),
        ('proofreading', 'Proofreading'),
        ('published', 'Published'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active/In Progress'),
        ('completed', 'Completed'),
        ('skipped', 'Skipped'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    # Basic step information
    manuscript = models.ForeignKey(
        'manuscripts.Manuscript',
        on_delete=models.CASCADE,
        related_name='workflow_steps',
        help_text="The manuscript this step belongs to"
    )
    
    workflow_template = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="The workflow template this step follows"
    )
    
    step_type = models.CharField(
        max_length=30,
        choices=STEP_TYPE_CHOICES,
        help_text="Type of workflow step"
    )
    
    step_order = models.PositiveIntegerField(
        help_text="Order of this step in the workflow (1-based)"
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Current status of the workflow step"
    )
    
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='normal',
        help_text="Priority level of this step"
    )
    
    # Assignment and responsibility
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_workflow_steps',
        help_text="User responsible for completing this step"
    )
    
    assigned_group = models.CharField(
        max_length=50,
        blank=True,
        help_text="Group or role responsible for this step"
    )
    
    # Timing and deadlines
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this step was created"
    )
    
    started_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When work on this step began"
    )
    
    deadline = models.DateTimeField(
        help_text="Deadline for completing this step"
    )
    
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this step was completed"
    )
    
    # Step-specific data and outcome
    step_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Step-specific data and configuration"
    )
    
    outcome = models.CharField(
        max_length=100,
        blank=True,
        help_text="Outcome or result of this step"
    )
    
    outcome_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Structured data about the step outcome"
    )
    
    # Notes and comments
    notes = models.TextField(
        blank=True,
        help_text="Internal notes about this workflow step"
    )
    
    public_notes = models.TextField(
        blank=True,
        help_text="Notes visible to authors and other participants"
    )
    
    # Performance tracking
    estimated_duration_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Estimated duration for this step in days"
    )
    
    actual_duration_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Actual duration this step took in days"
    )
    
    # Automation flags
    is_automated = models.BooleanField(
        default=False,
        help_text="Whether this step is automated"
    )
    
    auto_advance = models.BooleanField(
        default=False,
        help_text="Whether to automatically advance to next step upon completion"
    )
    
    # Metadata
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_workflow_steps',
        help_text="User who created this step"
    )
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_workflow_steps'
        ordering = ['manuscript', 'step_order']
        indexes = [
            models.Index(fields=['manuscript', 'step_order']),
            models.Index(fields=['manuscript', 'status']),
            models.Index(fields=['assigned_to', 'status']),
            models.Index(fields=['step_type', 'status']),
            models.Index(fields=['deadline']),
            models.Index(fields=['status', 'deadline']),
            models.Index(fields=['priority', 'status']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['manuscript', 'step_order'],
                name='unique_manuscript_step_order'
            ),
            models.CheckConstraint(
                check=models.Q(step_order__gt=0),
                name='positive_step_order'
            ),
        ]
    
    def __str__(self):
        return f"{self.manuscript.tracking_id} - {self.get_step_type_display()} (Step {self.step_order})"
    
    def save(self, *args, **kwargs):
        """Override save to calculate durations and update manuscript status."""
        # Calculate actual duration if completed
        if self.completed_at and self.started_at and not self.actual_duration_days:
            duration = self.completed_at - self.started_at
            self.actual_duration_days = max(1, duration.days)
        
        # Set deadline if not provided
        if not self.deadline and self.workflow_template:
            deadline_days = self.workflow_template.get_step_deadline_days(self.step_type)
            self.deadline = timezone.now() + timedelta(days=deadline_days)
        
        # Update status based on timing
        if self.status == 'active' and timezone.now() > self.deadline:
            self.status = 'overdue'
        
        super().save(*args, **kwargs)
        
        # Update manuscript status based on current workflow step
        if self.status == 'completed' and self.auto_advance:
            self.advance_workflow()
    
    def start_step(self, user=None):
        """Mark this step as started."""
        if self.status == 'pending':
            self.status = 'active'
            self.started_at = timezone.now()
            if user:
                self.assigned_to = user
            self.save()
            
            # Log the step start
            WorkflowHistory.objects.create(
                manuscript=self.manuscript,
                step=self,
                action='step_started',
                user=user,
                notes=f"Started {self.get_step_type_display()} step"
            )
    
    def complete_step(self, outcome='', outcome_data=None, user=None, notes=''):
        """Mark this step as completed."""
        if self.status in ['active', 'overdue']:
            self.status = 'completed'
            self.completed_at = timezone.now()
            self.outcome = outcome
            self.outcome_data = outcome_data or {}
            if notes:
                self.notes = notes
            self.save()
            
            # Log the step completion
            WorkflowHistory.objects.create(
                manuscript=self.manuscript,
                step=self,
                action='step_completed',
                user=user,
                notes=f"Completed {self.get_step_type_display()} step with outcome: {outcome}",
                outcome=outcome,
                outcome_data=outcome_data or {}
            )
            
            # Update manuscript status
            self.manuscript.status = self.step_type
            self.manuscript.save()
    
    def skip_step(self, reason='', user=None):
        """Skip this step with a reason."""
        if self.status in ['pending', 'active']:
            self.status = 'skipped'
            self.completed_at = timezone.now()
            self.notes = f"Skipped: {reason}" if reason else "Step skipped"
            self.save()
            
            # Log the step skip
            WorkflowHistory.objects.create(
                manuscript=self.manuscript,
                step=self,
                action='step_skipped',
                user=user,
                notes=f"Skipped {self.get_step_type_display()} step: {reason}"
            )
    
    def is_overdue(self):
        """Check if this step is past its deadline."""
        if self.status in ['completed', 'skipped', 'cancelled']:
            return False
        return timezone.now() > self.deadline
    
    def days_until_deadline(self):
        """Calculate days until deadline."""
        if self.status in ['completed', 'skipped', 'cancelled']:
            return 0
        
        delta = self.deadline - timezone.now()
        return max(0, delta.days)
    
    def days_overdue(self):
        """Calculate days overdue (0 if not overdue)."""
        if not self.is_overdue():
            return 0
        
        delta = timezone.now() - self.deadline
        return delta.days
    
    def get_duration_days(self):
        """Get the duration of this step in days."""
        if self.actual_duration_days:
            return self.actual_duration_days
        
        if self.started_at:
            end_time = self.completed_at or timezone.now()
            duration = end_time - self.started_at
            return max(1, duration.days)
        
        return None
    
    def get_progress_percentage(self):
        """Calculate progress percentage for this step."""
        if self.status == 'completed':
            return 100
        elif self.status == 'skipped':
            return 100
        elif self.status in ['pending', 'cancelled']:
            return 0
        else:
            # For active steps, calculate based on time spent vs deadline
            if self.started_at:
                total_time = self.deadline - self.started_at
                elapsed_time = timezone.now() - self.started_at
                if total_time.total_seconds() > 0:
                    progress = (elapsed_time.total_seconds() / total_time.total_seconds()) * 100
                    return min(100, max(0, progress))
            return 10  # Minimal progress for active but not timed steps
    
    def can_be_completed_by(self, user):
        """Check if a user can complete this step."""
        if not user or not user.is_authenticated:
            return False
        
        # Step is assigned to this user
        if self.assigned_to == user:
            return True
        
        # User has admin privileges
        if user.is_admin():
            return True
        
        # Step-specific permissions
        if self.step_type == 'je_assessment' and user.role == 'journal_editor':
            return True
        elif self.step_type == 'se_evaluation' and user.role == 'section_editor':
            return True
        elif self.step_type == 'final_decision' and user.role in ['editor_in_chief', 'journal_editor']:
            return True
        
        return False
    
    def advance_workflow(self):
        """Advance the workflow to the next step."""
        # This will be implemented by WorkflowService
        from .services import WorkflowService
        return WorkflowService.advance_workflow(self.manuscript, self.outcome, self.assigned_to)


class WorkflowHistory(models.Model):
    """
    Audit trail of workflow changes and state transitions.
    
    This model provides a complete history of all workflow actions,
    decisions, and state changes for audit and analytics purposes.
    """
    
    ACTION_CHOICES = [
        ('workflow_initiated', 'Workflow Initiated'),
        ('step_created', 'Step Created'),
        ('step_started', 'Step Started'),
        ('step_completed', 'Step Completed'),
        ('step_skipped', 'Step Skipped'),
        ('step_cancelled', 'Step Cancelled'),
        ('assignment_changed', 'Assignment Changed'),
        ('deadline_extended', 'Deadline Extended'),
        ('priority_changed', 'Priority Changed'),
        ('status_updated', 'Status Updated'),
        ('workflow_reset', 'Workflow Reset'),
        ('decision_made', 'Editorial Decision Made'),
        ('revision_requested', 'Revision Requested'),
        ('manuscript_withdrawn', 'Manuscript Withdrawn'),
        ('workflow_completed', 'Workflow Completed'),
    ]
    
    # Reference information
    manuscript = models.ForeignKey(
        'manuscripts.Manuscript',
        on_delete=models.CASCADE,
        related_name='workflow_history',
        help_text="The manuscript this history entry relates to"
    )
    
    step = models.ForeignKey(
        WorkflowStep,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='history_entries',
        help_text="The specific workflow step (if applicable)"
    )
    
    # Action information
    action = models.CharField(
        max_length=50,
        choices=ACTION_CHOICES,
        help_text="Type of action that occurred"
    )
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='workflow_actions',
        help_text="User who performed the action"
    )
    
    # State information
    previous_status = models.CharField(
        max_length=50,
        blank=True,
        help_text="Previous status before this action"
    )
    
    new_status = models.CharField(
        max_length=50,
        blank=True,
        help_text="New status after this action"
    )
    
    # Decision and outcome information
    outcome = models.CharField(
        max_length=100,
        blank=True,
        help_text="Outcome or result of the action"
    )
    
    outcome_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Structured data about the outcome"
    )
    
    # Context and notes
    notes = models.TextField(
        blank=True,
        help_text="Description of the action or decision rationale"
    )
    
    public_notes = models.TextField(
        blank=True,
        help_text="Notes visible to authors and participants"
    )
    
    # Technical details
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the user performing the action"
    )
    
    user_agent = models.TextField(
        blank=True,
        help_text="Browser user agent string"
    )
    
    # Additional metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional metadata about the action"
    )
    
    # Timestamp
    timestamp = models.DateTimeField(
        auto_now_add=True,
        help_text="When this action occurred"
    )
    
    class Meta:
        db_table = 'pas_workflow_history'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['manuscript', 'timestamp']),
            models.Index(fields=['step', 'timestamp']),
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]
    
    def __str__(self):
        user_str = self.user.get_full_name() if self.user else "System"
        return f"{self.manuscript.tracking_id} - {self.get_action_display()} by {user_str}"
    
    @classmethod
    def create_history_entry(cls, manuscript, action, user=None, step=None, 
                           previous_status='', new_status='', outcome='', 
                           outcome_data=None, notes='', public_notes='', 
                           ip_address=None, user_agent='', metadata=None):
        """Create a workflow history entry."""
        return cls.objects.create(
            manuscript=manuscript,
            step=step,
            action=action,
            user=user,
            previous_status=previous_status,
            new_status=new_status,
            outcome=outcome,
            outcome_data=outcome_data or {},
            notes=notes,
            public_notes=public_notes,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata=metadata or {}
        )
    
    def get_action_summary(self):
        """Get a human-readable summary of this action."""
        summary = self.get_action_display()
        if self.outcome:
            summary += f" - {self.outcome}"
        if self.user:
            summary += f" by {self.user.get_full_name()}"
        return summary
    
    def is_decision_action(self):
        """Check if this is a decision-making action."""
        return self.action in [
            'step_completed', 'decision_made', 'revision_requested',
            'manuscript_withdrawn', 'workflow_completed'
        ]


class WorkflowPerformanceMetrics(models.Model):
    """
    Performance metrics and analytics for workflow tracking.
    
    This model stores aggregated metrics for performance analysis
    and system optimization.
    """
    
    METRIC_TYPE_CHOICES = [
        ('step_duration', 'Step Duration'),
        ('workflow_duration', 'Total Workflow Duration'),
        ('reviewer_response_time', 'Reviewer Response Time'),
        ('author_revision_time', 'Author Revision Time'),
        ('editor_decision_time', 'Editor Decision Time'),
        ('system_performance', 'System Performance'),
    ]
    
    # Basic information
    manuscript = models.ForeignKey(
        'manuscripts.Manuscript',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='performance_metrics',
        help_text="Associated manuscript (if applicable)"
    )
    
    step = models.ForeignKey(
        WorkflowStep,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='performance_metrics',
        help_text="Associated workflow step (if applicable)"
    )
    
    # Metric details
    metric_type = models.CharField(
        max_length=50,
        choices=METRIC_TYPE_CHOICES,
        help_text="Type of performance metric"
    )
    
    metric_name = models.CharField(
        max_length=100,
        help_text="Specific name of the metric"
    )
    
    # Values
    duration_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Duration in days"
    )
    
    duration_hours = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Duration in hours"
    )
    
    count_value = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Count-based metric value"
    )
    
    percentage_value = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Percentage-based metric value"
    )
    
    # Contextual data
    manuscript_type = models.CharField(
        max_length=30,
        blank=True,
        help_text="Type of manuscript for this metric"
    )
    
    user_role = models.CharField(
        max_length=20,
        blank=True,
        help_text="User role associated with this metric"
    )
    
    # Additional metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional metric metadata"
    )
    
    # Timing
    measurement_date = models.DateField(
        help_text="Date when this metric was measured"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'pas_workflow_performance_metrics'
        ordering = ['-measurement_date']
        indexes = [
            models.Index(fields=['metric_type', 'measurement_date']),
            models.Index(fields=['manuscript', 'metric_type']),
            models.Index(fields=['step', 'metric_type']),
            models.Index(fields=['manuscript_type', 'measurement_date']),
            models.Index(fields=['user_role', 'metric_type']),
        ]
    
    def __str__(self):
        return f"{self.metric_name} - {self.measurement_date}"
    
    @classmethod
    def record_step_duration(cls, step):
        """Record duration metrics for a completed workflow step."""
        if step.status == 'completed' and step.actual_duration_days:
            return cls.objects.create(
                manuscript=step.manuscript,
                step=step,
                metric_type='step_duration',
                metric_name=f"{step.get_step_type_display()} Duration",
                duration_days=step.actual_duration_days,
                manuscript_type=step.manuscript.manuscript_type,
                measurement_date=timezone.now().date()
            )
    
    @classmethod
    def record_workflow_completion(cls, manuscript):
        """Record metrics when a workflow is completed."""
        if manuscript.total_processing_days:
            return cls.objects.create(
                manuscript=manuscript,
                metric_type='workflow_duration',
                metric_name='Total Processing Time',
                duration_days=manuscript.total_processing_days,
                manuscript_type=manuscript.manuscript_type,
                measurement_date=timezone.now().date()
            )
    
    @classmethod
    def get_average_duration(cls, metric_type, days=30):
        """Get average duration for a metric type in the last N days."""
        from django.db.models import Avg
        from datetime import timedelta
        
        cutoff_date = timezone.now().date() - timedelta(days=days)
        
        avg_duration = cls.objects.filter(
            metric_type=metric_type,
            measurement_date__gte=cutoff_date,
            duration_days__isnull=False
        ).aggregate(
            avg_duration=Avg('duration_days')
        )['avg_duration']
        
        return avg_duration or 0