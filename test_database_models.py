#!/usr/bin/env python
"""
Comprehensive test script to verify all PAS database models are working correctly.
Run with: python manage.py shell < test_database_models.py
"""

import os
import sys
import django
from django.db import transaction
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

# Ensure Django is configured
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')
django.setup()

# Import all models
User = get_user_model()

# Manuscript models
from apps.manuscripts.models import Manuscript, ManuscriptAuthor, ManuscriptFile, ManuscriptKeyword

# Workflow models  
from apps.workflow.models import WorkflowTemplate, WorkflowStep, WorkflowHistory, WorkflowPerformanceMetrics

# Review models
from apps.reviews.models import (
    ReviewCriteria, ReviewTemplate, ReviewAssignment, 
    Review, ReviewCriteriaScore, ReviewFile, ReviewerPerformance
)

# User profile models (from users app)
from apps.users.models import UserProfile, ReviewerProfile, ReviewerMatchingProfile

# Notification models
from apps.notifications.models import (
    NotificationTemplate, Notification, NotificationPreference, NotificationDigest
)

print("🚀 Starting PAS Database Models Test")
print("=" * 60)

def test_user_models():
    """Test User and related profile models"""
    print("\n📝 Testing User Models...")
    
    try:
        # Create test users for different roles
        author = User.objects.create_user(
            username='test_author',
            email='author@test.com',
            password='testpass123',
            role='author',
            first_name='John',
            last_name='Smith',
            institution='Test University'
        )
        
        reviewer = User.objects.create_user(
            username='test_reviewer',
            email='reviewer@test.com', 
            password='testpass123',
            role='reviewer',
            first_name='Dr. Jane',
            last_name='Expert',
            institution='Review Institute'
        )
        
        editor = User.objects.create_user(
            username='test_editor',
            email='editor@test.com',
            password='testpass123', 
            role='section_editor',
            first_name='Prof. Mike',
            last_name='Editor'
        )
        
        print(f"✅ Created users: {User.objects.count()} total")
        print(f"   - Author: {author.get_full_name()} ({author.role})")
        print(f"   - Reviewer: {reviewer.get_full_name()} ({reviewer.role})")
        print(f"   - Editor: {editor.get_full_name()} ({editor.role})")
        
        # Test UserProfile creation
        profile = UserProfile.objects.create(
            user=author,
            bio="Agricultural scientist specializing in crop genetics",
            orcid="0000-0000-0000-0000"
        )
        print(f"✅ Created UserProfile for {author.username}")
        
        # Test ReviewerProfile creation
        if not hasattr(reviewer, 'reviewer_profile'):
            reviewer_profile = ReviewerProfile.objects.create(
                reviewer=reviewer,
                primary_research_areas=['crop_science', 'plant_breeding'],
                expertise_keywords={'genetics': 0.9, 'breeding': 0.8, 'crops': 0.7},
                total_publications=25,
                h_index=12,
                reviews_completed=15,
                review_quality_score=4.2
            )
            print(f"✅ Created ReviewerProfile for {reviewer.username}")
        
        return author, reviewer, editor
        
    except Exception as e:
        print(f"❌ Error in User models: {e}")
        raise

def test_manuscript_models(author):
    """Test Manuscript and related models"""
    print("\n📄 Testing Manuscript Models...")
    
    try:
        # Create manuscript
        manuscript = Manuscript.objects.create(
            primary_contact=author,
            title="Advanced Crop Genetics in Philippine Agriculture",
            abstract="This study examines innovative genetic approaches to improving crop yields in tropical climates.",
            research_area='crop_science',
            manuscript_type='research_article',
            word_count=5500,
            status='submitted'
        )
        
        print(f"✅ Created Manuscript: {manuscript.tracking_id}")
        print(f"   - Title: {manuscript.title[:50]}...")
        print(f"   - Status: {manuscript.get_status_display()}")
        print(f"   - Word count: {manuscript.word_count}")
        
        # Add authors
        author1 = ManuscriptAuthor.objects.create(
            manuscript=manuscript,
            first_name='John',
            last_name='Smith', 
            email='john.smith@test.com',
            institution='Test University',
            order=1,
            is_corresponding=True
        )
        
        author2 = ManuscriptAuthor.objects.create(
            manuscript=manuscript,
            first_name='Jane',
            last_name='Doe',
            email='jane.doe@test.com', 
            institution='Research Institute',
            order=2
        )
        
        print(f"✅ Added {manuscript.authors.count()} authors")
        
        # Add keywords
        keywords = ['genetics', 'agriculture', 'crops', 'breeding', 'philippines']
        for keyword in keywords:
            ManuscriptKeyword.objects.create(
                manuscript=manuscript,
                keyword=keyword,
                weight=0.8
            )
        
        print(f"✅ Added {manuscript.keywords.count()} keywords")
        
        return manuscript
        
    except Exception as e:
        print(f"❌ Error in Manuscript models: {e}")
        raise

def test_workflow_models(manuscript, editor):
    """Test Workflow models"""
    print("\n⚙️ Testing Workflow Models...")
    
    try:
        # Create workflow template
        template = WorkflowTemplate.objects.create(
            name="Standard Review Process",
            template_type='standard',
            je_assessment_days=4,
            se_evaluation_days=14, 
            review_period_days=21,
            final_decision_days=5,
            min_reviewers_required=2
        )
        print(f"✅ Created WorkflowTemplate: {template.name}")
        
        # Create workflow step
        step = WorkflowStep.objects.create(
            manuscript=manuscript,
            template=template,
            step_type='je_assessment',
            assigned_to=editor,
            status='active',
            deadline=timezone.now() + timedelta(days=4)
        )
        print(f"✅ Created WorkflowStep: {step.get_step_type_display()}")
        print(f"   - Assigned to: {step.assigned_to.get_full_name()}")
        print(f"   - Deadline: {step.deadline.strftime('%Y-%m-%d')}")
        
        # Create workflow history entry
        history = WorkflowHistory.objects.create(
            manuscript=manuscript,
            step=step,
            action_type='step_assigned',
            performed_by=editor,
            description="Journal Editor assigned for initial assessment"
        )
        print(f"✅ Created WorkflowHistory entry")
        
        return template, step
        
    except Exception as e:
        print(f"❌ Error in Workflow models: {e}")
        raise

def test_review_models(manuscript, reviewer):
    """Test Review models"""
    print("\n📋 Testing Review Models...")
    
    try:
        # Create review criteria
        criteria = ReviewCriteria.objects.create(
            name="Methodology Quality",
            criteria_type='methodology',
            description="Assess the quality of research methodology",
            max_score=5,
            weight=0.3
        )
        print(f"✅ Created ReviewCriteria: {criteria.name}")
        
        # Create review template
        template = ReviewTemplate.objects.create(
            name="Standard Research Article Review",
            template_type='standard',
            estimated_completion_minutes=120
        )
        template.criteria.add(criteria)
        print(f"✅ Created ReviewTemplate: {template.name}")
        
        # Create review assignment
        assignment = ReviewAssignment.objects.create(
            manuscript=manuscript,
            reviewer=reviewer,
            assigned_by_id=1,  # Assuming admin user exists
            template=template,
            status='accepted',
            deadline=timezone.now() + timedelta(days=21),
            ai_match_score=0.85,
            ai_match_reasoning="Strong expertise match in crop genetics and breeding"
        )
        print(f"✅ Created ReviewAssignment")
        print(f"   - Reviewer: {assignment.reviewer.get_full_name()}")
        print(f"   - AI Match Score: {assignment.ai_match_score}")
        print(f"   - Status: {assignment.get_status_display()}")
        
        # Create review
        review = Review.objects.create(
            assignment=assignment,
            recommendation='minor_revisions',
            summary="Well-executed study with minor methodological concerns",
            strengths="Strong experimental design, comprehensive data analysis",
            weaknesses="Limited discussion of practical applications",
            public_comments="Please address the statistical analysis concerns",
            overall_score=4,
            methodology_score=4,
            significance_score=5,
            clarity_score=4,
            originality_score=4
        )
        print(f"✅ Created Review")
        print(f"   - Recommendation: {review.get_recommendation_display()}")
        print(f"   - Overall Score: {review.overall_score}/5")
        
        return assignment, review
        
    except Exception as e:
        print(f"❌ Error in Review models: {e}")
        raise

def test_notification_models(author):
    """Test Notification models"""
    print("\n🔔 Testing Notification Models...")
    
    try:
        # Create notification template
        template = NotificationTemplate.objects.create(
            template_type='manuscript_submitted',
            name="Manuscript Submission Confirmation",
            email_subject="Your manuscript has been submitted - {{manuscript.tracking_id}}",
            email_body_text="Dear {{user.first_name}}, your manuscript '{{manuscript.title}}' has been successfully submitted.",
            notification_title="Manuscript Submitted",
            notification_message="{{manuscript.title}} has been submitted for review"
        )
        print(f"✅ Created NotificationTemplate: {template.name}")
        
        # Create notification
        notification = Notification.objects.create(
            recipient=author,
            template=template,
            channel='email',
            subject=f"Your manuscript has been submitted - PAS20250001",
            message="Dear John, your manuscript has been successfully submitted.",
            context_data={'manuscript': {'title': 'Test Paper', 'tracking_id': 'PAS20250001'}}
        )
        print(f"✅ Created Notification")
        print(f"   - Recipient: {notification.recipient.get_full_name()}")
        print(f"   - Channel: {notification.get_channel_display()}")
        print(f"   - Subject: {notification.subject}")
        
        # Create notification preferences
        preferences = NotificationPreference.objects.create(
            user=author,
            email_enabled=True,
            in_app_enabled=True,
            manuscript_updates_frequency='immediate',
            quiet_hours_enabled=True
        )
        print(f"✅ Created NotificationPreference for {author.username}")
        
        return template, notification, preferences
        
    except Exception as e:
        print(f"❌ Error in Notification models: {e}")
        raise

def run_model_counts():
    """Display count of all models"""
    print("\n📊 Model Counts Summary:")
    print("-" * 40)
    
    # User models
    print(f"Users: {User.objects.count()}")
    print(f"User Profiles: {UserProfile.objects.count()}")
    print(f"Reviewer Profiles: {ReviewerProfile.objects.count()}")
    
    # Manuscript models
    print(f"Manuscripts: {Manuscript.objects.count()}")
    print(f"Manuscript Authors: {ManuscriptAuthor.objects.count()}")
    print(f"Manuscript Keywords: {ManuscriptKeyword.objects.count()}")
    
    # Workflow models
    print(f"Workflow Templates: {WorkflowTemplate.objects.count()}")
    print(f"Workflow Steps: {WorkflowStep.objects.count()}")
    print(f"Workflow History: {WorkflowHistory.objects.count()}")
    
    # Review models
    print(f"Review Criteria: {ReviewCriteria.objects.count()}")
    print(f"Review Templates: {ReviewTemplate.objects.count()}")
    print(f"Review Assignments: {ReviewAssignment.objects.count()}")
    print(f"Reviews: {Review.objects.count()}")
    
    # Notification models
    print(f"Notification Templates: {NotificationTemplate.objects.count()}")
    print(f"Notifications: {Notification.objects.count()}")
    print(f"Notification Preferences: {NotificationPreference.objects.count()}")

def test_model_relationships():
    """Test key model relationships"""
    print("\n🔗 Testing Model Relationships...")
    
    try:
        # Test manuscript -> authors relationship
        manuscript = Manuscript.objects.first()
        if manuscript:
            authors = manuscript.authors.all()
            print(f"✅ Manuscript has {authors.count()} authors")
            for author in authors:
                print(f"   - {author.first_name} {author.last_name} (Order: {author.order})")
        
        # Test reviewer -> assignments relationship
        reviewer = User.objects.filter(role='reviewer').first()
        if reviewer and hasattr(reviewer, 'review_assignments'):
            assignments = reviewer.review_assignments.all()
            print(f"✅ Reviewer has {assignments.count()} review assignments")
        
        # Test user -> notifications relationship
        user = User.objects.first()
        if user:
            notifications = user.notifications.all()
            print(f"✅ User has {notifications.count()} notifications")
            
        print("✅ All relationship tests passed")
        
    except Exception as e:
        print(f"❌ Error in relationship tests: {e}")
        raise

def main():
    """Run all tests"""
    try:
        with transaction.atomic():
            # Run all model tests
            author, reviewer, editor = test_user_models()
            manuscript = test_manuscript_models(author)
            template, step = test_workflow_models(manuscript, editor)
            assignment, review = test_review_models(manuscript, reviewer)
            notification_template, notification, preferences = test_notification_models(author)
            
            # Test relationships
            test_model_relationships()
            
            # Show summary
            run_model_counts()
            
            print("\n" + "=" * 60)
            print("🎉 ALL TESTS PASSED! Database schema is working correctly.")
            print("✅ All 5 core model groups are functioning properly:")
            print("   1. ✅ User & Profile Models")
            print("   2. ✅ Manuscript Models") 
            print("   3. ✅ Workflow Models")
            print("   4. ✅ Review Models")
            print("   5. ✅ Notification Models")
            print("\n🚀 Ready for next development phase!")
            
            # Rollback the transaction to keep database clean
            print("\n🧹 Rolling back test data to keep database clean...")
            transaction.set_rollback(True)
            
    except Exception as e:
        print(f"\n💥 TEST FAILED: {e}")
        print("Please check the error above and fix any issues.")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)