"""
Tests for workflow models and services.
"""

from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from datetime import timedelta
from unittest.mock import patch

from .models import (
    WorkflowTemplate, WorkflowStep, WorkflowHistory, 
    WorkflowPerformanceMetrics
)
from .services import WorkflowService, WorkflowTemplateService
from apps.manuscripts.models import Manuscript

User = get_user_model()


class WorkflowTemplateTestCase(TestCase):
    """Test cases for WorkflowTemplate model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            role='administrator'
        )
        
    def test_template_creation(self):
        """Test creating a workflow template."""
        template = WorkflowTemplate.objects.create(
            name="Test Template",
            template_type='standard',
            description="Test workflow template",
            created_by=self.user
        )
        
        self.assertEqual(template.name, "Test Template")
        self.assertEqual(template.template_type, 'standard')
        self.assertEqual(template.je_assessment_days, 4)  # default value
        self.assertTrue(template.is_active)
        
    def test_default_template_uniqueness(self):
        """Test that only one default template exists."""
        # Create first default template
        template1 = WorkflowTemplate.objects.create(
            name="Default 1",
            template_type='standard',
            is_default=True,
            created_by=self.user
        )
        self.assertTrue(template1.is_default)
        
        # Create second default template
        template2 = WorkflowTemplate.objects.create(
            name="Default 2",
            template_type='standard',
            is_default=True,
            created_by=self.user
        )
        
        # First template should no longer be default
        template1.refresh_from_db()
        self.assertFalse(template1.is_default)
        self.assertTrue(template2.is_default)
        
    def test_get_default_template(self):
        """Test getting the default template."""
        # Should create a default template if none exists
        template = WorkflowTemplate.get_default_template()
        self.assertIsNotNone(template)
        self.assertTrue(template.is_default)
        self.assertTrue(template.is_active)
        
    def test_total_estimated_days(self):
        """Test calculating total estimated processing time."""
        template = WorkflowTemplate.objects.create(
            name="Test Template",
            template_type='standard',
            je_assessment_days=5,
            se_evaluation_days=10,
            reviewer_assignment_days=3,
            external_review_days=20,
            final_decision_days=7,
            created_by=self.user
        )
        
        expected_total = 5 + 10 + 3 + 20 + 7  # 45 days
        self.assertEqual(template.get_total_estimated_days(), expected_total)


class WorkflowStepTestCase(TestCase):
    """Test cases for WorkflowStep model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='author',
            email='author@test.com',
            role='author'
        )
        
        self.editor = User.objects.create_user(
            username='editor',
            email='editor@test.com',
            role='journal_editor'
        )
        
        self.manuscript = Manuscript.objects.create(
            tracking_id='PAS202400001',
            title='Test Manuscript',
            abstract='Test abstract for manuscript',
            manuscript_type='research_article',
            research_area='Plant Breeding',
            primary_contact=self.user
        )
        
        self.template = WorkflowTemplate.objects.create(
            name="Standard Template",
            template_type='standard',
            created_by=self.editor
        )
        
    def test_step_creation(self):
        """Test creating a workflow step."""
        deadline = timezone.now() + timedelta(days=4)
        
        step = WorkflowStep.objects.create(
            manuscript=self.manuscript,
            workflow_template=self.template,
            step_type='je_assessment',
            step_order=1,
            deadline=deadline,
            created_by=self.editor
        )
        
        self.assertEqual(step.manuscript, self.manuscript)
        self.assertEqual(step.step_type, 'je_assessment')
        self.assertEqual(step.step_order, 1)
        self.assertEqual(step.status, 'pending')
        
    def test_step_start(self):
        """Test starting a workflow step."""
        step = WorkflowStep.objects.create(
            manuscript=self.manuscript,
            workflow_template=self.template,
            step_type='je_assessment',
            step_order=1,
            deadline=timezone.now() + timedelta(days=4),
            created_by=self.editor
        )
        
        step.start_step(self.editor)
        
        self.assertEqual(step.status, 'active')
        self.assertIsNotNone(step.started_at)
        self.assertEqual(step.assigned_to, self.editor)
        
    def test_step_completion(self):
        """Test completing a workflow step."""
        step = WorkflowStep.objects.create(
            manuscript=self.manuscript,
            workflow_template=self.template,
            step_type='je_assessment',
            step_order=1,
            status='active',
            deadline=timezone.now() + timedelta(days=4),
            started_at=timezone.now() - timedelta(days=1),
            created_by=self.editor
        )
        
        step.complete_step('accept', {'decision': 'proceed'}, self.editor, 'Ready for next step')
        
        self.assertEqual(step.status, 'completed')
        self.assertIsNotNone(step.completed_at)
        self.assertEqual(step.outcome, 'accept')
        self.assertEqual(step.outcome_data['decision'], 'proceed')
        
    def test_overdue_detection(self):
        """Test detecting overdue steps."""
        # Create a step with deadline in the past
        past_deadline = timezone.now() - timedelta(days=2)
        
        step = WorkflowStep.objects.create(
            manuscript=self.manuscript,
            workflow_template=self.template,
            step_type='je_assessment',
            step_order=1,
            status='active',
            deadline=past_deadline,
            created_by=self.editor
        )
        
        self.assertTrue(step.is_overdue())
        self.assertEqual(step.days_overdue(), 2)
        
    def test_progress_calculation(self):
        """Test progress percentage calculation."""
        # Create an active step
        start_time = timezone.now() - timedelta(hours=12)
        deadline = timezone.now() + timedelta(hours=12)
        
        step = WorkflowStep.objects.create(
            manuscript=self.manuscript,
            workflow_template=self.template,
            step_type='je_assessment',
            step_order=1,
            status='active',
            deadline=deadline,
            started_at=start_time,
            created_by=self.editor
        )
        
        # Should be approximately 50% complete
        progress = step.get_progress_percentage()
        self.assertGreater(progress, 40)
        self.assertLess(progress, 60)
        
    def test_permissions(self):
        """Test step completion permissions."""
        step = WorkflowStep.objects.create(
            manuscript=self.manuscript,
            workflow_template=self.template,
            step_type='je_assessment',
            step_order=1,
            deadline=timezone.now() + timedelta(days=4),
            assigned_to=self.editor,
            created_by=self.editor
        )
        
        # Assigned user should be able to complete
        self.assertTrue(step.can_be_completed_by(self.editor))
        
        # Unassigned user should not be able to complete
        self.assertFalse(step.can_be_completed_by(self.user))


class WorkflowServiceTestCase(TestCase):
    """Test cases for WorkflowService."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='author',
            email='author@test.com',
            role='author'
        )
        
        self.editor = User.objects.create_user(
            username='editor',
            email='editor@test.com',
            role='journal_editor'
        )
        
        self.manuscript = Manuscript.objects.create(
            tracking_id='PAS202400001',
            title='Test Manuscript',
            abstract='Test abstract for manuscript',
            manuscript_type='research_article',
            research_area='Plant Breeding',
            primary_contact=self.user
        )
        
    def test_workflow_initiation(self):
        """Test initiating a workflow for a manuscript."""
        steps = WorkflowService.initiate_workflow(self.manuscript, user=self.editor)
        
        self.assertGreater(len(steps), 0)
        
        # First step should be active
        first_step = steps[0]
        self.assertEqual(first_step.status, 'active')
        self.assertEqual(first_step.step_order, 1)
        self.assertIsNotNone(first_step.started_at)
        
        # Manuscript status should be updated
        self.manuscript.refresh_from_db()
        self.assertEqual(self.manuscript.status, first_step.step_type)
        
        # History entry should be created
        history_count = WorkflowHistory.objects.filter(
            manuscript=self.manuscript,
            action='workflow_initiated'
        ).count()
        self.assertEqual(history_count, 1)
        
    def test_workflow_advancement(self):
        """Test advancing workflow to next step."""
        # Initialize workflow
        steps = WorkflowService.initiate_workflow(self.manuscript, user=self.editor)
        first_step = steps[0]
        
        # Complete first step
        first_step.complete_step('accept', user=self.editor)
        
        # Advance workflow
        next_step = WorkflowService.advance_workflow(self.manuscript, 'accept', self.editor)
        
        self.assertIsNotNone(next_step)
        self.assertEqual(next_step.status, 'active')
        self.assertGreater(next_step.step_order, first_step.step_order)
        
        # Manuscript status should be updated
        self.manuscript.refresh_from_db()
        self.assertEqual(self.manuscript.status, next_step.step_type)
        
    def test_get_overdue_steps(self):
        """Test getting overdue workflow steps."""
        # Create an overdue step
        past_deadline = timezone.now() - timedelta(days=2)
        
        WorkflowStep.objects.create(
            manuscript=self.manuscript,
            step_type='je_assessment',
            step_order=1,
            status='active',
            deadline=past_deadline,
            created_by=self.editor
        )
        
        overdue_steps = WorkflowService.get_overdue_steps()
        self.assertEqual(len(overdue_steps), 1)
        
    def test_user_workflow_queue(self):
        """Test getting user's workflow queue."""
        # Create steps assigned to editor
        step1 = WorkflowStep.objects.create(
            manuscript=self.manuscript,
            step_type='je_assessment',
            step_order=1,
            status='active',
            deadline=timezone.now() + timedelta(days=4),
            assigned_to=self.editor,
            created_by=self.editor
        )
        
        queue = WorkflowService.get_user_workflow_queue(self.editor)
        self.assertEqual(len(queue), 1)
        self.assertEqual(queue[0], step1)


class WorkflowHistoryTestCase(TestCase):
    """Test cases for WorkflowHistory model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='editor',
            email='editor@test.com',
            role='journal_editor'
        )
        
        self.manuscript = Manuscript.objects.create(
            tracking_id='PAS202400001',
            title='Test Manuscript',
            abstract='Test abstract for manuscript',
            manuscript_type='research_article',
            research_area='Plant Breeding',
            primary_contact=self.user
        )
        
    def test_history_creation(self):
        """Test creating workflow history entries."""
        history = WorkflowHistory.create_history_entry(
            manuscript=self.manuscript,
            action='workflow_initiated',
            user=self.user,
            notes='Workflow started for new manuscript'
        )
        
        self.assertEqual(history.manuscript, self.manuscript)
        self.assertEqual(history.action, 'workflow_initiated')
        self.assertEqual(history.user, self.user)
        self.assertIsNotNone(history.timestamp)
        
    def test_decision_action_detection(self):
        """Test detecting decision-making actions."""
        decision_history = WorkflowHistory.create_history_entry(
            manuscript=self.manuscript,
            action='decision_made',
            user=self.user,
            outcome='accept'
        )
        
        non_decision_history = WorkflowHistory.create_history_entry(
            manuscript=self.manuscript,
            action='step_created',
            user=self.user
        )
        
        self.assertTrue(decision_history.is_decision_action())
        self.assertFalse(non_decision_history.is_decision_action())


class WorkflowPerformanceMetricsTestCase(TestCase):
    """Test cases for WorkflowPerformanceMetrics model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='author',
            email='author@test.com',
            role='author'
        )
        
        self.manuscript = Manuscript.objects.create(
            tracking_id='PAS202400001',
            title='Test Manuscript',
            abstract='Test abstract for manuscript',
            manuscript_type='research_article',
            research_area='Plant Breeding',
            primary_contact=self.user
        )
        
        self.step = WorkflowStep.objects.create(
            manuscript=self.manuscript,
            step_type='je_assessment',
            step_order=1,
            status='completed',
            deadline=timezone.now() + timedelta(days=4),
            actual_duration_days=3,
            created_by=self.user
        )
        
    def test_record_step_duration(self):
        """Test recording step duration metrics."""
        metric = WorkflowPerformanceMetrics.record_step_duration(self.step)
        
        self.assertIsNotNone(metric)
        self.assertEqual(metric.manuscript, self.manuscript)
        self.assertEqual(metric.step, self.step)
        self.assertEqual(metric.metric_type, 'step_duration')
        self.assertEqual(metric.duration_days, 3)
        
    def test_record_workflow_completion(self):
        """Test recording workflow completion metrics."""
        # Set manuscript processing time
        self.manuscript.total_processing_days = 45
        self.manuscript.save()
        
        metric = WorkflowPerformanceMetrics.record_workflow_completion(self.manuscript)
        
        self.assertIsNotNone(metric)
        self.assertEqual(metric.manuscript, self.manuscript)
        self.assertEqual(metric.metric_type, 'workflow_duration')
        self.assertEqual(metric.duration_days, 45)
        
    def test_average_duration_calculation(self):
        """Test calculating average duration for metrics."""
        # Create multiple metrics
        for i in range(3):
            WorkflowPerformanceMetrics.objects.create(
                metric_type='step_duration',
                metric_name='Test Duration',
                duration_days=i + 1,  # 1, 2, 3 days
                measurement_date=timezone.now().date()
            )
        
        avg_duration = WorkflowPerformanceMetrics.get_average_duration('step_duration')
        self.assertEqual(avg_duration, 2.0)  # (1 + 2 + 3) / 3 = 2.0
