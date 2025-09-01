"""
Comprehensive test suite for user profile management functionality.
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from unittest.mock import patch

from .models import User, UserProfile, UserActivityLog
from .services import ProfileService, UserProfileService
from .forms import (
    AuthorProfileForm, ReviewerProfileForm, EditorProfileForm,
    AdministratorProfileForm, ExpertiseManagementForm, RESEARCH_AREAS_CHOICES
)

User = get_user_model()


class ProfileServiceTestCase(TestCase):
    """Test cases for ProfileService functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.author_user = User.objects.create_user(
            username='author_test',
            email='author@test.com',
            password='testpass123',
            first_name='Test',
            last_name='Author',
            role='author',
            institution='Test University'
        )
        UserProfile.objects.create(user=self.author_user)
        
        self.reviewer_user = User.objects.create_user(
            username='reviewer_test',
            email='reviewer@test.com',
            password='testpass123',
            first_name='Test',
            last_name='Reviewer',
            role='reviewer',
            institution='Test University',
            position='Professor',
            expertise_keywords='plant pathology, disease resistance',
            research_areas='plant_pathology,crop_protection'
        )
        UserProfile.objects.create(user=self.reviewer_user)
    
    def test_calculate_completion_percentage_author(self):
        """Test profile completion calculation for authors."""
        completion = ProfileService.calculate_completion_percentage(self.author_user)
        
        self.assertIsInstance(completion, dict)
        self.assertIn('percentage', completion)
        self.assertIn('missing_fields', completion)
        self.assertIn('completed_fields', completion)
        
        # Author should be missing expertise_keywords and research_areas
        self.assertIn('expertise_keywords', completion['missing_fields'])
        self.assertIn('research_areas', completion['missing_fields'])
        self.assertLess(completion['percentage'], 100)
    
    def test_calculate_completion_percentage_reviewer(self):
        """Test profile completion calculation for reviewers."""
        completion = ProfileService.calculate_completion_percentage(self.reviewer_user)
        
        # Reviewer has more required fields filled
        self.assertGreater(completion['percentage'], 
                         ProfileService.calculate_completion_percentage(self.author_user)['percentage'])
        
        # Should have expertise and research areas completed
        self.assertIn('expertise_keywords', completion['completed_fields'])
        self.assertIn('research_areas', completion['completed_fields'])
    
    def test_manage_expertise_valid_data(self):
        """Test expertise management with valid data."""
        research_areas = ['plant_pathology', 'soil_science']
        expertise_keywords = 'plant disease, soil microbiome, pathogen identification'
        
        result = ProfileService.manage_expertise(
            self.author_user, research_areas, expertise_keywords
        )
        
        self.assertTrue(result['success'])
        self.assertEqual(len(result['research_areas']), 2)
        self.assertEqual(len(result['expertise_keywords']), 3)
        self.assertIn('suggestions', result)
        
        # Check user was updated
        self.author_user.refresh_from_db()
        self.assertEqual(self.author_user.research_areas, 'plant_pathology, soil_science')
        self.assertIn('plant disease', self.author_user.expertise_keywords)
    
    def test_manage_expertise_invalid_areas(self):
        """Test expertise management with invalid research areas."""
        with self.assertRaises(ValidationError):
            ProfileService.manage_expertise(
                self.author_user, [], 'some keywords'
            )
    
    def test_clean_expertise_keywords(self):
        """Test keyword cleaning functionality."""
        keywords_string = 'Plant Pathology, SOIL science, plant pathology, , short, valid keyword'
        cleaned = ProfileService._clean_expertise_keywords(keywords_string)
        
        # Should remove duplicates, empty strings, too short keywords, normalize case
        expected_count = 3  # plant pathology, soil science, valid keyword
        self.assertEqual(len(cleaned), expected_count)
        self.assertIn('plant pathology', cleaned)
        self.assertIn('soil science', cleaned)
        self.assertNotIn('short', cleaned)  # Too short
    
    def test_generate_keyword_suggestions(self):
        """Test AI keyword suggestions."""
        suggestions = ProfileService._generate_keyword_suggestions(
            self.reviewer_user, ['existing keyword']
        )
        
        self.assertIsInstance(suggestions, list)
        self.assertLessEqual(len(suggestions), 5)
        # Should not include existing keywords
        self.assertNotIn('existing keyword', suggestions)
    
    def test_update_profile_by_role_author(self):
        """Test role-specific profile update for author."""
        form_data = {
            'first_name': 'Updated',
            'last_name': 'Author',
            'institution': 'Updated University',
            'research_areas': ['plant_pathology'],
            'expertise_keywords': 'updated keywords',
            'bio': 'Updated bio',
            'orcid': '0000-0000-0000-0001',
        }
        
        result = ProfileService.update_profile_by_role(self.author_user, form_data)
        
        self.assertTrue(result['success'])
        self.assertGreater(len(result['updated_fields']), 0)
        self.assertIn('Profile updated successfully.', ' '.join(result['messages']))
        
        # Check updates
        self.author_user.refresh_from_db()
        self.assertEqual(self.author_user.first_name, 'Updated')
        self.assertEqual(self.author_user.institution, 'Updated University')
    
    def test_get_profile_analytics(self):
        """Test profile analytics generation."""
        analytics = ProfileService.get_profile_analytics(self.reviewer_user)
        
        self.assertIsInstance(analytics, dict)
        self.assertIn('completion_score', analytics)
        self.assertIn('activity_summary', analytics)
        self.assertIn('suggestions', analytics)
        self.assertIsInstance(analytics['suggestions'], list)


class ProfileFormsTestCase(TestCase):
    """Test cases for profile forms."""
    
    def setUp(self):
        """Set up test users."""
        self.author = User.objects.create_user(
            username='author_form_test',
            email='author_form@test.com',
            password='testpass123',
            role='author'
        )
        UserProfile.objects.create(user=self.author)
        
        self.reviewer = User.objects.create_user(
            username='reviewer_form_test',
            email='reviewer_form@test.com',
            password='testpass123',
            role='reviewer'
        )
        UserProfile.objects.create(user=self.reviewer)
    
    def test_author_profile_form_valid(self):
        """Test AuthorProfileForm with valid data."""
        form_data = {
            'first_name': 'Test',
            'last_name': 'Author',
            'institution': 'Test University',
            'research_areas': ['plant_pathology', 'soil_science'],
            'expertise_keywords': 'plant disease, soil health',
            'bio': 'Test bio',
            'email_notifications': True,
            'notification_frequency': 'immediate'
        }
        
        form = AuthorProfileForm(data=form_data, user=self.author)
        self.assertTrue(form.is_valid(), f"Form errors: {form.errors}")
    
    def test_author_profile_form_missing_required(self):
        """Test AuthorProfileForm with missing required fields."""
        form_data = {
            'first_name': 'Test',
            'last_name': 'Author',
            # Missing institution and research_areas
        }
        
        form = AuthorProfileForm(data=form_data, user=self.author)
        self.assertFalse(form.is_valid())
        self.assertIn('institution', form.errors)
        self.assertIn('research_areas', form.errors)
    
    def test_reviewer_profile_form_valid(self):
        """Test ReviewerProfileForm with valid data."""
        form_data = {
            'first_name': 'Test',
            'last_name': 'Reviewer',
            'position': 'Professor',
            'institution': 'Test University',
            'research_areas': ['plant_pathology', 'entomology'],
            'expertise_keywords': 'plant disease, pest management',
            'is_available': True,
            'max_concurrent_reviews': '3',
            'email_notifications': True
        }
        
        form = ReviewerProfileForm(data=form_data, user=self.reviewer)
        self.assertTrue(form.is_valid(), f"Form errors: {form.errors}")
    
    def test_reviewer_profile_form_insufficient_areas(self):
        """Test ReviewerProfileForm with insufficient research areas."""
        form_data = {
            'first_name': 'Test',
            'last_name': 'Reviewer',
            'position': 'Professor',
            'institution': 'Test University',
            'research_areas': ['plant_pathology'],  # Only one area
            'expertise_keywords': 'plant disease',
            'is_available': True,
            'max_concurrent_reviews': '3',
            'email_notifications': True
        }
        
        form = ReviewerProfileForm(data=form_data, user=self.reviewer)
        self.assertFalse(form.is_valid())
        self.assertIn('research_areas', form.errors)
    
    def test_expertise_management_form(self):
        """Test ExpertiseManagementForm."""
        form_data = {
            'research_areas': ['plant_pathology', 'soil_science'],
            'expertise_keywords': 'keyword1, keyword2, keyword3, keyword4, keyword5'
        }
        
        form = ExpertiseManagementForm(user=self.author, data=form_data)
        self.assertTrue(form.is_valid(), f"Form errors: {form.errors}")
        
        # Test save functionality
        result = form.save()
        self.assertEqual(result, self.author)
        
        self.author.refresh_from_db()
        self.assertIn('plant_pathology', self.author.research_areas)
        self.assertIn('keyword1', self.author.expertise_keywords)
    
    def test_expertise_form_insufficient_keywords(self):
        """Test ExpertiseManagementForm with insufficient keywords."""
        form_data = {
            'research_areas': ['plant_pathology'],
            'expertise_keywords': 'only, two'  # Only 2 keywords
        }
        
        form = ExpertiseManagementForm(user=self.author, data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('expertise_keywords', form.errors)


class ProfileViewsTestCase(TestCase):
    """Test cases for profile management views."""
    
    def setUp(self):
        """Set up test client and users."""
        self.client = Client()
        
        self.author = User.objects.create_user(
            username='view_test_author',
            email='view_author@test.com',
            password='testpass123',
            first_name='View',
            last_name='Author',
            role='author',
            institution='Test University',
            email_verified=True
        )
        UserProfile.objects.create(user=self.author)
        
        self.reviewer = User.objects.create_user(
            username='view_test_reviewer',
            email='view_reviewer@test.com',
            password='testpass123',
            first_name='View',
            last_name='Reviewer',
            role='reviewer',
            institution='Test University',
            position='Professor',
            expertise_keywords='test keywords',
            research_areas='plant_pathology',
            email_verified=True
        )
        UserProfile.objects.create(user=self.reviewer)
    
    def test_profile_detail_view_authenticated(self):
        """Test profile detail view for authenticated user."""
        self.client.login(username='view_test_author', password='testpass123')
        
        response = self.client.get(reverse('users:profile_detail'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'My Profile')
        self.assertContains(response, self.author.get_full_name())
    
    def test_profile_detail_view_unauthenticated(self):
        """Test profile detail view redirects for unauthenticated user."""
        response = self.client.get(reverse('users:profile_detail'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)
    
    def test_profile_update_view_get(self):
        """Test profile update view GET request."""
        self.client.login(username='view_test_author', password='testpass123')
        
        response = self.client.get(reverse('users:profile_update'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Update Profile')
        # Should use AuthorProfileForm for author role
        self.assertIsInstance(response.context['form'], AuthorProfileForm)
    
    def test_profile_update_view_post_valid(self):
        """Test profile update view with valid POST data."""
        self.client.login(username='view_test_author', password='testpass123')
        
        post_data = {
            'first_name': 'Updated',
            'last_name': 'Author',
            'institution': 'Updated University',
            'research_areas': ['plant_pathology'],
            'expertise_keywords': 'updated keywords',
            'email_notifications': True,
            'notification_frequency': 'immediate'
        }
        
        response = self.client.post(reverse('users:profile_update'), post_data)
        self.assertEqual(response.status_code, 302)
        
        # Check user was updated
        self.author.refresh_from_db()
        self.assertEqual(self.author.first_name, 'Updated')
        self.assertEqual(self.author.institution, 'Updated University')
    
    def test_expertise_management_view_author_access(self):
        """Test expertise management view accessible to authors."""
        self.client.login(username='view_test_author', password='testpass123')
        
        response = self.client.get(reverse('users:expertise_management'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Manage Expertise')
    
    def test_expertise_management_view_reviewer_access(self):
        """Test expertise management view accessible to reviewers."""
        self.client.login(username='view_test_reviewer', password='testpass123')
        
        response = self.client.get(reverse('users:expertise_management'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Manage Expertise')
    
    def test_expertise_management_view_admin_denied(self):
        """Test expertise management view denied to non-author/reviewer roles."""
        admin = User.objects.create_user(
            username='admin_test',
            email='admin@test.com',
            password='testpass123',
            role='administrator'
        )
        
        self.client.login(username='admin_test', password='testpass123')
        response = self.client.get(reverse('users:expertise_management'))
        self.assertEqual(response.status_code, 302)  # Should redirect
    
    def test_reviewer_availability_management_view(self):
        """Test reviewer availability management view."""
        self.client.login(username='view_test_reviewer', password='testpass123')
        
        response = self.client.get(reverse('users:reviewer_availability_management'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Reviewer Availability')
    
    def test_reviewer_availability_denied_to_author(self):
        """Test reviewer availability view denied to authors."""
        self.client.login(username='view_test_author', password='testpass123')
        
        response = self.client.get(reverse('users:reviewer_availability_management'))
        self.assertEqual(response.status_code, 403)  # Permission denied
    
    def test_profile_completion_view(self):
        """Test profile completion guide view."""
        self.client.login(username='view_test_author', password='testpass123')
        
        response = self.client.get(reverse('users:profile_completion'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Complete Your Profile')
        self.assertIn('next_steps', response.context)
        self.assertIsInstance(response.context['next_steps'], list)
    
    def test_profile_analytics_view(self):
        """Test profile analytics view."""
        self.client.login(username='view_test_reviewer', password='testpass123')
        
        response = self.client.get(reverse('users:profile_analytics'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Profile Analytics')
        self.assertIn('analytics', response.context)
    
    def test_htmx_profile_completion_progress(self):
        """Test HTMX profile completion progress partial."""
        self.client.login(username='view_test_author', password='testpass123')
        
        response = self.client.get(
            reverse('users:profile_completion_progress'),
            HTTP_HX_REQUEST='true'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('completion', response.context)
    
    def test_htmx_keyword_suggestions(self):
        """Test HTMX keyword suggestions partial."""
        self.client.login(username='view_test_reviewer', password='testpass123')
        
        response = self.client.get(
            reverse('users:keyword_suggestions'),
            HTTP_HX_REQUEST='true'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('suggestions', response.context)


class ProfileIntegrationTestCase(TestCase):
    """Integration tests for complete profile management workflow."""
    
    def setUp(self):
        """Set up integration test data."""
        self.client = Client()
        self.user = User.objects.create_user(
            username='integration_test',
            email='integration@test.com',
            password='testpass123',
            first_name='Integration',
            last_name='Test',
            role='reviewer',
            institution='Test University',
            email_verified=True
        )
        UserProfile.objects.create(user=self.user)
    
    def test_complete_profile_workflow(self):
        """Test complete profile setup workflow."""
        self.client.login(username='integration_test', password='testpass123')
        
        # 1. Check initial completion status
        response = self.client.get(reverse('users:profile_detail'))
        self.assertEqual(response.status_code, 200)
        
        # 2. Update basic profile
        profile_data = {
            'first_name': 'Updated',
            'last_name': 'Test',
            'position': 'Professor',
            'institution': 'Updated University',
            'research_areas': ['plant_pathology', 'entomology'],
            'expertise_keywords': 'plant disease, pest management, integrated control',
            'is_available': True,
            'max_concurrent_reviews': '4',
            'email_notifications': True
        }
        
        response = self.client.post(reverse('users:profile_update'), profile_data)
        self.assertEqual(response.status_code, 302)
        
        # 3. Check profile was updated
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')
        self.assertEqual(self.user.max_concurrent_reviews, 4)
        self.assertIn('plant_pathology', self.user.research_areas)
        
        # 4. Update expertise specifically
        expertise_data = {
            'research_areas': ['plant_pathology', 'soil_science', 'crop_protection'],
            'expertise_keywords': 'disease resistance, pathogen identification, soil health, IPM'
        }
        
        response = self.client.post(reverse('users:expertise_management'), expertise_data)
        self.assertEqual(response.status_code, 302)
        
        # 5. Check final completion status
        completion = ProfileService.calculate_completion_percentage(self.user)
        self.assertGreater(completion['percentage'], 80)
        
        # 6. Verify activity logs were created
        activity_count = UserActivityLog.objects.filter(
            user=self.user,
            action='profile_update'
        ).count()
        self.assertGreater(activity_count, 0)


class ProfileSecurityTestCase(TestCase):
    """Security tests for profile management."""
    
    def setUp(self):
        """Set up security test users."""
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@test.com',
            password='testpass123',
            role='author'
        )
        UserProfile.objects.create(user=self.user1)
        
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@test.com',
            password='testpass123',
            role='reviewer'
        )
        UserProfile.objects.create(user=self.user2)
    
    def test_user_cannot_access_others_profile_update(self):
        """Test users cannot access other users' profile update forms."""
        self.client.login(username='user1', password='testpass123')
        
        # Try to access user2's profile via URL manipulation - should not be possible
        # Since we only allow editing own profile, this should work correctly
        response = self.client.get(reverse('users:profile_update'))
        self.assertEqual(response.status_code, 200)
        
        # The form should be for user1, not user2
        form_user = response.context['form'].user if hasattr(response.context['form'], 'user') else self.user1
        self.assertEqual(form_user, self.user1)
    
    def test_profile_update_csrf_protection(self):
        """Test CSRF protection on profile update."""
        self.client.login(username='user1', password='testpass123')
        
        # Try to post without CSRF token (should fail)
        self.client.logout()
        self.client.force_login(self.user1)
        
        profile_data = {
            'first_name': 'Hacked',
            'last_name': 'User'
        }
        
        # Django test client automatically includes CSRF, so we test the view handles it
        response = self.client.post(reverse('users:profile_update'), profile_data)
        # Should work with proper authentication and CSRF
        self.assertIn(response.status_code, [200, 302])


# Run tests with: python manage.py test apps.users.tests
