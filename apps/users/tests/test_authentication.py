"""
Test cases for authentication functionality including login/logout views and security features.
"""

import pytest
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.utils import timezone
from datetime import timedelta
from unittest.mock import patch

from apps.users.models import LoginAttempt, UserActivityLog
from apps.users.services import UserAuthenticationService
from apps.users.forms import PASLoginForm
from apps.users.tests.factories import UserFactory

User = get_user_model()


class LoginViewTestCase(TestCase):
    """Test cases for custom login view."""
    
    def setUp(self):
        self.client = Client()
        self.login_url = reverse('users:login')
        self.user = UserFactory(
            username='testuser',
            email='test@example.com',
            role='author',
            is_active=True,
            email_verified=True
        )
        self.user.set_password('testpassword123')
        self.user.save()
    
    def test_login_page_accessible(self):
        """Test that login page is accessible."""
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sign In to PAS Workflow System')
        self.assertContains(response, 'Username or email address')
    
    def test_successful_login_with_username(self):
        """Test successful login using username."""
        response = self.client.post(self.login_url, {
            'username': 'testuser',
            'password': 'testpassword123'
        })
        
        # Should redirect to role-based dashboard
        self.assertEqual(response.status_code, 302)
        
        # User should be logged in
        user = User.objects.get(username='testuser')
        self.assertTrue('_auth_user_id' in self.client.session)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)
    
    def test_successful_login_with_email(self):
        """Test successful login using email address."""
        response = self.client.post(self.login_url, {
            'username': 'test@example.com',
            'password': 'testpassword123'
        })
        
        # Should redirect to role-based dashboard
        self.assertEqual(response.status_code, 302)
        
        # User should be logged in
        user = User.objects.get(email='test@example.com')
        self.assertTrue('_auth_user_id' in self.client.session)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)
    
    def test_failed_login_invalid_credentials(self):
        """Test login failure with invalid credentials."""
        response = self.client.post(self.login_url, {
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        
        # Should stay on login page
        self.assertEqual(response.status_code, 200)
        
        # Should show error message
        self.assertContains(response, 'Please enter a correct username and password')
        
        # Should not be logged in
        self.assertFalse('_auth_user_id' in self.client.session)
        
        # Should record failed login attempt
        attempt = LoginAttempt.objects.filter(username='testuser').first()
        self.assertIsNotNone(attempt)
        self.assertFalse(attempt.success)
        self.assertEqual(attempt.failure_reason, 'invalid_credentials')
    
    def test_failed_login_inactive_user(self):
        """Test login failure for inactive user."""
        self.user.is_active = False
        self.user.save()
        
        response = self.client.post(self.login_url, {
            'username': 'testuser',
            'password': 'testpassword123'
        })
        
        # Should stay on login page
        self.assertEqual(response.status_code, 200)
        
        # Should show appropriate error
        self.assertContains(response, 'deactivated')
        
        # Should record failed login attempt
        attempt = LoginAttempt.objects.filter(username='testuser').first()
        self.assertIsNotNone(attempt)
        self.assertFalse(attempt.success)
        self.assertEqual(attempt.failure_reason, 'account_inactive')
    
    def test_login_rate_limiting(self):
        """Test login rate limiting after multiple failed attempts."""
        # Create multiple failed attempts
        for i in range(5):
            LoginAttempt.record_attempt(
                username='testuser',
                ip_address='127.0.0.1',
                success=False,
                failure_reason='invalid_credentials'
            )
        
        # Next login attempt should be blocked
        response = self.client.post(self.login_url, {
            'username': 'testuser',
            'password': 'testpassword123'
        }, REMOTE_ADDR='127.0.0.1')
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Too many failed login attempts')
    
    def test_remember_me_functionality(self):
        """Test remember me session expiry."""
        # Login with remember me checked
        response = self.client.post(self.login_url, {
            'username': 'testuser',
            'password': 'testpassword123',
            'remember_me': True
        })
        
        # Session should have long expiry
        self.assertIsNotNone(self.client.session.get_expiry_age())
        self.assertGreater(self.client.session.get_expiry_age(), 86400)  # More than 1 day
    
    def test_role_based_redirect(self):
        """Test that users are redirected to their role-specific dashboard."""
        # Test different role redirects
        roles_and_expected = [
            ('author', 'dashboard:author'),
            ('reviewer', 'dashboard:reviewer'),
            ('journal_editor', 'dashboard:journal_editor'),
            ('section_editor', 'dashboard:section_editor'),
            ('editor_in_chief', 'dashboard:editor_in_chief'),
            ('administrator', 'dashboard:admin'),
        ]
        
        for role, expected_url in roles_and_expected:
            user = UserFactory(
                username=f'user_{role}',
                role=role,
                is_active=True,
                email_verified=True
            )
            user.set_password('testpass123')
            user.save()
            
            with patch('apps.users.services.UserAuthenticationService.get_role_based_redirect_url') as mock_redirect:
                mock_redirect.return_value = expected_url
                
                response = self.client.post(self.login_url, {
                    'username': f'user_{role}',
                    'password': 'testpass123'
                })
                
                mock_redirect.assert_called_once_with(user)
            
            self.client.logout()
    
    def test_activity_logging(self):
        """Test that login activity is properly logged."""
        response = self.client.post(self.login_url, {
            'username': 'testuser',
            'password': 'testpassword123'
        })
        
        # Should create activity log entry
        log_entry = UserActivityLog.objects.filter(
            user=self.user,
            action='login'
        ).first()
        
        self.assertIsNotNone(log_entry)
        self.assertEqual(log_entry.description, 'User logged in successfully')
    
    def test_redirect_authenticated_user(self):
        """Test that authenticated users are redirected away from login page."""
        self.client.login(username='testuser', password='testpassword123')
        
        response = self.client.get(self.login_url)
        
        # Should redirect away from login page
        self.assertEqual(response.status_code, 302)


class LogoutViewTestCase(TestCase):
    """Test cases for custom logout view."""
    
    def setUp(self):
        self.client = Client()
        self.logout_url = reverse('users:logout')
        self.login_url = reverse('users:login')
        self.user = UserFactory(
            username='testuser',
            role='author',
            is_active=True
        )
        self.user.set_password('testpassword123')
        self.user.save()
    
    def test_successful_logout(self):
        """Test successful logout."""
        # Login first
        self.client.login(username='testuser', password='testpassword123')
        
        # Logout
        response = self.client.post(self.logout_url)
        
        # Should redirect to login page
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, self.login_url)
        
        # User should not be logged in
        self.assertFalse('_auth_user_id' in self.client.session)
    
    def test_logout_activity_logging(self):
        """Test that logout activity is properly logged."""
        # Login first
        self.client.login(username='testuser', password='testpassword123')
        
        # Logout
        response = self.client.post(self.logout_url)
        
        # Should create activity log entry
        log_entry = UserActivityLog.objects.filter(
            user=self.user,
            action='logout'
        ).first()
        
        self.assertIsNotNone(log_entry)
        self.assertEqual(log_entry.description, 'User logged out')
    
    def test_logout_success_message(self):
        """Test that logout shows success message."""
        # Login first
        self.client.login(username='testuser', password='testpassword123')
        
        # Logout
        response = self.client.post(self.logout_url, follow=True)
        
        # Should show success message
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('successfully logged out' in str(m) for m in messages))


class LoginFormTestCase(TestCase):
    """Test cases for custom login form."""
    
    def setUp(self):
        self.user = UserFactory(
            username='testuser',
            email='test@example.com',
            is_active=True
        )
        self.user.set_password('testpassword123')
        self.user.save()
    
    def test_form_valid_with_username(self):
        """Test form validation with username."""
        form = PASLoginForm(data={
            'username': 'testuser',
            'password': 'testpassword123'
        })
        
        self.assertTrue(form.is_valid())
    
    def test_form_valid_with_email(self):
        """Test form validation with email."""
        form = PASLoginForm(data={
            'username': 'test@example.com',
            'password': 'testpassword123'
        })
        
        self.assertTrue(form.is_valid())
    
    def test_form_invalid_credentials(self):
        """Test form with invalid credentials."""
        form = PASLoginForm(data={
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        
        self.assertFalse(form.is_valid())
    
    def test_remember_me_field(self):
        """Test remember me field functionality."""
        form = PASLoginForm(data={
            'username': 'testuser',
            'password': 'testpassword123',
            'remember_me': True
        })
        
        self.assertTrue(form.is_valid())
        self.assertTrue(form.cleaned_data['remember_me'])


class UserAuthenticationServiceTestCase(TestCase):
    """Test cases for authentication service methods."""
    
    def setUp(self):
        self.user = UserFactory(
            username='testuser',
            role='author',
            is_active=True,
            email_verified=True
        )
    
    def test_get_role_based_redirect_url(self):
        """Test role-based redirect URL generation."""
        test_cases = [
            ('author', 'dashboard:author'),
            ('reviewer', 'dashboard:reviewer'),
            ('journal_editor', 'dashboard:journal_editor'),
            ('section_editor', 'dashboard:section_editor'),
            ('editor_in_chief', 'dashboard:editor_in_chief'),
            ('administrator', 'dashboard:admin'),
        ]
        
        for role, expected_url in test_cases:
            self.user.role = role
            result = UserAuthenticationService.get_role_based_redirect_url(self.user)
            self.assertEqual(result, expected_url)
    
    def test_validate_login_attempt_success(self):
        """Test successful login attempt validation."""
        from django.test import RequestFactory
        request = RequestFactory().post('/')
        request.META['REMOTE_ADDR'] = '127.0.0.1'
        
        is_allowed, message = UserAuthenticationService.validate_login_attempt(
            'testuser', request
        )
        
        self.assertTrue(is_allowed)
        self.assertEqual(message, 'Login allowed')
    
    def test_validate_login_attempt_inactive_user(self):
        """Test login validation for inactive user."""
        from django.test import RequestFactory
        request = RequestFactory().post('/')
        request.META['REMOTE_ADDR'] = '127.0.0.1'
        
        self.user.is_active = False
        self.user.save()
        
        is_allowed, message = UserAuthenticationService.validate_login_attempt(
            'testuser', request
        )
        
        self.assertFalse(is_allowed)
        self.assertIn('deactivated', message)
    
    def test_validate_login_attempt_rate_limited(self):
        """Test login validation with rate limiting."""
        from django.test import RequestFactory
        request = RequestFactory().post('/')
        request.META['REMOTE_ADDR'] = '127.0.0.1'
        
        # Create multiple failed attempts
        for i in range(5):
            LoginAttempt.record_attempt(
                username='testuser',
                ip_address='127.0.0.1',
                success=False,
                failure_reason='invalid_credentials'
            )
        
        is_allowed, message = UserAuthenticationService.validate_login_attempt(
            'testuser', request
        )
        
        self.assertFalse(is_allowed)
        self.assertIn('Too many failed', message)
    
    def test_record_login_attempt(self):
        """Test login attempt recording."""
        from django.test import RequestFactory
        request = RequestFactory().post('/')
        request.META['REMOTE_ADDR'] = '127.0.0.1'
        request.META['HTTP_USER_AGENT'] = 'Test Browser'
        
        UserAuthenticationService.record_login_attempt(
            'testuser', request, success=True
        )
        
        attempt = LoginAttempt.objects.filter(username='testuser').first()
        self.assertIsNotNone(attempt)
        self.assertTrue(attempt.success)
        self.assertEqual(attempt.ip_address, '127.0.0.1')
        self.assertEqual(attempt.user_agent, 'Test Browser')
    
    def test_get_login_redirect_considerations(self):
        """Test login redirect considerations."""
        # User with unverified email
        self.user.email_verified = False
        self.user.save()
        
        considerations = UserAuthenticationService.get_login_redirect_considerations(self.user)
        
        self.assertTrue(considerations['email_verification_required'])
        self.assertIn('verify your email', considerations['messages'][0])


class LoginAttemptModelTestCase(TestCase):
    """Test cases for LoginAttempt model."""
    
    def test_record_attempt(self):
        """Test recording login attempt."""
        attempt = LoginAttempt.record_attempt(
            username='testuser',
            ip_address='127.0.0.1',
            user_agent='Test Browser',
            success=True
        )
        
        self.assertEqual(attempt.username, 'testuser')
        self.assertEqual(attempt.ip_address, '127.0.0.1')
        self.assertEqual(attempt.user_agent, 'Test Browser')
        self.assertTrue(attempt.success)
    
    def test_get_recent_failed_attempts(self):
        """Test getting recent failed attempts count."""
        # Create some failed attempts
        for i in range(3):
            LoginAttempt.record_attempt(
                username='testuser',
                ip_address='127.0.0.1',
                success=False,
                failure_reason='invalid_credentials'
            )
        
        count = LoginAttempt.get_recent_failed_attempts(username='testuser')
        self.assertEqual(count, 3)
        
        count = LoginAttempt.get_recent_failed_attempts(ip_address='127.0.0.1')
        self.assertEqual(count, 3)
    
    def test_is_locked_out(self):
        """Test lockout detection."""
        # Create multiple failed attempts
        for i in range(5):
            LoginAttempt.record_attempt(
                username='testuser',
                ip_address='127.0.0.1',
                success=False,
                failure_reason='invalid_credentials'
            )
        
        self.assertTrue(LoginAttempt.is_locked_out(username='testuser'))
        self.assertTrue(LoginAttempt.is_locked_out(ip_address='127.0.0.1'))
        
        # Different user/IP should not be locked
        self.assertFalse(LoginAttempt.is_locked_out(username='otheruser'))
        self.assertFalse(LoginAttempt.is_locked_out(ip_address='192.168.1.1'))
    
    def test_lockout_expiry(self):
        """Test that lockouts expire after the specified time."""
        # Create old failed attempts (older than 15 minutes)
        old_time = timezone.now() - timedelta(minutes=20)
        for i in range(5):
            attempt = LoginAttempt.record_attempt(
                username='testuser',
                ip_address='127.0.0.1',
                success=False,
                failure_reason='invalid_credentials'
            )
            attempt.timestamp = old_time
            attempt.save()
        
        # Should not be locked out because attempts are old
        self.assertFalse(LoginAttempt.is_locked_out(username='testuser'))
        self.assertFalse(LoginAttempt.is_locked_out(ip_address='127.0.0.1'))


class SecurityIntegrationTestCase(TestCase):
    """Integration tests for security features."""
    
    def setUp(self):
        self.client = Client()
        self.login_url = reverse('users:login')
        self.user = UserFactory(
            username='testuser',
            email='test@example.com',
            role='author',
            is_active=True,
            email_verified=True
        )
        self.user.set_password('testpassword123')
        self.user.save()
    
    def test_complete_security_workflow(self):
        """Test complete security workflow from multiple failed attempts to successful login."""
        # Step 1: Make multiple failed login attempts
        for i in range(4):
            response = self.client.post(self.login_url, {
                'username': 'testuser',
                'password': 'wrongpassword'
            })
            self.assertEqual(response.status_code, 200)
        
        # Step 2: 5th attempt should trigger rate limiting
        response = self.client.post(self.login_url, {
            'username': 'testuser',
            'password': 'testpassword123'  # Even with correct password
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Too many failed')
        
        # Step 3: Verify login attempts were recorded
        failed_attempts = LoginAttempt.objects.filter(
            username='testuser',
            success=False
        ).count()
        self.assertEqual(failed_attempts, 5)  # 4 wrong password + 1 rate limited
        
        # Step 4: Verify activity logs were created
        activity_logs = UserActivityLog.objects.filter(
            user=self.user,
            action='login_failed'
        ).count()
        self.assertEqual(activity_logs, 4)  # Only the wrong password attempts
    
    def test_ip_based_rate_limiting(self):
        """Test rate limiting based on IP address."""
        # Create failed attempts from different users but same IP
        users = []
        for i in range(3):
            user = UserFactory(
                username=f'user{i}',
                is_active=True
            )
            user.set_password('password123')
            user.save()
            users.append(user)
        
        # Make failed attempts from each user
        for user in users:
            for j in range(2):
                self.client.post(self.login_url, {
                    'username': user.username,
                    'password': 'wrongpassword'
                }, REMOTE_ADDR='192.168.1.100')
        
        # Now any user from this IP should be rate limited
        response = self.client.post(self.login_url, {
            'username': users[0].username,
            'password': 'password123'
        }, REMOTE_ADDR='192.168.1.100')
        
        self.assertContains(response, 'Too many failed')