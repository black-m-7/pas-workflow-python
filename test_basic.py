#!/usr/bin/env python
"""
Basic test to verify PAS database models work.
"""

import os
import django
from django.db import transaction

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')
django.setup()

from django.contrib.auth import get_user_model
User = get_user_model()

print("Basic PAS Database Test")
print("=" * 30)

try:
    with transaction.atomic():
        # Test 1: User creation
        print("1. Testing User model...")
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            role='author'
        )
        print(f"   Created user: {user.username} ({user.role})")
        
        # Test 2: Manuscript creation
        print("2. Testing Manuscript model...")
        from apps.manuscripts.models import Manuscript
        manuscript = Manuscript.objects.create(
            primary_contact=user,
            title="Test Research Paper",
            abstract="Test abstract content",
            status='submitted'
        )
        print(f"   Created manuscript: {manuscript.tracking_id}")
        
        # Test 3: Workflow template
        print("3. Testing Workflow model...")
        from apps.workflow.models import WorkflowTemplate
        template = WorkflowTemplate.objects.create(
            name="Basic Template",
            template_type='standard'
        )
        print(f"   Created workflow template: {template.name}")
        
        # Test 4: Notification template  
        print("4. Testing Notification model...")
        from apps.notifications.models import NotificationTemplate
        notif_template = NotificationTemplate.objects.create(
            template_type='manuscript_submitted',
            name="Basic Notification"
        )
        print(f"   Created notification template: {notif_template.name}")
        
        # Test 5: Basic counts
        print("5. Model counts:")
        print(f"   Users: {User.objects.count()}")
        print(f"   Manuscripts: {Manuscript.objects.count()}")
        print(f"   Workflow Templates: {WorkflowTemplate.objects.count()}")
        print(f"   Notification Templates: {NotificationTemplate.objects.count()}")
        
        print("\n" + "=" * 30)
        print("SUCCESS! All basic models work correctly.")
        print("Database schema is functional!")
        
        # Rollback to keep database clean
        transaction.set_rollback(True)

except Exception as e:
    print(f"\nERROR: {e}")
    print("Check the model definitions or database migrations.")

print("\nTest completed.")