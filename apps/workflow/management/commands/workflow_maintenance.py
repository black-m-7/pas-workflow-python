"""
Django management command for workflow maintenance tasks.
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db import transaction
from datetime import timedelta

from apps.workflow.models import WorkflowStep, WorkflowTemplate, WorkflowPerformanceMetrics
from apps.workflow.services import WorkflowService
from apps.manuscripts.models import Manuscript


class Command(BaseCommand):
    help = 'Perform workflow maintenance tasks'

    def add_arguments(self, parser):
        parser.add_argument(
            '--update-overdue',
            action='store_true',
            help='Update overdue workflow steps',
        )
        
        parser.add_argument(
            '--create-default-template',
            action='store_true',
            help='Create default workflow template if none exists',
        )
        
        parser.add_argument(
            '--generate-metrics',
            action='store_true',
            help='Generate performance metrics for completed workflows',
        )
        
        parser.add_argument(
            '--cleanup-history',
            type=int,
            metavar='DAYS',
            help='Clean up workflow history older than specified days',
        )
        
        parser.add_argument(
            '--report-overdue',
            action='store_true',
            help='Report overdue workflow steps',
        )

    def handle(self, *args, **options):
        if options['update_overdue']:
            self.update_overdue_steps()
        
        if options['create_default_template']:
            self.create_default_template()
        
        if options['generate_metrics']:
            self.generate_metrics()
        
        if options['cleanup_history']:
            self.cleanup_history(options['cleanup_history'])
        
        if options['report_overdue']:
            self.report_overdue()

    def update_overdue_steps(self):
        """Update workflow steps that are past their deadline."""
        self.stdout.write('Updating overdue workflow steps...')
        
        overdue_steps = WorkflowStep.objects.filter(
            status='active',
            deadline__lt=timezone.now()
        )
        
        updated_count = overdue_steps.update(status='overdue')
        
        self.stdout.write(
            self.style.SUCCESS(f'Updated {updated_count} overdue steps')
        )

    def create_default_template(self):
        """Create a default workflow template if none exists."""
        self.stdout.write('Checking for default workflow template...')
        
        try:
            template = WorkflowTemplate.get_default_template()
            if template:
                self.stdout.write(
                    self.style.SUCCESS(f'Default template exists: {template.name}')
                )
            else:
                self.stdout.write(
                    self.style.ERROR('Failed to get or create default template')
                )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error creating default template: {str(e)}')
            )

    def generate_metrics(self):
        """Generate performance metrics for completed workflows."""
        self.stdout.write('Generating performance metrics...')
        
        try:
            # Generate metrics for completed steps from last 30 days
            cutoff_date = timezone.now() - timedelta(days=30)
            
            completed_steps = WorkflowStep.objects.filter(
                status='completed',
                completed_at__gte=cutoff_date,
                actual_duration_days__isnull=False
            )
            
            metrics_created = 0
            for step in completed_steps:
                # Check if metric already exists
                existing_metric = WorkflowPerformanceMetrics.objects.filter(
                    step=step,
                    metric_type='step_duration'
                ).first()
                
                if not existing_metric:
                    WorkflowPerformanceMetrics.record_step_duration(step)
                    metrics_created += 1
            
            # Generate metrics for completed manuscripts
            completed_manuscripts = Manuscript.objects.filter(
                status__in=['published', 'rejected'],
                decision_date__gte=cutoff_date,
                total_processing_days__isnull=False
            )
            
            for manuscript in completed_manuscripts:
                existing_metric = WorkflowPerformanceMetrics.objects.filter(
                    manuscript=manuscript,
                    metric_type='workflow_duration'
                ).first()
                
                if not existing_metric:
                    WorkflowPerformanceMetrics.record_workflow_completion(manuscript)
                    metrics_created += 1
            
            self.stdout.write(
                self.style.SUCCESS(f'Generated {metrics_created} new performance metrics')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error generating metrics: {str(e)}')
            )

    def cleanup_history(self, days):
        """Clean up old workflow history entries."""
        self.stdout.write(f'Cleaning up workflow history older than {days} days...')
        
        try:
            cutoff_date = timezone.now() - timedelta(days=days)
            
            from apps.workflow.models import WorkflowHistory
            
            old_history = WorkflowHistory.objects.filter(
                timestamp__lt=cutoff_date
            )
            
            count = old_history.count()
            old_history.delete()
            
            self.stdout.write(
                self.style.SUCCESS(f'Deleted {count} old history entries')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error cleaning up history: {str(e)}')
            )

    def report_overdue(self):
        """Report overdue workflow steps."""
        self.stdout.write('Reporting overdue workflow steps...')
        
        try:
            overdue_steps = WorkflowService.get_overdue_steps()
            
            if not overdue_steps:
                self.stdout.write(
                    self.style.SUCCESS('No overdue steps found')
                )
                return
            
            self.stdout.write(f'\nFound {len(overdue_steps)} overdue steps:\n')
            
            for step in overdue_steps:
                days_overdue = step.days_overdue()
                assigned_to = step.assigned_to.get_full_name() if step.assigned_to else 'Unassigned'
                
                self.stdout.write(
                    f'  • {step.manuscript.tracking_id} - {step.get_step_type_display()}'
                )
                self.stdout.write(
                    f'    Assigned to: {assigned_to}'
                )
                self.stdout.write(
                    f'    Overdue by: {days_overdue} days'
                )
                self.stdout.write(
                    f'    Deadline: {step.deadline.strftime("%Y-%m-%d %H:%M")}\n'
                )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error reporting overdue steps: {str(e)}')
            )