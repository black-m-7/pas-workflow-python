#!/usr/bin/env python
"""Debug script to test URL loading issues."""

import os
import sys
import django
from django.conf import settings

# Add the project to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')
django.setup()

print("Django setup complete")

# Test loading the main URLs
try:
    from core.urls import urlpatterns
    print(f"Main URL patterns loaded successfully: {len(urlpatterns)} patterns")
    
    for i, pattern in enumerate(urlpatterns):
        print(f"  {i+1}. {pattern.pattern}")
        
except Exception as e:
    print(f"Error loading main URLs: {e}")
    import traceback
    traceback.print_exc()

# Test URL resolution
from django.urls import reverse, resolve

try:
    register_url = reverse('users:register')
    print(f"Register URL reverse lookup: {register_url}")
    
    resolved = resolve('/users/register/')
    print(f"URL resolution: {resolved}")
    
except Exception as e:
    print(f"Error with URL operations: {e}")
    import traceback
    traceback.print_exc()