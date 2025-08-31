"""
Tests for user registration functionality.
"""

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core import mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from unittest.mock import patch, MagicMock

from apps.users.models import UserProfile, UserActivityLog
from apps.users.forms import UserRegistrationForm
from apps.users.services import UserRegistrationService

User = get_user_model()


class UserRegistrationFormTest(TestCase):
    """Test user registration form."""
    
    def setUp(self):
        self.form_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password1': 'testpass123',
            'password2': 'testpass123',
            'role': 'author',
            'institution': 'Test University',
            'department': 'Computer Science',
            'position': 'Student',
            'terms_accepted': True,
        }
    
    def test_form_valid_with_minimal_data(self):
        """Test form is valid with minimal required data."""
        minimal_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password1': 'testpass123',
            'password2': 'testpass123',
            'role': 'author',
            'institution': 'Test University',
            'terms_accepted': True,
        }
        form = UserRegistrationForm(data=minimal_data)
        self.assertTrue(form.is_valid(), f"Form errors: {form.errors}")
    
    def test_form_valid_with_full_data(self):
        """Test form is valid with all data."""
        form = UserRegistrationForm(data=self.form_data)
        self.assertTrue(form.is_valid(), f"Form errors: {form.errors}")
    
    def test_form_requires_terms_acceptance(self):
        """Test form requires terms acceptance."""
        data = self.form_data.copy()
        data['terms_accepted'] = False
        form = UserRegistrationForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('terms_accepted', form.errors)
    
    def test_form_validates_email_uniqueness(self):
        """Test form validates email uniqueness."""
        # Create existing user
        User.objects.create_user(
            username='existing',
            email='test@example.com',
            password='testpass123'
        )
        
        form = UserRegistrationForm(data=self.form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)
    
    def test_form_validates_username_uniqueness(self):
        """Test form validates username uniqueness."""
        # Create existing user
        User.objects.create_user(
            username='testuser',
            email='other@example.com',
            password='testpass123'
        )
        
        form = UserRegistrationForm(data=self.form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('username', form.errors)
    
    def test_form_validates_password_confirmation(self):
        """Test form validates password confirmation."""
        data = self.form_data.copy()
        data['password2'] = 'differentpassword'
        form = UserRegistrationForm(data=data)
        self.assertFalse(form.is_valid())
    
    def test_form_requires_expertise_for_authors(self):
        """Test form requires expertise keywords for authors."""
        data = self.form_data.copy()
        data['role'] = 'author'
        data['expertise_keywords'] = ''
        form = UserRegistrationForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('expertise_keywords', form.errors)
    
    def test_form_requires_research_areas_for_reviewers(self):
        """Test form requires research areas for reviewers."""
        data = self.form_data.copy()
        data['role'] = 'reviewer'
        data['expertise_keywords'] = 'plant biology, soil science'
        data['research_areas'] = ''
        form = UserRegistrationForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('research_areas', form.errors)
    
    def test_form_saves_user_correctly(self):
        """Test form saves user with correct data."""
        data = self.form_data.copy()
        data['role'] = 'reviewer'
        data['expertise_keywords'] = 'plant biology, soil science'
        data['research_areas'] = 'Agricultural biotechnology and plant breeding'
        data['max_concurrent_reviews'] = 2
        
        form = UserRegistrationForm(data=data)
        self.assertTrue(form.is_valid())
        
        user = form.save()
        
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.role, 'reviewer')
        self.assertEqual(user.institution, 'Test University')
        self.assertEqual(user.max_concurrent_reviews, 2)
        self.assertTrue(hasattr(user, 'profile'))


class UserRegistrationViewTest(TestCase):
    """Test user registration view."""
    
    def setUp(self):
        self.client = Client()
        self.register_url = reverse('users:register')
        self.form_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password1': 'testpass123',
            'password2': 'testpass123',
            'role': 'author',
            'institution': 'Test University',
            'expertise_keywords': 'plant biology',
            'terms_accepted': True,
        }
    
    def test_registration_view_get(self):
        """Test GET request to registration view."""
        response = self.client.get(self.register_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Register for PAS Workflow System')
        self.assertIsInstance(response.context['form'], UserRegistrationForm)
    
    def test_registration_view_post_success(self):
        """Test successful POST request to registration view."""
        with patch('apps.users.services.UserRegistrationService.register_user') as mock_register:
            mock_user = MagicMock()
            mock_user.email = 'test@example.com'
            mock_register.return_value = mock_user
            
            response = self.client.post(self.register_url, self.form_data)
            
            self.assertEqual(response.status_code, 302)
            self.assertRedirects(response, reverse('users:registration_success'))
            mock_register.assert_called_once()
    
    def test_registration_view_post_invalid_form(self):
        """Test POST request with invalid form data."""
        invalid_data = self.form_data.copy()
        invalid_data['email'] = 'invalid-email'
        
        response = self.client.post(self.register_url, invalid_data)
        
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response, 'form', 'email', 'Enter a valid email address.')
    
    def test_registration_redirects_authenticated_users(self):
        """Test that authenticated users are redirected."""
        user = User.objects.create_user(
            username='existing',
            email='existing@example.com',
            password='testpass123'
        )
        self.client.force_login(user)
        
        response = self.client.get(self.register_url)
        self.assertEqual(response.status_code, 302)
    
    def test_registration_htmx_request(self):
        """Test HTMX request handling."""
        with patch('apps.users.services.UserRegistrationService.register_user') as mock_register:
            mock_user = MagicMock()
            mock_user.email = 'test@example.com'
            mock_register.return_value = mock_user
            
            response = self.client.post(
                self.register_url, 
                self.form_data,
                HTTP_HX_REQUEST='true'
            )
            
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'application/json')


class UserRegistrationServiceTest(TestCase):
    """Test user registration service."""
    
    def setUp(self):
        self.form_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password1': 'testpass123',
            'role': 'author',
            'institution': 'Test University',
            'expertise_keywords': 'plant biology',
        }
    
    @patch('apps.users.services.UserRegistrationService.send_verification_email')
    def test_register_user_success(self, mock_send_email):
        """Test successful user registration."""
        user = UserRegistrationService.register_user(self.form_data)
        
        # Check user was created correctly
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.role, 'author')
        self.assertFalse(user.email_verified)
        self.assertTrue(user.is_active)
        
        # Check profile was created
        self.assertTrue(hasattr(user, 'profile'))
        self.assertIsInstance(user.profile, UserProfile)
        
        # Check verification email was sent
        mock_send_email.assert_called_once_with(user, None)
    
    @patch('apps.users.services.UserRegistrationService.send_verification_email')
    def test_register_reviewer_with_specific_fields(self, mock_send_email):
        """Test registering reviewer with role-specific fields."""
        data = self.form_data.copy()
        data.update({
            'role': 'reviewer',
            'research_areas': 'Plant breeding and genetics',
            'max_concurrent_reviews': 5,
        })
        
        user = UserRegistrationService.register_user(data)
        
        self.assertEqual(user.role, 'reviewer')
        self.assertEqual(user.max_concurrent_reviews, 5)
        self.assertEqual(user.research_areas, 'Plant breeding and genetics')
        self.assertTrue(user.is_available)
    
    def test_send_verification_email(self):
        """Test sending verification email."""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Mock request object
        request = MagicMock()
        request.build_absolute_uri.return_value = 'http://testserver/verify/...'
        
        UserRegistrationService.send_verification_email(user, request)
        
        # Check email was sent
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ['test@example.com'])
        self.assertIn('Verify your email', email.subject)
    
    def test_verify_email_success(self):
        """Test successful email verification."""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Generate verification token
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        success, verified_user, message = UserRegistrationService.verify_email(uid, token)
        
        self.assertTrue(success)
        self.assertEqual(verified_user, user)
        self.assertIn('successfully', message.lower())
        
        # Refresh from database
        user.refresh_from_db()
        self.assertTrue(user.email_verified)
    
    def test_verify_email_invalid_token(self):
        """Test email verification with invalid token."""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        invalid_token = 'invalid-token'
        
        success, verified_user, message = UserRegistrationService.verify_email(uid, invalid_token)
        
        self.assertFalse(success)
        self.assertEqual(verified_user, user)
        self.assertIn('invalid', message.lower())
    
    def test_verify_email_already_verified(self):
        """Test email verification for already verified user."""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            email_verified=True
        )
        
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        success, verified_user, message = UserRegistrationService.verify_email(uid, token)
        
        self.assertFalse(success)
        self.assertEqual(verified_user, user)
        self.assertIn('already verified', message.lower())
    
    def test_resend_verification_email_success(self):
        """Test successful resend of verification email."""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        success, message = UserRegistrationService.resend_verification_email('test@example.com')
        
        self.assertTrue(success)
        self.assertIn('sent successfully', message)
        self.assertEqual(len(mail.outbox), 1)
    
    def test_resend_verification_email_already_verified(self):
        """Test resend verification for already verified user."""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            email_verified=True
        )
        
        success, message = UserRegistrationService.resend_verification_email('test@example.com')
        
        self.assertFalse(success)
        self.assertIn('already verified', message.lower())
        self.assertEqual(len(mail.outbox), 0)
    
    def test_resend_verification_email_nonexistent_user(self):
        """Test resend verification for non-existent user."""
        success, message = UserRegistrationService.resend_verification_email('nonexistent@example.com')
        
        self.assertFalse(success)
        self.assertIn('no account found', message.lower())


class EmailVerificationViewTest(TestCase):
    """Test email verification view."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.token = default_token_generator.make_token(self.user)
        self.uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        self.verify_url = reverse('users:email_verify', kwargs={
            'uidb64': self.uid,
            'token': self.token
        })
    
    def test_email_verification_success(self):
        """Test successful email verification."""
        response = self.client.get(self.verify_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Email Verified Successfully')
        
        # Check user is verified
        self.user.refresh_from_db()
        self.assertTrue(self.user.email_verified)
    
    def test_email_verification_invalid_link(self):
        """Test invalid verification link."""
        invalid_url = reverse('users:email_verify', kwargs={
            'uidb64': 'invalid',
            'token': 'invalid'
        })
        
        response = self.client.get(invalid_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Verification Failed')


class ResendVerificationViewTest(TestCase):
    """Test resend verification view."""
    
    def setUp(self):
        self.client = Client()
        self.resend_url = reverse('users:resend_verification')
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_resend_verification_get(self):
        """Test GET request to resend verification view."""
        response = self.client.get(self.resend_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Resend Email Verification')
    
    def test_resend_verification_post_success(self):
        """Test successful POST to resend verification."""
        response = self.client.post(self.resend_url, {
            'email': 'test@example.com'
        })
        
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)


class ActivityLoggingTest(TestCase):
    """Test activity logging during registration."""
    
    def setUp(self):
        self.form_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password1': 'testpass123',
            'role': 'author',
            'institution': 'Test University',
            'expertise_keywords': 'plant biology',
        }
    
    @patch('apps.users.services.UserRegistrationService.send_verification_email')
    def test_registration_activity_logged(self, mock_send_email):
        """Test that registration activity is logged."""
        # Mock request object
        request = MagicMock()
        request.META = {
            'HTTP_X_FORWARDED_FOR': '192.168.1.1',
            'HTTP_USER_AGENT': 'Mozilla/5.0 Test Browser'
        }
        
        user = UserRegistrationService.register_user(self.form_data, request)
        
        # Check activity log was created
        logs = UserActivityLog.objects.filter(user=user, action='register')
        self.assertEqual(logs.count(), 1)
        
        log = logs.first()
        self.assertEqual(log.ip_address, '192.168.1.1')
        self.assertIn('author', log.description)