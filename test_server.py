#!/usr/bin/env python
"""Test server to debug URL issues."""

import os
import sys
import django
from django.conf import settings
from django.core.management import execute_from_command_line

# Add the project to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')

if __name__ == '__main__':
    print("Starting Django with debugging...")
    
    # Set up Django
    django.setup()
    
    print("Django setup complete")
    print("INSTALLED_APPS:", settings.INSTALLED_APPS)
    print("ROOT_URLCONF:", settings.ROOT_URLCONF)
    
    # Test URL loading
    try:
        from core.urls import urlpatterns
        print(f"URL patterns loaded: {len(urlpatterns)}")
        for pattern in urlpatterns:
            print(f"  - {pattern}")
    except Exception as e:
        print(f"Error loading URLs: {e}")
        import traceback
        traceback.print_exc()
    
    # Start the development server
    execute_from_command_line(['manage.py', 'runserver', '127.0.0.1:8001'])