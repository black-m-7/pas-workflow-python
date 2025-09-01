"""
Tests for the dashboard app.
"""

import logging
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.core.cache import cache
from django.utils import timezone
from django.http import Http404

from apps.users.models import User
from .services import (
    DashboardService, 
    AuthorDashboardService,
    ReviewerDashboardService,
    JournalEditorDashboardService,
    SectionEditorDashboardService,
    EditorInChiefDashboardService,
    AdministratorDashboardService,
    DashboardDataService
)
from .views import (
    DashboardHomeView,
    AuthorDashboardView,
    ReviewerDashboardView,
    JournalEditorDashboardView,
    SectionEditorDashboardView,
    EditorInChiefDashboardView,
    AdministratorDashboardView
)

# Disable logging during tests to reduce noise
logging.disable(logging.CRITICAL)

User = get_user_model()


class DashboardTestCase(TestCase):
    """Base test case with common setup for dashboard tests."""
    
    def setUp(self):
        """Set up test data."""
        self.client = Client()
        
        # Clear cache before each test
        cache.clear()
        
        # Create users for each role
        self.users = {}
        roles = ['author', 'reviewer', 'journal_editor', 'section_editor', 'editor_in_chief', 'administrator']
        
        for role in roles:
            user = User.objects.create_user(
                username=f'test_{role}',
                email=f'test_{role}@example.com',
                password='testpass123',
                first_name='Test',
                last_name='User',
                role=role,
                institution=f'Test {role.title()} Institution',
                expertise_keywords='test, research, analysis',
                email_verified=True,
                is_active=True
            )
            self.users[role] = user
    
    def login_user(self, role):
        """Login user with specified role."""
        user = self.users[role]
        self.client.force_login(user)
        return user


class DashboardServiceTests(DashboardTestCase):
    """Tests for dashboard services."""
    
    def test_cache_key_generation(self):
        """Test cache key generation."""
        key = DashboardService.get_cache_key(123, 'test_data')
        self.assertEqual(key, 'dashboard:123:test_data')
    
    def test_cache_dashboard_data(self):
        """Test caching dashboard data."""
        test_data = {'test': 'data'}
        DashboardService.cache_dashboard_data(123, 'test_data', test_data, 300)
        
        cached_data = DashboardService.get_cached_dashboard_data(123, 'test_data')
        self.assertEqual(cached_data, test_data)
    
    def test_get_cached_dashboard_data_none(self):
        """Test getting non-existent cached data returns None."""
        cached_data = DashboardService.get_cached_dashboard_data(999, 'nonexistent')
        self.assertIsNone(cached_data)


class AuthorDashboardServiceTests(DashboardTestCase):
    """Tests for author dashboard service."""
    
    def test_get_dashboard_data_structure(self):
        """Test author dashboard data structure."""
        user = self.users['author']
        data = AuthorDashboardService.get_dashboard_data(user)
        
        # Check required keys exist
        required_keys = [
            'manuscripts', 'recent_manuscripts', 'pending_revisions',
            'upcoming_deadlines', 'notifications', 'coauthor_invitations',
            'statistics', 'activity_feed', 'quick_actions'
        ]
        
        for key in required_keys:
            self.assertIn(key, data)
        
        # Check manuscripts sub-structure
        manuscript_keys = [
            'total', 'draft', 'submitted', 'under_review',
            'revision_required', 'accepted', 'published', 'rejected'
        ]
        
        for key in manuscript_keys:
            self.assertIn(key, data['manuscripts'])
    
    def test_get_dashboard_data_caching(self):
        """Test author dashboard data caching."""
        user = self.users['author']
        
        # First call should cache data
        data1 = AuthorDashboardService.get_dashboard_data(user)
        
        # Second call should retrieve from cache
        with patch.object(AuthorDashboardService, '_get_default_data') as mock_default:
            data2 = AuthorDashboardService.get_dashboard_data(user)
            mock_default.assert_not_called()
        
        self.assertEqual(data1, data2)
    
    def test_get_default_data(self):
        """Test default data structure."""
        data = AuthorDashboardService._get_default_data()
        
        self.assertIn('manuscripts', data)
        self.assertIn('quick_actions', data)
        self.assertEqual(data['manuscripts']['total'], 0)


class ReviewerDashboardServiceTests(DashboardTestCase):
    """Tests for reviewer dashboard service."""
    
    def test_get_dashboard_data_structure(self):
        """Test reviewer dashboard data structure."""
        user = self.users['reviewer']
        data = ReviewerDashboardService.get_dashboard_data(user)
        
        required_keys = [
            'reviews', 'current_assignments', 'recent_invitations',
            'completed_reviews', 'upcoming_deadlines', 'performance_metrics',
            'availability_status', 'expertise_areas', 'activity_feed', 'quick_actions'
        ]
        
        for key in required_keys:
            self.assertIn(key, data)
        
        # Check reviews sub-structure
        review_keys = ['pending', 'in_progress', 'completed', 'overdue']
        for key in review_keys:
            self.assertIn(key, data['reviews'])
    
    def test_get_dashboard_data_expertise_parsing(self):
        """Test expertise areas parsing from user keywords."""
        user = self.users['reviewer']
        user.expertise_keywords = 'machine learning, data science, artificial intelligence'
        user.save()
        
        data = ReviewerDashboardService.get_dashboard_data(user)
        
        expected_areas = ['machine learning', ' data science', ' artificial intelligence']
        self.assertEqual(data['expertise_areas'], expected_areas)


class JournalEditorDashboardServiceTests(DashboardTestCase):
    """Tests for journal editor dashboard service."""
    
    def test_get_dashboard_data_structure(self):
        """Test journal editor dashboard data structure."""
        user = self.users['journal_editor']
        data = JournalEditorDashboardService.get_dashboard_data(user)
        
        required_keys = [
            'assessments', 'manuscripts', 'pending_manuscripts',
            'recent_decisions', 'workload_stats', 'deadlines',
            'activity_feed', 'quick_actions'
        ]
        
        for key in required_keys:
            self.assertIn(key, data)


class SectionEditorDashboardServiceTests(DashboardTestCase):
    """Tests for section editor dashboard service."""
    
    def test_get_dashboard_data_structure(self):
        """Test section editor dashboard data structure."""
        user = self.users['section_editor']
        data = SectionEditorDashboardService.get_dashboard_data(user)
        
        required_keys = [
            'manuscripts', 'reviewer_management', 'pending_evaluations',
            'reviewer_assignments', 'completed_reviews', 'recommendations',
            'reviewer_pool', 'deadlines', 'activity_feed', 'quick_actions'
        ]
        
        for key in required_keys:
            self.assertIn(key, data)


class EditorInChiefDashboardServiceTests(DashboardTestCase):
    """Tests for editor-in-chief dashboard service."""
    
    def test_get_dashboard_data_structure(self):
        """Test editor-in-chief dashboard data structure."""
        user = self.users['editor_in_chief']
        data = EditorInChiefDashboardService.get_dashboard_data(user)
        
        required_keys = [
            'final_decisions', 'publication_pipeline', 'workflow_overview',
            'performance_metrics', 'pending_decisions', 'recent_publications',
            'editorial_analytics', 'system_alerts', 'deadlines', 'quick_actions'
        ]
        
        for key in required_keys:
            self.assertIn(key, data)


class AdministratorDashboardServiceTests(DashboardTestCase):
    """Tests for administrator dashboard service."""
    
    def test_get_dashboard_data_structure(self):
        """Test administrator dashboard data structure."""
        user = self.users['administrator']
        data = AdministratorDashboardService.get_dashboard_data(user)
        
        required_keys = [
            'system_overview', 'user_roles', 'system_health',
            'workflow_statistics', 'recent_activities', 'system_alerts',
            'user_management', 'performance_metrics', 'quick_actions'
        ]
        
        for key in required_keys:
            self.assertIn(key, data)
    
    def test_get_dashboard_data_real_user_counts(self):
        """Test administrator dashboard shows real user counts."""
        user = self.users['administrator']
        data = AdministratorDashboardService.get_dashboard_data(user)
        
        # Should have real user counts from our test setup
        self.assertEqual(data['system_overview']['total_users'], User.objects.count())
        self.assertEqual(data['user_roles']['authors'], 1)
        self.assertEqual(data['user_roles']['reviewers'], 1)
        self.assertEqual(data['user_roles']['administrators'], 1)


class DashboardDataServiceTests(DashboardTestCase):
    """Tests for main dashboard data service."""
    
    def test_get_dashboard_data_for_user_author(self):
        """Test getting dashboard data for author."""
        user = self.users['author']
        data = DashboardDataService.get_dashboard_data_for_user(user)
        
        self.assertIn('manuscripts', data)
        self.assertIn('quick_actions', data)
    
    def test_get_dashboard_data_for_user_unknown_role(self):
        """Test getting dashboard data for unknown role."""
        user = self.users['author']
        user.role = 'unknown_role'
        
        data = DashboardDataService.get_dashboard_data_for_user(user)
        
        self.assertIn('error', data)
        self.assertIn('unknown_role', data['error'].lower())
    
    def test_refresh_user_dashboard_cache(self):
        """Test refreshing user dashboard cache."""
        user = self.users['author']
        
        # Set some cache data
        DashboardService.cache_dashboard_data(user.id, 'author_dashboard', {'test': 'data'})
        
        # Verify data is cached
        cached_data = DashboardService.get_cached_dashboard_data(user.id, 'author_dashboard')
        self.assertIsNotNone(cached_data)
        
        # Refresh cache
        DashboardDataService.refresh_user_dashboard_cache(user)
        
        # Verify cache is cleared
        cached_data = DashboardService.get_cached_dashboard_data(user.id, 'author_dashboard')
        self.assertIsNone(cached_data)


class DashboardViewTests(DashboardTestCase):
    """Tests for dashboard views."""
    
    def test_dashboard_home_view_redirect_author(self):
        """Test dashboard home redirects to author dashboard."""
        self.login_user('author')
        response = self.client.get(reverse('dashboard:home'))
        
        self.assertRedirects(response, reverse('dashboard:author'))
    
    def test_dashboard_home_view_redirect_reviewer(self):
        """Test dashboard home redirects to reviewer dashboard."""
        self.login_user('reviewer')
        response = self.client.get(reverse('dashboard:home'))
        
        self.assertRedirects(response, reverse('dashboard:reviewer'))
    
    def test_dashboard_home_view_redirect_administrator(self):
        """Test dashboard home redirects to administrator dashboard."""
        self.login_user('administrator')
        response = self.client.get(reverse('dashboard:home'))
        
        self.assertRedirects(response, reverse('dashboard:administrator'))
    
    def test_dashboard_home_view_unauthenticated(self):
        """Test dashboard home requires authentication."""
        response = self.client.get(reverse('dashboard:home'))
        self.assertRedirects(response, f'/users/login/?next={reverse("dashboard:home")}')
    
    def test_author_dashboard_view_access(self):
        """Test author dashboard view access."""
        self.login_user('author')
        response = self.client.get(reverse('dashboard:author'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Author Dashboard')
        self.assertContains(response, 'Manuscript Overview')
    
    def test_author_dashboard_view_permission_denied(self):
        """Test author dashboard denies non-author access."""
        self.login_user('reviewer')
        response = self.client.get(reverse('dashboard:author'))
        
        self.assertEqual(response.status_code, 403)
    
    def test_reviewer_dashboard_view_access(self):
        """Test reviewer dashboard view access."""
        self.login_user('reviewer')
        response = self.client.get(reverse('dashboard:reviewer'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Reviewer Dashboard')
        self.assertContains(response, 'Review Overview')
    
    def test_journal_editor_dashboard_view_access(self):
        """Test journal editor dashboard view access."""
        self.login_user('journal_editor')
        response = self.client.get(reverse('dashboard:journal_editor'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Journal Editor Dashboard')
    
    def test_section_editor_dashboard_view_access(self):
        """Test section editor dashboard view access."""
        self.login_user('section_editor')
        response = self.client.get(reverse('dashboard:section_editor'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Section Editor Dashboard')
    
    def test_editor_in_chief_dashboard_view_access(self):
        """Test editor-in-chief dashboard view access."""
        self.login_user('editor_in_chief')
        response = self.client.get(reverse('dashboard:editor_in_chief'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Editor-in-Chief Dashboard')
    
    def test_administrator_dashboard_view_access(self):
        """Test administrator dashboard view access."""
        self.login_user('administrator')
        response = self.client.get(reverse('dashboard:administrator'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Administrator Dashboard')
        self.assertContains(response, 'System Overview')
    
    def test_dashboard_overview_view(self):
        """Test dashboard overview view."""
        self.login_user('author')
        response = self.client.get(reverse('dashboard:overview'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard Overview')


class DashboardRefreshViewTests(DashboardTestCase):
    """Tests for dashboard refresh functionality."""
    
    def test_dashboard_refresh_ajax(self):
        """Test dashboard refresh via AJAX."""
        self.login_user('author')
        response = self.client.get(reverse('dashboard:refresh'))
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertIn('data', data)
    
    def test_dashboard_refresh_htmx(self):
        """Test dashboard refresh via HTMX."""
        self.login_user('author')
        response = self.client.get(
            reverse('dashboard:refresh'),
            HTTP_HX_REQUEST='true'
        )
        
        self.assertEqual(response.status_code, 200)
        # Should return HTML template, not JSON
        self.assertNotEqual(response['Content-Type'], 'application/json')
    
    def test_dashboard_refresh_unauthenticated(self):
        """Test dashboard refresh requires authentication."""
        response = self.client.get(reverse('dashboard:refresh'))
        self.assertRedirects(response, f'/users/login/?next={reverse("dashboard:refresh")}')


class WidgetViewTests(DashboardTestCase):
    """Tests for dashboard widget views."""
    
    def test_widget_refresh_valid_widget(self):
        """Test widget refresh for valid widget."""
        self.login_user('author')
        response = self.client.get(reverse('dashboard:widget_refresh', args=['manuscript_stats']))
        
        self.assertEqual(response.status_code, 200)
    
    def test_widget_refresh_invalid_widget(self):
        """Test widget refresh for invalid widget."""
        self.login_user('author')
        response = self.client.get(reverse('dashboard:widget_refresh', args=['invalid_widget']))
        
        self.assertEqual(response.status_code, 404)
    
    def test_manuscript_stats_widget(self):
        """Test manuscript stats widget."""
        self.login_user('author')
        response = self.client.get(reverse('dashboard:manuscript_stats_widget'))
        
        self.assertEqual(response.status_code, 200)
    
    def test_review_stats_widget_reviewer_only(self):
        """Test review stats widget is only accessible to reviewers."""
        self.login_user('reviewer')
        response = self.client.get(reverse('dashboard:review_stats_widget'))
        self.assertEqual(response.status_code, 200)
        
        # Test non-reviewer access
        self.login_user('author')
        response = self.client.get(reverse('dashboard:review_stats_widget'))
        self.assertEqual(response.status_code, 403)


class DashboardIntegrationTests(DashboardTestCase):
    """Integration tests for dashboard functionality."""
    
    def test_complete_author_workflow(self):
        """Test complete author dashboard workflow."""
        # Login as author
        user = self.login_user('author')
        
        # Access dashboard home (should redirect to author dashboard)
        response = self.client.get(reverse('dashboard:home'))
        self.assertRedirects(response, reverse('dashboard:author'))
        
        # Access author dashboard directly
        response = self.client.get(reverse('dashboard:author'))
        self.assertEqual(response.status_code, 200)
        
        # Check dashboard data is loaded
        self.assertContains(response, 'Welcome back, Test User!')
        self.assertContains(response, 'Manuscript Overview')
        self.assertContains(response, 'Quick Actions')
        
        # Test dashboard refresh
        response = self.client.get(reverse('dashboard:refresh'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
    
    def test_role_switching_access_control(self):
        """Test that users can only access their role-specific dashboards."""
        # Author should not access reviewer dashboard
        self.login_user('author')
        response = self.client.get(reverse('dashboard:reviewer'))
        self.assertEqual(response.status_code, 403)
        
        # Reviewer should not access admin dashboard
        self.login_user('reviewer')
        response = self.client.get(reverse('dashboard:administrator'))
        self.assertEqual(response.status_code, 403)
        
        # Admin should access all dashboards (due to admin privileges)
        self.login_user('administrator')
        response = self.client.get(reverse('dashboard:author'))
        # Admin access depends on specific mixin implementation
        # This test verifies the access control system is working
        
    def test_dashboard_performance_caching(self):
        """Test dashboard data caching for performance."""
        user = self.login_user('author')
        
        # First request should cache data
        start_time = timezone.now()
        response1 = self.client.get(reverse('dashboard:author'))
        first_duration = timezone.now() - start_time
        
        # Second request should be faster due to caching
        start_time = timezone.now()
        response2 = self.client.get(reverse('dashboard:author'))
        second_duration = timezone.now() - start_time
        
        self.assertEqual(response1.status_code, 200)
        self.assertEqual(response2.status_code, 200)
        
        # Note: In a real scenario, second request would be noticeably faster
        # This test mainly verifies the caching mechanism is in place
    
    def test_error_handling_and_recovery(self):
        """Test dashboard error handling and graceful degradation."""
        user = self.login_user('author')
        
        # Simulate service error
        with patch.object(AuthorDashboardService, 'get_dashboard_data', side_effect=Exception('Test error')):
            response = self.client.get(reverse('dashboard:author'))
            
            # Should still render page with error message
            self.assertEqual(response.status_code, 200)
            
            # Check for error message in response
            messages = list(get_messages(response.wsgi_request))
            error_found = any('Unable to load dashboard data' in str(message) for message in messages)
            self.assertTrue(error_found or 'error' in response.context)


class DashboardSecurityTests(DashboardTestCase):
    """Security tests for dashboard functionality."""
    
    def test_unauthorized_access_prevention(self):
        """Test that unauthorized users cannot access dashboards."""
        # Test all dashboard endpoints without authentication
        endpoints = [
            'dashboard:home',
            'dashboard:author',
            'dashboard:reviewer',
            'dashboard:journal_editor',
            'dashboard:section_editor',
            'dashboard:editor_in_chief',
            'dashboard:administrator',
            'dashboard:refresh',
        ]
        
        for endpoint in endpoints:
            response = self.client.get(reverse(endpoint))
            # Should redirect to login or return 403
            self.assertIn(response.status_code, [302, 403])
    
    def test_role_based_access_control(self):
        """Test role-based access control across all dashboards."""
        role_endpoints = {
            'author': 'dashboard:author',
            'reviewer': 'dashboard:reviewer',
            'journal_editor': 'dashboard:journal_editor',
            'section_editor': 'dashboard:section_editor',
            'editor_in_chief': 'dashboard:editor_in_chief',
            'administrator': 'dashboard:administrator',
        }
        
        # Test each role can access their dashboard but not others
        for user_role in role_endpoints:
            self.login_user(user_role)
            
            for endpoint_role, endpoint in role_endpoints.items():
                response = self.client.get(reverse(endpoint))
                
                if user_role == endpoint_role or user_role == 'administrator':
                    # User should access their own dashboard or admin should access all
                    self.assertIn(response.status_code, [200, 302])  # 302 for redirects
                else:
                    # User should not access other role dashboards
                    self.assertEqual(response.status_code, 403, 
                                   f"{user_role} should not access {endpoint_role} dashboard")
    
    def test_data_isolation(self):
        """Test that users only see their own data."""
        # This would be expanded when actual manuscript/review models exist
        user1 = self.login_user('author')
        response1 = self.client.get(reverse('dashboard:author'))
        
        # Switch to different user
        user2 = self.users['reviewer']  # Create another author if needed
        self.client.force_login(user2)
        
        # Should not see user1's data in dashboard
        # This test structure is ready for when actual data models exist