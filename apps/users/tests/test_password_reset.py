"""
Comprehensive test suite for password reset functionality.
"""

import re
from datetime import timedelta
from unittest.mock import patch, Mock

from django.test import TestCase, override_settings
from django.urls import reverse
from django.core import mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.utils import timezone
from django.core.cache import cache
from django.conf import settings
from django.db import transaction

from apps.users.models import User, UserActivityLog
from apps.users.forms import PASPasswordResetForm, PASSetPasswordForm
from apps.users.services import PasswordResetService


class PasswordResetFormTestCase(TestCase):
    """Test password reset forms."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='oldpassword123',
            first_name='Test',
            last_name='User',
            role='author',
            institution='Test University',
            is_active=True,
            email_verified=True
        )
    
    def test_password_reset_form_valid_email(self):
        """Test password reset form with valid email."""
        form = PASPasswordResetForm({'email': 'test@example.com'})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.user_cache, self.user)
    
    def test_password_reset_form_nonexistent_email(self):
        """Test password reset form with non-existent email."""
        form = PASPasswordResetForm({'email': 'nonexistent@example.com'})
        self.assertFalse(form.is_valid())
        self.assertIn('If this email address exists', str(form.errors['email'][0]))
    
    def test_password_reset_form_inactive_user(self):
        """Test password reset form with inactive user."""
        self.user.is_active = False
        self.user.save()
        
        form = PASPasswordResetForm({'email': 'test@example.com'})
        self.assertFalse(form.is_valid())
        self.assertIn('deactivated', str(form.errors['email'][0]))
    
    def test_password_reset_form_empty_email(self):
        """Test password reset form with empty email."""
        form = PASPasswordResetForm({'email': ''})
        self.assertFalse(form.is_valid())
        self.assertIn('required', str(form.errors['email'][0]))
    
    def test_password_reset_form_get_users(self):
        """Test get_users method."""
        form = PASPasswordResetForm()
        users = list(form.get_users('test@example.com'))
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0], self.user)
        
        # Test with non-existent email
        users = list(form.get_users('nonexistent@example.com'))
        self.assertEqual(len(users), 0)


class SetPasswordFormTestCase(TestCase):
    """Test set password form."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='oldpassword123',
            first_name='Test',
            last_name='User',
            role='author',
            institution='Test University'
        )
    
    def test_set_password_form_valid(self):
        """Test set password form with valid passwords."""
        form_data = {
            'new_password1': 'NewSecurePass123',
            'new_password2': 'NewSecurePass123'
        }
        form = PASSetPasswordForm(user=self.user, data=form_data)
        self.assertTrue(form.is_valid())
    
    def test_set_password_form_too_short(self):
        """Test password too short validation."""
        form_data = {
            'new_password1': 'short',
            'new_password2': 'short'
        }
        form = PASSetPasswordForm(user=self.user, data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('8 characters', str(form.errors['new_password1'][0]))
    
    def test_set_password_form_no_letter(self):
        """Test password without letter validation."""
        form_data = {
            'new_password1': '12345678',
            'new_password2': '12345678'
        }
        form = PASSetPasswordForm(user=self.user, data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('one letter', str(form.errors['new_password1'][0]))
    
    def test_set_password_form_no_number(self):
        """Test password without number validation."""
        form_data = {
            'new_password1': 'OnlyLetters',
            'new_password2': 'OnlyLetters'
        }
        form = PASSetPasswordForm(user=self.user, data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('one number', str(form.errors['new_password1'][0]))
    
    def test_set_password_form_too_similar(self):
        """Test password too similar to user info."""
        form_data = {
            'new_password1': 'testuser123',  # Similar to username
            'new_password2': 'testuser123'
        }
        form = PASSetPasswordForm(user=self.user, data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('too similar', str(form.errors['new_password1'][0]))
    
    def test_set_password_form_common_password(self):
        """Test common password validation."""
        form_data = {
            'new_password1': 'password123',
            'new_password2': 'password123'
        }
        form = PASSetPasswordForm(user=self.user, data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('too common', str(form.errors['new_password1'][0]))
    
    def test_set_password_form_mismatch(self):
        """Test password confirmation mismatch."""
        form_data = {
            'new_password1': 'NewSecurePass123',
            'new_password2': 'DifferentPass123'
        }
        form = PASSetPasswordForm(user=self.user, data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("didn't match", str(form.errors['new_password2'][0]))
    
    def test_set_password_form_save(self):
        """Test password form save functionality."""
        old_password_hash = self.user.password
        
        form_data = {
            'new_password1': 'NewSecurePass123',
            'new_password2': 'NewSecurePass123'
        }
        form = PASSetPasswordForm(user=self.user, data=form_data)
        self.assertTrue(form.is_valid())
        
        # Save the form
        saved_user = form.save()
        
        # Check password was changed
        self.assertEqual(saved_user, self.user)
        self.assertNotEqual(saved_user.password, old_password_hash)
        self.assertTrue(saved_user.check_password('NewSecurePass123'))
        
        # Check activity log was created
        activity_logs = UserActivityLog.objects.filter(
            user=self.user, 
            action='password_reset'
        )
        self.assertTrue(activity_logs.exists())


class PasswordResetServiceTestCase(TestCase):
    """Test password reset service."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='oldpassword123',
            first_name='Test',
            last_name='User',
            role='author',
            institution='Test University',
            is_active=True,
            email_verified=True
        )
        cache.clear()  # Clear cache before each test
    
    def tearDown(self):
        cache.clear()  # Clear cache after each test
    
    @patch('apps.users.services.PasswordResetService._send_reset_email')
    def test_initiate_reset_success(self, mock_send_email):
        """Test successful password reset initiation."""
        mock_send_email.return_value = True
        
        success, message, user = PasswordResetService.initiate_reset('test@example.com')
        
        self.assertTrue(success)
        self.assertIn('reset instructions', message.lower())
        self.assertEqual(user, self.user)
        mock_send_email.assert_called_once()
        
        # Check activity log
        activity_logs = UserActivityLog.objects.filter(
            user=self.user,
            action='password_reset',
            description__icontains='email sent'
        )
        self.assertTrue(activity_logs.exists())
    
    def test_initiate_reset_nonexistent_user(self):
        """Test password reset for non-existent user."""
        success, message, user = PasswordResetService.initiate_reset('nonexistent@example.com')
        
        # Should return success to prevent email enumeration
        self.assertTrue(success)
        self.assertIn('if this email address exists', message.lower())
        self.assertIsNone(user)
    
    def test_initiate_reset_inactive_user(self):
        """Test password reset for inactive user."""
        self.user.is_active = False
        self.user.save()
        
        success, message, user = PasswordResetService.initiate_reset('test@example.com')
        
        self.assertFalse(success)
        self.assertIn('deactivated', message.lower())
        self.assertIsNone(user)
    
    @patch('apps.users.services.PasswordResetService._send_reset_email')
    def test_initiate_reset_email_failure(self, mock_send_email):
        """Test password reset when email sending fails."""
        mock_send_email.return_value = False
        
        success, message, user = PasswordResetService.initiate_reset('test@example.com')
        
        self.assertFalse(success)
        self.assertIn('failed to send', message.lower())
        self.assertEqual(user, self.user)
    
    def test_rate_limiting_by_email(self):
        """Test rate limiting by email address."""
        # Simulate multiple attempts
        for i in range(PasswordResetService.RESET_ATTEMPT_LIMIT):
            PasswordResetService._record_reset_attempt('test@example.com', '127.0.0.1')
        
        # Should be rate limited now
        success, message, user = PasswordResetService.initiate_reset('test@example.com')
        
        self.assertFalse(success)
        self.assertIn('too many', message.lower())
        self.assertIsNone(user)
    
    def test_rate_limiting_by_ip(self):
        """Test rate limiting by IP address."""
        # Create mock request
        mock_request = Mock()
        mock_request.META = {'REMOTE_ADDR': '192.168.1.1'}
        
        # Simulate multiple attempts from same IP
        for i in range(PasswordResetService.RESET_ATTEMPT_LIMIT):
            PasswordResetService._record_reset_attempt(f'user{i}@example.com', '192.168.1.1')
        
        # Should be rate limited now
        success, message, user = PasswordResetService.initiate_reset('test@example.com', request=mock_request)
        
        self.assertFalse(success)
        self.assertIn('too many', message.lower())
        self.assertIsNone(user)
    
    def test_validate_token_valid(self):
        """Test token validation with valid token."""
        # Generate valid token
        token = default_token_generator.make_token(self.user)
        uidb64 = urlsafe_base64_encode(force_bytes(self.user.pk))
        
        valid, user, message = PasswordResetService.validate_token(uidb64, token)
        
        self.assertTrue(valid)
        self.assertEqual(user, self.user)
        self.assertEqual(message, "Token is valid.")
    
    def test_validate_token_invalid(self):
        """Test token validation with invalid token."""
        uidb64 = urlsafe_base64_encode(force_bytes(self.user.pk))
        
        valid, user, message = PasswordResetService.validate_token(uidb64, 'invalid-token')
        
        self.assertFalse(valid)
        self.assertEqual(user, self.user)
        self.assertIn('expired or invalid', message.lower())
    
    def test_validate_token_nonexistent_user(self):
        """Test token validation with non-existent user."""
        uidb64 = urlsafe_base64_encode(force_bytes(99999))
        
        valid, user, message = PasswordResetService.validate_token(uidb64, 'some-token')
        
        self.assertFalse(valid)
        self.assertIsNone(user)
        self.assertIn('invalid', message.lower())
    
    def test_validate_token_inactive_user(self):
        """Test token validation with inactive user."""
        self.user.is_active = False
        self.user.save()
        
        token = default_token_generator.make_token(self.user)
        uidb64 = urlsafe_base64_encode(force_bytes(self.user.pk))
        
        valid, user, message = PasswordResetService.validate_token(uidb64, token)
        
        self.assertFalse(valid)
        self.assertIsNone(user)
        self.assertIn('deactivated', message.lower())
    
    @patch('apps.users.services.PasswordResetService._send_confirmation_email')
    def test_complete_reset_success(self, mock_send_confirmation):
        """Test successful password reset completion."""
        old_password_hash = self.user.password
        
        success, message = PasswordResetService.complete_reset(self.user, 'NewSecurePass123')
        
        self.assertTrue(success)
        self.assertIn('successfully reset', message.lower())
        
        # Refresh user from database
        self.user.refresh_from_db()
        self.assertNotEqual(self.user.password, old_password_hash)
        self.assertTrue(self.user.check_password('NewSecurePass123'))
        
        # Check confirmation email was sent
        mock_send_confirmation.assert_called_once()
        
        # Check activity log
        activity_logs = UserActivityLog.objects.filter(
            user=self.user,
            action='password_reset',
            description__icontains='completed successfully'
        )
        self.assertTrue(activity_logs.exists())
    
    @patch('apps.users.services.send_mail')
    @patch('apps.users.services.Site.objects.get_current')
    def test_send_reset_email(self, mock_get_site, mock_send_mail):
        """Test sending password reset email."""
        # Mock site
        mock_site = Mock()
        mock_site.name = 'PAS Test Site'
        mock_site.domain = 'test.pas.gov.ph'
        mock_get_site.return_value = mock_site
        
        # Mock send_mail to succeed
        mock_send_mail.return_value = True
        
        result = PasswordResetService._send_reset_email(self.user)
        
        self.assertTrue(result)
        mock_send_mail.assert_called_once()
        
        # Check email content
        call_args = mock_send_mail.call_args
        self.assertIn('Reset your password', call_args[1]['subject'])
        self.assertEqual(call_args[1]['recipient_list'], [self.user.email])
        self.assertIn('reset', call_args[1]['message'].lower())
    
    def test_get_reset_statistics(self):
        """Test getting password reset statistics."""
        # Create some activity logs
        UserActivityLog.objects.create(
            user=self.user,
            action='password_reset',
            description='Password reset email sent'
        )
        UserActivityLog.objects.create(
            user=self.user,
            action='password_reset',
            description='Password reset completed successfully'
        )
        
        stats = PasswordResetService.get_reset_statistics()
        
        self.assertIn('total_resets_24h', stats)
        self.assertIn('unique_users_24h', stats)
        self.assertIn('successful_resets', stats)
        self.assertIn('reset_emails_sent', stats)
        
        self.assertEqual(stats['total_resets_24h'], 2)
        self.assertEqual(stats['unique_users_24h'], 1)
        self.assertEqual(stats['successful_resets'], 1)
        self.assertEqual(stats['reset_emails_sent'], 1)


class PasswordResetViewTestCase(TestCase):
    """Test password reset views."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='oldpassword123',
            first_name='Test',
            last_name='User',
            role='author',
            institution='Test University',
            is_active=True,
            email_verified=True
        )
        cache.clear()
    
    def tearDown(self):
        cache.clear()
    
    def test_password_reset_view_get(self):
        """Test GET request to password reset view."""
        url = reverse('users:password_reset')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Reset Your Password')
        self.assertContains(response, 'email')
    
    def test_password_reset_view_authenticated_user(self):
        """Test password reset view redirects authenticated users."""
        self.client.login(username='testuser', password='oldpassword123')
        
        url = reverse('users:password_reset')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('users:password_change'))
    
    @patch('apps.users.views.PasswordResetService.initiate_reset')
    def test_password_reset_view_post_success(self, mock_initiate_reset):
        """Test successful POST to password reset view."""
        mock_initiate_reset.return_value = (True, 'Reset email sent', self.user)
        
        url = reverse('users:password_reset')
        response = self.client.post(url, {'email': 'test@example.com'})
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('users:password_reset_done'))
        mock_initiate_reset.assert_called_once_with('test@example.com', request=response.wsgi_request)
    
    @patch('apps.users.views.PasswordResetService.initiate_reset')
    def test_password_reset_view_post_failure(self, mock_initiate_reset):
        """Test failed POST to password reset view."""
        mock_initiate_reset.return_value = (False, 'Rate limited', None)
        
        url = reverse('users:password_reset')
        response = self.client.post(url, {'email': 'test@example.com'})
        
        # Should still redirect to done page for security
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('users:password_reset_done'))
    
    def test_password_reset_done_view(self):
        """Test password reset done view."""
        url = reverse('users:password_reset_done')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Password Reset Email Sent')
        self.assertContains(response, 'check your inbox')
    
    @patch('apps.users.views.PasswordResetService.validate_token')
    def test_password_reset_confirm_view_valid_token(self, mock_validate_token):
        """Test password reset confirm view with valid token."""
        mock_validate_token.return_value = (True, self.user, 'Token is valid')
        
        url = reverse('users:password_reset_confirm', kwargs={'uidb64': 'test', 'token': 'test-token'})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Set New Password')
        self.assertContains(response, 'new_password1')
        self.assertContains(response, 'new_password2')
    
    @patch('apps.users.views.PasswordResetService.validate_token')
    def test_password_reset_confirm_view_invalid_token(self, mock_validate_token):
        """Test password reset confirm view with invalid token."""
        mock_validate_token.return_value = (False, None, 'Invalid token')
        
        url = reverse('users:password_reset_confirm', kwargs={'uidb64': 'test', 'token': 'invalid-token'})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid Reset Link')
        self.assertContains(response, 'Request New Reset Link')
    
    @patch('apps.users.views.PasswordResetService.validate_token')
    @patch('apps.users.views.PasswordResetService.complete_reset')
    def test_password_reset_confirm_view_post_success(self, mock_complete_reset, mock_validate_token):
        """Test successful POST to password reset confirm view."""
        mock_validate_token.return_value = (True, self.user, 'Token is valid')
        mock_complete_reset.return_value = (True, 'Password reset successfully')
        
        url = reverse('users:password_reset_confirm', kwargs={'uidb64': 'test', 'token': 'test-token'})
        response = self.client.post(url, {
            'new_password1': 'NewSecurePass123',
            'new_password2': 'NewSecurePass123'
        })
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('users:password_reset_complete'))
        mock_complete_reset.assert_called_once_with(self.user, 'NewSecurePass123', request=response.wsgi_request)
    
    def test_password_reset_complete_view(self):
        """Test password reset complete view."""
        url = reverse('users:password_reset_complete')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Password Reset Complete')
        self.assertContains(response, 'successfully reset')


class PasswordResetIntegrationTestCase(TestCase):
    """Integration tests for complete password reset workflow."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='oldpassword123',
            first_name='Test',
            last_name='User',
            role='author',
            institution='Test University',
            is_active=True,
            email_verified=True
        )
        cache.clear()
    
    def tearDown(self):
        cache.clear()
    
    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_full_password_reset_workflow(self):
        """Test complete password reset workflow from start to finish."""
        # Step 1: Request password reset
        reset_url = reverse('users:password_reset')
        response = self.client.post(reset_url, {'email': 'test@example.com'})
        
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        
        # Extract reset link from email
        email = mail.outbox[0]
        self.assertIn('test@example.com', email.to)
        self.assertIn('Reset your password', email.subject)
        
        # Find the reset URL in the email body
        reset_link_match = re.search(r'/users/reset/([^/]+)/([^/]+)/', email.body)
        self.assertIsNotNone(reset_link_match)
        
        uidb64, token = reset_link_match.groups()
        
        # Step 2: Visit reset confirmation page
        confirm_url = reverse('users:password_reset_confirm', kwargs={'uidb64': uidb64, 'token': token})
        response = self.client.get(confirm_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Set New Password')
        
        # Step 3: Submit new password
        response = self.client.post(confirm_url, {
            'new_password1': 'NewSecurePass123',
            'new_password2': 'NewSecurePass123'
        })
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('users:password_reset_complete'))
        
        # Step 4: Verify password was changed
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewSecurePass123'))
        self.assertFalse(self.user.check_password('oldpassword123'))
        
        # Step 5: Verify activity was logged
        activity_logs = UserActivityLog.objects.filter(
            user=self.user,
            action='password_reset'
        )
        self.assertTrue(activity_logs.exists())
        
        # Step 6: Verify confirmation email was sent
        self.assertEqual(len(mail.outbox), 2)
        confirmation_email = mail.outbox[1]
        self.assertIn('password has been changed', confirmation_email.subject.lower())
        
        # Step 7: Test login with new password
        login_successful = self.client.login(username='testuser', password='NewSecurePass123')
        self.assertTrue(login_successful)
    
    def test_expired_token_handling(self):
        """Test handling of expired password reset tokens."""
        # Create an old timestamp to simulate expired token
        old_user = User.objects.create_user(
            username='olduser',
            email='old@example.com',
            password='oldpass123'
        )
        
        # Create token and then make user password change to invalidate token
        token = default_token_generator.make_token(old_user)
        uidb64 = urlsafe_base64_encode(force_bytes(old_user.pk))
        
        # Change user password to invalidate token
        old_user.set_password('changed_password123')
        old_user.save()
        
        # Try to use expired token
        confirm_url = reverse('users:password_reset_confirm', kwargs={'uidb64': uidb64, 'token': token})
        response = self.client.get(confirm_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid Reset Link')
        self.assertContains(response, 'expired or is invalid')
    
    def test_token_reuse_prevention(self):
        """Test that password reset tokens can only be used once."""
        # Generate valid token
        token = default_token_generator.make_token(self.user)
        uidb64 = urlsafe_base64_encode(force_bytes(self.user.pk))
        
        confirm_url = reverse('users:password_reset_confirm', kwargs={'uidb64': uidb64, 'token': token})
        
        # First use - should succeed
        response = self.client.post(confirm_url, {
            'new_password1': 'FirstNewPass123',
            'new_password2': 'FirstNewPass123'
        })
        self.assertEqual(response.status_code, 302)
        
        # Second use - should fail (token invalidated by password change)
        response = self.client.get(confirm_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid Reset Link')


class PasswordResetSecurityTestCase(TestCase):
    """Security-focused tests for password reset functionality."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='oldpassword123',
            first_name='Test',
            last_name='User',
            role='author',
            institution='Test University',
            is_active=True,
            email_verified=True
        )
        cache.clear()
    
    def tearDown(self):
        cache.clear()
    
    def test_email_enumeration_protection(self):
        """Test that reset flow doesn't reveal if email exists."""
        reset_url = reverse('users:password_reset')
        
        # Test with existing email
        response1 = self.client.post(reset_url, {'email': 'test@example.com'})
        
        # Test with non-existent email
        response2 = self.client.post(reset_url, {'email': 'nonexistent@example.com'})
        
        # Both should redirect to done page
        self.assertEqual(response1.status_code, 302)
        self.assertEqual(response2.status_code, 302)
        
        # Both should redirect to same page
        self.assertEqual(response1.url, response2.url)
    
    def test_rate_limiting_protection(self):
        """Test rate limiting prevents abuse."""
        reset_url = reverse('users:password_reset')
        
        # Make requests up to the limit
        for i in range(PasswordResetService.RESET_ATTEMPT_LIMIT):
            response = self.client.post(reset_url, {'email': 'test@example.com'})
            self.assertEqual(response.status_code, 302)
        
        # Next request should be rate limited
        response = self.client.post(reset_url, {'email': 'test@example.com'})
        # Even when rate limited, we redirect to maintain security
        self.assertEqual(response.status_code, 302)
    
    def test_malformed_token_handling(self):
        """Test handling of malformed password reset tokens."""
        malformed_tokens = [
            ('invalid-uid', 'valid-token'),
            ('', 'valid-token'),
            ('valid-uid', ''),
            ('', ''),
            ('../../../etc/passwd', 'valid-token'),
            ('valid-uid', '<script>alert("xss")</script>'),
        ]
        
        for uidb64, token in malformed_tokens:
            confirm_url = reverse('users:password_reset_confirm', kwargs={'uidb64': uidb64, 'token': token})
            response = self.client.get(confirm_url)
            
            # Should handle gracefully without errors
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'Invalid Reset Link')
    
    def test_csrf_protection(self):
        """Test CSRF protection on password reset forms."""
        reset_url = reverse('users:password_reset')
        
        # Post without CSRF token
        response = self.client.post(reset_url, {'email': 'test@example.com'})
        self.assertEqual(response.status_code, 403)  # CSRF protection should kick in
    
    def test_concurrent_reset_attempts(self):
        """Test handling of concurrent password reset attempts."""
        # This test would be more complex in a real scenario with actual concurrency
        # For now, we test that multiple valid tokens for the same user behave correctly
        
        # Generate two tokens
        token1 = default_token_generator.make_token(self.user)
        token2 = default_token_generator.make_token(self.user)
        uidb64 = urlsafe_base64_encode(force_bytes(self.user.pk))
        
        # Both should initially be valid
        valid1, _, _ = PasswordResetService.validate_token(uidb64, token1)
        valid2, _, _ = PasswordResetService.validate_token(uidb64, token2)
        
        self.assertTrue(valid1)
        self.assertTrue(valid2)
        
        # Use first token to reset password
        success, _ = PasswordResetService.complete_reset(self.user, 'NewPassword123')
        self.assertTrue(success)
        
        # Both tokens should now be invalid due to password change
        valid1, _, _ = PasswordResetService.validate_token(uidb64, token1)
        valid2, _, _ = PasswordResetService.validate_token(uidb64, token2)
        
        self.assertFalse(valid1)
        self.assertFalse(valid2)