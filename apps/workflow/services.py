"""
Workflow services for PAS Publication Workflow System.

This module contains business logic for workflow management, state transitions,
and manuscript processing through the publication pipeline.
"""

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.conf import settings
from datetime import timedelta
from typing import Dict, List, Optional, Tuple
import logging

from .models import (
    WorkflowTemplate, WorkflowStep, WorkflowHistory, 
    WorkflowPerformanceMetrics
)
from apps.manuscripts.models import Manuscript

logger = logging.getLogger('pas')


class WorkflowService:
    """
    Business logic for manuscript workflow operations.
    
    This service manages the complete workflow lifecycle including initiation,
    state transitions, deadline management, and performance tracking.
    """
    
    # Default workflow step sequences
    STANDARD_WORKFLOW_STEPS = [
        ('submitted', 'Initial Submission'),
        ('je_assessment', 'Journal Editor Assessment'),
        ('se_evaluation', 'Section Editor Evaluation'),
        ('reviewer_assignment', 'Reviewer Assignment'),
        ('external_review', 'External Review'),
        ('final_decision', 'Final Decision'),
    ]
    
    FAST_TRACK_WORKFLOW_STEPS = [
        ('submitted', 'Initial Submission'),
        ('je_assessment', 'Journal Editor Assessment'),
        ('external_review', 'External Review'),
        ('final_decision', 'Final Decision'),
    ]
    
    # Step deadline mappings (in days)
    STEP_DEADLINES = {
        'je_assessment': 4,      # 4 days
        'se_evaluation': 14,     # 2 weeks  
        'reviewer_assignment': 7, # 1 week
        'external_review': 21,   # 3 weeks
        'author_revision': 30,   # 30 days
        'final_decision': 5,     # 5 days
        'statistical_review': 14, # 2 weeks
        'ethics_review': 14,     # 2 weeks
        'copyediting': 10,       # 10 days
        'proofreading': 5,       # 5 days
    }
    
    @classmethod
    @transaction.atomic
    def initiate_workflow(cls, manuscript: Manuscript, template: Optional[WorkflowTemplate] = None, 
                         user=None) -> List[WorkflowStep]:
        """
        Initialize the workflow for a manuscript.
        
        Args:
            manuscript: The manuscript to initialize workflow for
            template: Optional workflow template to use
            user: User initiating the workflow
            
        Returns:
            List of created workflow steps
        """
        try:
            # Get workflow template
            if not template:
                template = WorkflowTemplate.get_default_template()
            
            # Determine workflow steps based on template
            steps = cls._get_workflow_steps_for_template(template, manuscript)
            
            # Create workflow steps
            workflow_steps = []
            for order, (step_type, step_name) in enumerate(steps, 1):
                deadline_days = template.get_step_deadline_days(step_type)
                deadline = timezone.now() + timedelta(days=deadline_days)
                
                # Determine initial status (first step is active)
                status = 'active' if order == 1 else 'pending'
                
                step = WorkflowStep.objects.create(
                    manuscript=manuscript,
                    workflow_template=template,
                    step_type=step_type,
                    step_order=order,
                    status=status,
                    deadline=deadline,
                    estimated_duration_days=deadline_days,
                    created_by=user
                )
                
                # If this is the first step, mark as started
                if order == 1:
                    step.started_at = timezone.now()
                    step.save()
                
                workflow_steps.append(step)
            
            # Create workflow history entry
            WorkflowHistory.create_history_entry(
                manuscript=manuscript,
                action='workflow_initiated',
                user=user,
                notes=f"Workflow initiated using {template.name} template",
                metadata={'template_id': template.pk, 'total_steps': len(steps)}
            )
            
            # Update manuscript status to match first step
            manuscript.status = steps[0][0]
            manuscript.deadline = workflow_steps[0].deadline
            manuscript.save()
            
            logger.info(f"Workflow initiated for manuscript {manuscript.tracking_id} "
                       f"with {len(steps)} steps using template '{template.name}'")
            
            return workflow_steps
            
        except Exception as e:
            logger.error(f"Failed to initiate workflow for manuscript {manuscript.tracking_id}: {str(e)}")
            raise ValidationError(f"Failed to initiate workflow: {str(e)}")
    
    @classmethod
    @transaction.atomic
    def advance_workflow(cls, manuscript: Manuscript, outcome: str, user=None) -> Optional[WorkflowStep]:
        """
        Advance manuscript workflow to the next step.
        
        Args:
            manuscript: The manuscript to advance
            outcome: Outcome of the current step
            user: User performing the advancement
            
        Returns:
            Next workflow step, or None if workflow is complete
        """
        try:
            # Get current step (either active or recently completed)
            current_step = manuscript.workflow_steps.filter(
                status__in=['active', 'overdue', 'completed']
            ).order_by('-step_order').first()
            
            if not current_step:
                logger.warning(f"No current step found for manuscript {manuscript.tracking_id}")
                return None
            
            # If step is not completed, we can't advance
            if current_step.status not in ['completed', 'skipped']:
                logger.warning(f"Current step {current_step.step_type} is not completed for manuscript {manuscript.tracking_id}")
                return None
            
            # Determine next step based on outcome
            next_step_type = cls._determine_next_step(current_step.step_type, outcome, manuscript)
            
            if not next_step_type:
                # Workflow is complete
                cls._complete_workflow(manuscript, outcome, user)
                return None
            
            # Get or create next step
            next_step = cls._get_or_create_next_step(manuscript, next_step_type, current_step, user)
            
            # Activate next step
            next_step.status = 'active'
            next_step.started_at = timezone.now()
            next_step.save()
            
            # Update manuscript status and deadline
            manuscript.status = next_step.step_type
            manuscript.deadline = next_step.deadline
            manuscript.save()
            
            # Log the advancement
            WorkflowHistory.create_history_entry(
                manuscript=manuscript,
                action='status_updated',
                step=next_step,
                user=user,
                previous_status=current_step.step_type,
                new_status=next_step.step_type,
                outcome=outcome,
                notes=f"Workflow advanced from {current_step.get_step_type_display()} "
                      f"to {next_step.get_step_type_display()}"
            )
            
            logger.info(f"Workflow advanced for manuscript {manuscript.tracking_id} "
                       f"from {current_step.step_type} to {next_step.step_type}")
            
            return next_step
            
        except Exception as e:
            logger.error(f"Failed to advance workflow for manuscript {manuscript.tracking_id}: {str(e)}")
            raise ValidationError(f"Failed to advance workflow: {str(e)}")
    
    @classmethod
    def _get_workflow_steps_for_template(cls, template: WorkflowTemplate, 
                                       manuscript: Manuscript) -> List[Tuple[str, str]]:
        """Get workflow steps based on template and manuscript type."""
        if template.template_type == 'fast_track':
            return cls.FAST_TRACK_WORKFLOW_STEPS
        elif template.template_type == 'editorial_only':
            return [
                ('submitted', 'Initial Submission'),
                ('je_assessment', 'Journal Editor Assessment'),
                ('final_decision', 'Final Decision'),
            ]
        else:
            # Standard workflow with conditional steps
            steps = cls.STANDARD_WORKFLOW_STEPS.copy()
            
            # Add special reviews if required
            if template.require_statistical_review:
                steps.insert(-1, ('statistical_review', 'Statistical Review'))
            
            if template.require_ethics_review:
                steps.insert(-1, ('ethics_review', 'Ethics Review'))
            
            return steps
    
    @classmethod
    def _determine_next_step(cls, current_step_type: str, outcome: str, 
                           manuscript: Manuscript) -> Optional[str]:
        """Determine the next workflow step based on current step and outcome."""
        
        # Define step progression logic
        step_transitions = {
            'submitted': 'je_assessment',
            'je_assessment': {
                'accept': 'se_evaluation',
                'reject': 'rejected',
                'desk_reject': 'rejected',
                'fast_track': 'external_review',
            },
            'se_evaluation': {
                'accept': 'reviewer_assignment',
                'reject': 'rejected',
                'revision_required': 'author_revision',
            },
            'reviewer_assignment': 'external_review',
            'external_review': {
                'accept': 'final_decision',
                'reject': 'rejected',
                'major_revision': 'author_revision',
                'minor_revision': 'author_revision',
            },
            'author_revision': 'resubmission_review',
            'resubmission_review': {
                'accept': 'final_decision',
                'reject': 'rejected',
                'further_revision': 'author_revision',
            },
            'statistical_review': 'final_decision',
            'ethics_review': 'final_decision',
            'final_decision': {
                'accept': 'published',
                'reject': 'rejected',
                'copyedit': 'copyediting',
            },
            'copyediting': 'proofreading',
            'proofreading': 'published',
        }
        
        next_step = step_transitions.get(current_step_type)
        
        if isinstance(next_step, dict):
            # Outcome-based transition
            next_step = next_step.get(outcome.lower())
        
        # Handle terminal states
        if next_step in ['published', 'rejected', 'withdrawn']:
            return None
        
        return next_step
    
    @classmethod
    def _get_or_create_next_step(cls, manuscript: Manuscript, step_type: str, 
                               current_step: WorkflowStep, user=None) -> WorkflowStep:
        """Get existing or create new workflow step."""
        
        # Try to find existing step
        next_step = manuscript.workflow_steps.filter(step_type=step_type).first()
        
        if next_step:
            return next_step
        
        # Create new step
        deadline_days = cls.STEP_DEADLINES.get(step_type, 7)
        deadline = timezone.now() + timedelta(days=deadline_days)
        next_order = current_step.step_order + 1
        
        next_step = WorkflowStep.objects.create(
            manuscript=manuscript,
            workflow_template=current_step.workflow_template,
            step_type=step_type,
            step_order=next_order,
            status='pending',
            deadline=deadline,
            estimated_duration_days=deadline_days,
            created_by=user
        )
        
        return next_step
    
    @classmethod
    def _complete_workflow(cls, manuscript: Manuscript, final_outcome: str, user=None):
        """Complete the workflow and update final manuscript status."""
        
        # Update manuscript final status
        if final_outcome.lower() in ['accept', 'accepted', 'publish']:
            manuscript.status = 'published'
            manuscript.published_date = timezone.now()
        elif final_outcome.lower() in ['reject', 'rejected']:
            manuscript.status = 'rejected'
        else:
            manuscript.status = 'withdrawn'
        
        manuscript.decision_date = timezone.now()
        
        # Calculate total processing time
        if manuscript.submitted_at:
            delta = timezone.now() - manuscript.submitted_at
            manuscript.total_processing_days = delta.days
        
        manuscript.save()
        
        # Log workflow completion
        WorkflowHistory.create_history_entry(
            manuscript=manuscript,
            action='workflow_completed',
            user=user,
            outcome=final_outcome,
            notes=f"Workflow completed with final outcome: {final_outcome}"
        )
        
        # Record performance metrics
        WorkflowPerformanceMetrics.record_workflow_completion(manuscript)
        
        logger.info(f"Workflow completed for manuscript {manuscript.tracking_id} "
                   f"with outcome: {final_outcome}")
    
    @classmethod
    def get_overdue_steps(cls, days_overdue: int = 0) -> List[WorkflowStep]:
        """Get workflow steps that are overdue."""
        cutoff_date = timezone.now() - timedelta(days=days_overdue)
        
        return WorkflowStep.objects.filter(
            status__in=['active', 'overdue'],
            deadline__lt=cutoff_date
        ).select_related('manuscript', 'assigned_to')
    
    @classmethod
    def get_user_workflow_queue(cls, user, status_filter: Optional[str] = None) -> List[WorkflowStep]:
        """Get workflow steps assigned to a user."""
        queryset = WorkflowStep.objects.filter(
            assigned_to=user
        ).select_related('manuscript', 'workflow_template')
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        else:
            queryset = queryset.filter(status__in=['active', 'pending', 'overdue'])
        
        return queryset.order_by('deadline', 'priority')
    
    @classmethod
    def extend_deadline(cls, step: WorkflowStep, new_deadline, reason: str, user=None):
        """Extend the deadline for a workflow step."""
        old_deadline = step.deadline
        step.deadline = new_deadline
        step.save()
        
        # Update manuscript deadline if this is the current step
        if step.manuscript.workflow_steps.filter(status='active').first() == step:
            step.manuscript.deadline = new_deadline
            step.manuscript.save()
        
        # Log the deadline extension
        WorkflowHistory.create_history_entry(
            manuscript=step.manuscript,
            step=step,
            action='deadline_extended',
            user=user,
            notes=f"Deadline extended from {old_deadline} to {new_deadline}. Reason: {reason}",
            metadata={
                'old_deadline': old_deadline.isoformat(),
                'new_deadline': new_deadline.isoformat(),
                'reason': reason
            }
        )
    
    @classmethod
    def reassign_step(cls, step: WorkflowStep, new_assignee, user=None):
        """Reassign a workflow step to a different user."""
        old_assignee = step.assigned_to
        step.assigned_to = new_assignee
        step.save()
        
        # Log the reassignment
        old_assignee_name = old_assignee.get_full_name() if old_assignee else "Unassigned"
        new_assignee_name = new_assignee.get_full_name() if new_assignee else "Unassigned"
        
        WorkflowHistory.create_history_entry(
            manuscript=step.manuscript,
            step=step,
            action='assignment_changed',
            user=user,
            notes=f"Step reassigned from {old_assignee_name} to {new_assignee_name}",
            metadata={
                'old_assignee_id': old_assignee.pk if old_assignee else None,
                'new_assignee_id': new_assignee.pk if new_assignee else None
            }
        )
    
    @classmethod
    def get_workflow_analytics(cls, days: int = 30) -> Dict:
        """Get workflow performance analytics."""
        from django.db.models import Avg, Count, Q
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # Get completed steps in the period
        completed_steps = WorkflowStep.objects.filter(
            status='completed',
            completed_at__gte=cutoff_date
        )
        
        # Calculate averages by step type
        step_averages = completed_steps.values('step_type').annotate(
            avg_duration=Avg('actual_duration_days'),
            count=Count('id')
        ).order_by('step_type')
        
        # Get overdue steps
        overdue_count = WorkflowStep.objects.filter(
            status__in=['active', 'overdue'],
            deadline__lt=timezone.now()
        ).count()
        
        # Get active workflows
        active_count = Manuscript.objects.filter(
            status__in=['submitted', 'je_assessment', 'se_evaluation', 
                       'reviewer_assignment', 'external_review', 'author_revision']
        ).count()
        
        return {
            'period_days': days,
            'completed_steps': completed_steps.count(),
            'step_averages': list(step_averages),
            'overdue_steps': overdue_count,
            'active_workflows': active_count,
            'analysis_date': timezone.now().isoformat()
        }


class WorkflowNotificationService:
    """
    Service for workflow-related notifications.
    """
    
    @classmethod
    def notify_step_assignment(cls, step: WorkflowStep):
        """Send notification when a step is assigned to a user."""
        if not step.assigned_to or not step.assigned_to.email_notifications:
            return
        
        # This will be implemented when notification system is ready
        logger.info(f"Notification: Step {step.step_type} assigned to {step.assigned_to.email}")
    
    @classmethod
    def notify_deadline_approaching(cls, step: WorkflowStep, days_until_deadline: int):
        """Send notification when deadline is approaching."""
        if not step.assigned_to or not step.assigned_to.email_notifications:
            return
        
        logger.info(f"Notification: Deadline in {days_until_deadline} days for step {step.step_type}")
    
    @classmethod
    def notify_step_overdue(cls, step: WorkflowStep):
        """Send notification when step becomes overdue."""
        if not step.assigned_to or not step.assigned_to.email_notifications:
            return
        
        logger.info(f"Notification: Step {step.step_type} is overdue")


class WorkflowTemplateService:
    """
    Service for managing workflow templates.
    """
    
    @classmethod
    def create_template(cls, name: str, template_type: str, config: Dict, user=None) -> WorkflowTemplate:
        """Create a new workflow template."""
        template = WorkflowTemplate.objects.create(
            name=name,
            template_type=template_type,
            description=config.get('description', ''),
            je_assessment_days=config.get('je_assessment_days', 4),
            se_evaluation_days=config.get('se_evaluation_days', 14),
            external_review_days=config.get('external_review_days', 21),
            final_decision_days=config.get('final_decision_days', 5),
            min_reviewers_required=config.get('min_reviewers_required', 2),
            created_by=user
        )
        
        logger.info(f"Workflow template '{name}' created by {user.username if user else 'system'}")
        return template
    
    @classmethod
    def get_templates_for_manuscript(cls, manuscript: Manuscript) -> List[WorkflowTemplate]:
        """Get applicable workflow templates for a manuscript."""
        return WorkflowTemplate.objects.filter(
            is_active=True,
            applicable_manuscript_types__contains=[manuscript.manuscript_type]
        ).order_by('name')