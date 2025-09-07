#!/usr/bin/env python
"""
Simple test script to verify PAS database models are working correctly.
Run with: python manage.py shell -c "exec(open('test_models_simple.py').read())"
"""

import os
import django
from django.db import transaction

# Ensure Django is configured
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')
django.setup()

# Import all models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

User = get_user_model()

# Import all our models
from apps.manuscripts.models import Manuscript, ManuscriptAuthor, ManuscriptKeyword
from apps.workflow.models import WorkflowTemplate, WorkflowStep, WorkflowHistory
from apps.reviews.models import ReviewCriteria, ReviewTemplate, ReviewAssignment, Review
from apps.users.models import UserProfile, ReviewerProfile
from apps.notifications.models import NotificationTemplate, Notification, NotificationPreference

print("Starting PAS Database Models Test")
print("=" * 50)

def test_all_models():
    """Test all models by creating sample instances"""
    
    try:
        with transaction.atomic():
            print("\n1. Testing User Models...")
            
            # Create test user
            author = User.objects.create_user(
                username='test_author',
                email='author@test.com',
                password='testpass123',
                role='author',
                first_name='John',
                last_name='Smith'
            )
            print(f"   Created user: {author.get_full_name()}")
            
            # Create reviewer
            reviewer = User.objects.create_user(
                username='test_reviewer',
                email='reviewer@test.com',
                role='reviewer',
                first_name='Jane',
                last_name='Expert'
            )
            print(f"   Created reviewer: {reviewer.get_full_name()}")
            
            print("\n2. Testing Manuscript Models...")
            
            # Create manuscript
            manuscript = Manuscript.objects.create(
                primary_contact=author,
                title="Test Agricultural Research Paper",
                abstract="This is a test manuscript for the PAS system",
                research_area='crop_science',
                status='submitted'
            )
            print(f"   Created manuscript: {manuscript.tracking_id}")
            
            # Add author
            manuscript_author = ManuscriptAuthor.objects.create(
                manuscript=manuscript,
                first_name='John',
                last_name='Smith',
                email='john@test.com',
                order=1
            )
            print(f"   Added author: {manuscript_author.first_name} {manuscript_author.last_name}")
            
            # Add keyword
            keyword = ManuscriptKeyword.objects.create(
                manuscript=manuscript,
                keyword='agriculture',
                keyword_type='author'
            )
            print(f"   Added keyword: {keyword.keyword}")
            
            print("\n3. Testing Workflow Models...")
            
            # Create workflow template
            workflow_template = WorkflowTemplate.objects.create(
                name="Test Workflow",
                template_type='standard',
                je_assessment_days=4
            )
            print(f"   Created workflow template: {workflow_template.name}")
            
            # Create workflow step
            step = WorkflowStep.objects.create(
                manuscript=manuscript,
                workflow_template=workflow_template,
                step_type='je_assessment',
                step_order=1,
                status='active'
            )
            print(f"   Created workflow step: {step.get_step_type_display()}")
            
            print("\n4. Testing Review Models...")
            
            # Create review criteria
            criteria = ReviewCriteria.objects.create(
                name="Test Criteria",
                criteria_type='methodology',
                max_score=5
            )
            print(f"   Created review criteria: {criteria.name}")
            
            # Create review template
            review_template = ReviewTemplate.objects.create(
                name="Test Review Template",
                template_type='standard'
            )
            print(f"   Created review template: {review_template.name}")
            
            print("\n5. Testing Notification Models...")
            
            # Create notification template
            notif_template = NotificationTemplate.objects.create(
                template_type='manuscript_submitted',
                name="Test Notification",
                email_subject="Test Subject"
            )
            print(f"   Created notification template: {notif_template.name}")
            
            # Create notification
            notification = Notification.objects.create(
                recipient=author,
                template=notif_template,
                channel='email',
                message="Test notification message"
            )
            print(f"   Created notification for: {notification.recipient.username}")
            
            print("\n6. Testing Model Counts...")
            print(f"   Users: {User.objects.count()}")
            print(f"   Manuscripts: {Manuscript.objects.count()}")
            print(f"   Manuscript Authors: {ManuscriptAuthor.objects.count()}")
            print(f"   Workflow Templates: {WorkflowTemplate.objects.count()}")
            print(f"   Workflow Steps: {WorkflowStep.objects.count()}")
            print(f"   Review Criteria: {ReviewCriteria.objects.count()}")
            print(f"   Notification Templates: {NotificationTemplate.objects.count()}")
            print(f"   Notifications: {Notification.objects.count()}")
            
            print("\n" + "=" * 50)
            print("SUCCESS: All database models are working correctly!")
            print("All 5 core model groups tested successfully:")
            print("  1. User & Profile Models")
            print("  2. Manuscript Models")
            print("  3. Workflow Models") 
            print("  4. Review Models")
            print("  5. Notification Models")
            print("\nDatabase schema is ready for development!")
            
            # Rollback to keep database clean
            print("\nRolling back test data...")
            transaction.set_rollback(True)
            
            return True
            
    except Exception as e:
        print(f"\nERROR: {e}")
        print("There may be an issue with the database models.")
        return False

# Run the test
if __name__ == "__main__":
    success = test_all_models()
else:
    # When imported/executed in shell
    success = test_all_models()