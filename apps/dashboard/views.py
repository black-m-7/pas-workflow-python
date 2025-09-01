"""
Dashboard views for the PAS Manuscript Workflow System.
"""

import logging
from typing import Dict, Any
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.http import JsonResponse, HttpResponse, Http404
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from apps.common.mixins import (
    RoleRequiredMixin, 
    VerifiedEmailAndActiveRequiredMixin,
    AuthorRequiredMixin,
    ReviewerRequiredMixin,
    EditorRequiredMixin,
    AdminRequiredMixin
)
from apps.users.models import User
from .services import DashboardDataService

logger = logging.getLogger('pas.dashboard')


class BaseDashboardView(VerifiedEmailAndActiveRequiredMixin, TemplateView):
    """Base dashboard view with common functionality."""
    
    def get_context_data(self, **kwargs):
        """Add common dashboard context."""
        context = super().get_context_data(**kwargs)
        context.update({
            'user_role': self.request.user.role,
            'user_role_display': self.request.user.get_role_display(),
            'current_time': timezone.now(),
            'dashboard_active': True,
        })
        return context
    
    def handle_dashboard_error(self, error_message: str):
        """Handle dashboard errors gracefully."""
        logger.error(f"Dashboard error for user {self.request.user.id}: {error_message}")
        messages.error(self.request, "Unable to load dashboard data. Please try refreshing the page.")
        return self.render_to_response({'error': error_message})


class DashboardHomeView(BaseDashboardView):
    """
    Main dashboard view that redirects to role-specific dashboard.
    """
    
    def get(self, request, *args, **kwargs):
        """Redirect to role-specific dashboard."""
        try:
            user = request.user
            role_redirects = {
                'author': 'dashboard:author',
                'reviewer': 'dashboard:reviewer', 
                'journal_editor': 'dashboard:journal_editor',
                'section_editor': 'dashboard:section_editor',
                'editor_in_chief': 'dashboard:editor_in_chief',
                'administrator': 'dashboard:administrator',
            }
            
            redirect_url = role_redirects.get(user.role)
            if redirect_url:
                logger.info(f"Redirecting user {user.id} ({user.role}) to {redirect_url}")
                return redirect(redirect_url)
            else:
                logger.warning(f"Unknown role {user.role} for user {user.id}")
                raise PermissionDenied(f"Unknown role: {user.role}")
                
        except Exception as e:
            logger.error(f"Error in dashboard home redirect for user {request.user.id}: {str(e)}")
            return self.handle_dashboard_error("Unable to determine dashboard destination")


class DashboardOverviewView(BaseDashboardView):
    """
    General dashboard overview available to all authenticated users.
    """
    template_name = 'dashboard/overview.html'
    
    def get_context_data(self, **kwargs):
        """Add overview context."""
        context = super().get_context_data(**kwargs)
        try:
            dashboard_data = DashboardDataService.get_dashboard_data_for_user(self.request.user)
            context['dashboard_data'] = dashboard_data
            context['page_title'] = 'Dashboard Overview'
            
            logger.info(f"Loaded overview dashboard for user {self.request.user.id}")
            return context
            
        except Exception as e:
            logger.error(f"Error loading overview dashboard for user {self.request.user.id}: {str(e)}")
            context['error'] = "Unable to load dashboard overview"
            return context


class AuthorDashboardView(AuthorRequiredMixin, BaseDashboardView):
    """
    Dashboard view for authors showing manuscript submissions, status, and revisions.
    """
    template_name = 'dashboard/author.html'
    
    def get_context_data(self, **kwargs):
        """Add author-specific dashboard context."""
        context = super().get_context_data(**kwargs)
        try:
            from .services import AuthorDashboardService
            dashboard_data = AuthorDashboardService.get_dashboard_data(self.request.user)
            
            context.update({
                'dashboard_data': dashboard_data,
                'page_title': 'Author Dashboard',
                'welcome_message': f'Welcome back, {self.request.user.get_full_name()}!',
                'role_description': 'Manage your manuscript submissions and track their progress through the review process.',
            })
            
            logger.info(f"Loaded author dashboard for user {self.request.user.id}")
            return context
            
        except Exception as e:
            logger.error(f"Error loading author dashboard for user {self.request.user.id}: {str(e)}")
            return self.handle_dashboard_error("Unable to load author dashboard")


class ReviewerDashboardView(ReviewerRequiredMixin, BaseDashboardView):
    """
    Dashboard view for reviewers showing assignments, deadlines, and performance.
    """
    template_name = 'dashboard/reviewer.html'
    
    def get_context_data(self, **kwargs):
        """Add reviewer-specific dashboard context."""
        context = super().get_context_data(**kwargs)
        try:
            from .services import ReviewerDashboardService
            dashboard_data = ReviewerDashboardService.get_dashboard_data(self.request.user)
            
            context.update({
                'dashboard_data': dashboard_data,
                'page_title': 'Reviewer Dashboard',
                'welcome_message': f'Welcome back, {self.request.user.get_full_name()}!',
                'role_description': 'Review assigned manuscripts and provide valuable feedback to authors.',
            })
            
            logger.info(f"Loaded reviewer dashboard for user {self.request.user.id}")
            return context
            
        except Exception as e:
            logger.error(f"Error loading reviewer dashboard for user {self.request.user.id}: {str(e)}")
            return self.handle_dashboard_error("Unable to load reviewer dashboard")


class JournalEditorDashboardView(RoleRequiredMixin, BaseDashboardView):
    """
    Dashboard view for journal editors showing assessments and decisions.
    """
    template_name = 'dashboard/journal_editor.html'
    required_role = 'journal_editor'
    
    def get_context_data(self, **kwargs):
        """Add journal editor-specific dashboard context."""
        context = super().get_context_data(**kwargs)
        try:
            from .services import JournalEditorDashboardService
            dashboard_data = JournalEditorDashboardService.get_dashboard_data(self.request.user)
            
            context.update({
                'dashboard_data': dashboard_data,
                'page_title': 'Journal Editor Dashboard',
                'welcome_message': f'Welcome back, {self.request.user.get_full_name()}!',
                'role_description': 'Perform initial assessments and manage the editorial workflow.',
            })
            
            logger.info(f"Loaded journal editor dashboard for user {self.request.user.id}")
            return context
            
        except Exception as e:
            logger.error(f"Error loading journal editor dashboard for user {self.request.user.id}: {str(e)}")
            return self.handle_dashboard_error("Unable to load journal editor dashboard")


class SectionEditorDashboardView(RoleRequiredMixin, BaseDashboardView):
    """
    Dashboard view for section editors showing evaluations and reviewer management.
    """
    template_name = 'dashboard/section_editor.html'
    required_role = 'section_editor'
    
    def get_context_data(self, **kwargs):
        """Add section editor-specific dashboard context."""
        context = super().get_context_data(**kwargs)
        try:
            from .services import SectionEditorDashboardService
            dashboard_data = SectionEditorDashboardService.get_dashboard_data(self.request.user)
            
            context.update({
                'dashboard_data': dashboard_data,
                'page_title': 'Section Editor Dashboard',
                'welcome_message': f'Welcome back, {self.request.user.get_full_name()}!',
                'role_description': 'Evaluate manuscripts and manage the peer review process.',
            })
            
            logger.info(f"Loaded section editor dashboard for user {self.request.user.id}")
            return context
            
        except Exception as e:
            logger.error(f"Error loading section editor dashboard for user {self.request.user.id}: {str(e)}")
            return self.handle_dashboard_error("Unable to load section editor dashboard")


class EditorInChiefDashboardView(RoleRequiredMixin, BaseDashboardView):
    """
    Dashboard view for editor-in-chief showing final decisions and publication pipeline.
    """
    template_name = 'dashboard/editor_in_chief.html'
    required_role = 'editor_in_chief'
    
    def get_context_data(self, **kwargs):
        """Add editor-in-chief-specific dashboard context."""
        context = super().get_context_data(**kwargs)
        try:
            from .services import EditorInChiefDashboardService
            dashboard_data = EditorInChiefDashboardService.get_dashboard_data(self.request.user)
            
            context.update({
                'dashboard_data': dashboard_data,
                'page_title': 'Editor-in-Chief Dashboard',
                'welcome_message': f'Welcome back, {self.request.user.get_full_name()}!',
                'role_description': 'Make final editorial decisions and oversee the publication process.',
            })
            
            logger.info(f"Loaded editor-in-chief dashboard for user {self.request.user.id}")
            return context
            
        except Exception as e:
            logger.error(f"Error loading editor-in-chief dashboard for user {self.request.user.id}: {str(e)}")
            return self.handle_dashboard_error("Unable to load editor-in-chief dashboard")


class AdministratorDashboardView(AdminRequiredMixin, BaseDashboardView):
    """
    Dashboard view for administrators showing system overview and management tools.
    """
    template_name = 'dashboard/administrator.html'
    
    def get_context_data(self, **kwargs):
        """Add administrator-specific dashboard context."""
        context = super().get_context_data(**kwargs)
        try:
            from .services import AdministratorDashboardService
            dashboard_data = AdministratorDashboardService.get_dashboard_data(self.request.user)
            
            context.update({
                'dashboard_data': dashboard_data,
                'page_title': 'Administrator Dashboard',
                'welcome_message': f'Welcome back, {self.request.user.get_full_name()}!',
                'role_description': 'Monitor system health and manage user accounts and system settings.',
            })
            
            logger.info(f"Loaded administrator dashboard for user {self.request.user.id}")
            return context
            
        except Exception as e:
            logger.error(f"Error loading administrator dashboard for user {self.request.user.id}: {str(e)}")
            return self.handle_dashboard_error("Unable to load administrator dashboard")


# HTMX and AJAX endpoints for dynamic updates

class DashboardRefreshView(LoginRequiredMixin, TemplateView):
    """
    HTMX endpoint for refreshing dashboard data.
    """
    
    def get(self, request, *args, **kwargs):
        """Return refreshed dashboard data as JSON."""
        try:
            # Refresh cache and get new data
            DashboardDataService.refresh_user_dashboard_cache(request.user)
            dashboard_data = DashboardDataService.get_dashboard_data_for_user(request.user)
            
            if request.headers.get('HX-Request'):
                # Return HTML fragment for HTMX
                template_name = f'dashboard/partials/{request.user.role}_data.html'
                return render(request, template_name, {'dashboard_data': dashboard_data})
            else:
                # Return JSON for AJAX
                return JsonResponse({
                    'status': 'success',
                    'data': dashboard_data,
                    'timestamp': timezone.now().isoformat()
                })
                
        except Exception as e:
            logger.error(f"Error refreshing dashboard for user {request.user.id}: {str(e)}")
            if request.headers.get('HX-Request'):
                return HttpResponse(f'<div class="alert alert-error">Error refreshing dashboard: {str(e)}</div>')
            else:
                return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


class WidgetRefreshView(LoginRequiredMixin, TemplateView):
    """
    HTMX endpoint for refreshing specific dashboard widgets.
    """
    
    def get(self, request, widget_name, *args, **kwargs):
        """Return refreshed widget data."""
        try:
            allowed_widgets = [
                'manuscript_stats', 'review_stats', 'workflow_stats',
                'recent_activity', 'upcoming_deadlines', 'performance_metrics'
            ]
            
            if widget_name not in allowed_widgets:
                raise Http404(f"Widget '{widget_name}' not found")
            
            # Get dashboard data and extract widget data
            dashboard_data = DashboardDataService.get_dashboard_data_for_user(request.user)
            
            template_name = f'dashboard/widgets/{widget_name}.html'
            context = {
                'dashboard_data': dashboard_data,
                'widget_name': widget_name,
                'user': request.user,
            }
            
            return render(request, template_name, context)
            
        except Exception as e:
            logger.error(f"Error refreshing widget {widget_name} for user {request.user.id}: {str(e)}")
            return HttpResponse(f'<div class="alert alert-error">Error loading widget</div>')


# Widget views for specific dashboard components

class ManuscriptStatsWidget(LoginRequiredMixin, TemplateView):
    """Widget showing manuscript statistics."""
    template_name = 'dashboard/widgets/manuscript_stats.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dashboard_data = DashboardDataService.get_dashboard_data_for_user(self.request.user)
        context['dashboard_data'] = dashboard_data
        return context


class ReviewStatsWidget(ReviewerRequiredMixin, TemplateView):
    """Widget showing review statistics for reviewers."""
    template_name = 'dashboard/widgets/review_stats.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dashboard_data = DashboardDataService.get_dashboard_data_for_user(self.request.user)
        context['dashboard_data'] = dashboard_data
        return context


class WorkflowStatsWidget(EditorRequiredMixin, TemplateView):
    """Widget showing workflow statistics for editors."""
    template_name = 'dashboard/widgets/workflow_stats.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dashboard_data = DashboardDataService.get_dashboard_data_for_user(self.request.user)
        context['dashboard_data'] = dashboard_data
        return context


class RecentActivityWidget(LoginRequiredMixin, TemplateView):
    """Widget showing recent activity."""
    template_name = 'dashboard/widgets/recent_activity.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dashboard_data = DashboardDataService.get_dashboard_data_for_user(self.request.user)
        context['dashboard_data'] = dashboard_data
        return context


class UpcomingDeadlinesWidget(LoginRequiredMixin, TemplateView):
    """Widget showing upcoming deadlines."""
    template_name = 'dashboard/widgets/upcoming_deadlines.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dashboard_data = DashboardDataService.get_dashboard_data_for_user(self.request.user)
        context['dashboard_data'] = dashboard_data
        return context


class PerformanceMetricsWidget(LoginRequiredMixin, TemplateView):
    """Widget showing performance metrics."""
    template_name = 'dashboard/widgets/performance_metrics.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dashboard_data = DashboardDataService.get_dashboard_data_for_user(self.request.user)
        context['dashboard_data'] = dashboard_data
        return context


# Quick action views

class QuickActionsView(LoginRequiredMixin, TemplateView):
    """View for displaying quick actions based on user role."""
    template_name = 'dashboard/quick_actions.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dashboard_data = DashboardDataService.get_dashboard_data_for_user(self.request.user)
        context['quick_actions'] = dashboard_data.get('quick_actions', [])
        return context


class QuickSubmitManuscriptView(AuthorRequiredMixin, TemplateView):
    """Quick manuscript submission view for authors."""
    template_name = 'dashboard/quick_actions/submit_manuscript.html'


class QuickAssignReviewerView(RoleRequiredMixin, TemplateView):
    """Quick reviewer assignment view for section editors."""
    template_name = 'dashboard/quick_actions/assign_reviewer.html'
    required_role = 'section_editor'


class QuickSendReminderView(EditorRequiredMixin, TemplateView):
    """Quick reminder sending view for editors."""
    template_name = 'dashboard/quick_actions/send_reminder.html'


# Search and filtering views

class GlobalSearchView(LoginRequiredMixin, TemplateView):
    """Global search across dashboard items."""
    template_name = 'dashboard/search_results.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('q', '')
        # TODO: Implement actual search when models are available
        context['query'] = query
        context['results'] = []
        return context


class SearchSuggestionsView(LoginRequiredMixin, TemplateView):
    """HTMX endpoint for search suggestions."""
    
    def get(self, request, *args, **kwargs):
        query = request.GET.get('q', '')
        # TODO: Implement search suggestions
        suggestions = []
        return JsonResponse({'suggestions': suggestions})


class DashboardFilterView(LoginRequiredMixin, TemplateView):
    """Filter dashboard content."""
    
    def get(self, request, *args, **kwargs):
        filter_type = request.GET.get('filter', '')
        # TODO: Implement filtering logic
        return JsonResponse({'status': 'success', 'filter': filter_type})


# Analytics views

class AnalyticsDashboardView(LoginRequiredMixin, TemplateView):
    """Main analytics dashboard."""
    template_name = 'dashboard/analytics/overview.html'


class ManuscriptAnalyticsView(LoginRequiredMixin, TemplateView):
    """Manuscript analytics view."""
    template_name = 'dashboard/analytics/manuscripts.html'


class ReviewAnalyticsView(LoginRequiredMixin, TemplateView):
    """Review analytics view."""
    template_name = 'dashboard/analytics/reviews.html'


class PerformanceAnalyticsView(LoginRequiredMixin, TemplateView):
    """Performance analytics view."""
    template_name = 'dashboard/analytics/performance.html'


class TrendAnalyticsView(LoginRequiredMixin, TemplateView):
    """Trend analytics view."""
    template_name = 'dashboard/analytics/trends.html'


# Report views

class ReportsView(LoginRequiredMixin, TemplateView):
    """Main reports view."""
    template_name = 'dashboard/reports/list.html'


class GenerateReportView(LoginRequiredMixin, TemplateView):
    """Generate new report."""
    template_name = 'dashboard/reports/generate.html'


class ReportDetailView(LoginRequiredMixin, TemplateView):
    """View specific report."""
    template_name = 'dashboard/reports/detail.html'


class DownloadReportView(LoginRequiredMixin, TemplateView):
    """Download report file."""
    
    def get(self, request, report_id, *args, **kwargs):
        # TODO: Implement report download
        raise Http404("Report download not implemented")


# Calendar views

class CalendarView(LoginRequiredMixin, TemplateView):
    """Calendar view for deadlines and events."""
    template_name = 'dashboard/calendar/calendar.html'


class CalendarEventsView(LoginRequiredMixin, TemplateView):
    """Calendar events endpoint."""
    
    def get(self, request, *args, **kwargs):
        # TODO: Implement calendar events
        return JsonResponse({'events': []})


class DeadlineCalendarView(LoginRequiredMixin, TemplateView):
    """Deadline-focused calendar view."""
    template_name = 'dashboard/calendar/deadlines.html'


# Settings views

class DashboardSettingsView(LoginRequiredMixin, TemplateView):
    """Dashboard settings and preferences."""
    template_name = 'dashboard/settings/main.html'


class LayoutSettingsView(LoginRequiredMixin, TemplateView):
    """Dashboard layout settings."""
    template_name = 'dashboard/settings/layout.html'


class WidgetSettingsView(LoginRequiredMixin, TemplateView):
    """Dashboard widget settings."""
    template_name = 'dashboard/settings/widgets.html'


class NotificationSettingsView(LoginRequiredMixin, TemplateView):
    """Notification settings."""
    template_name = 'dashboard/settings/notifications.html'


# Notification views

class NotificationRefreshView(LoginRequiredMixin, TemplateView):
    """Refresh notifications."""
    
    def get(self, request, *args, **kwargs):
        # TODO: Implement notification refresh
        return JsonResponse({'notifications': []})


class ActivityRefreshView(LoginRequiredMixin, TemplateView):
    """Refresh activity feed."""
    
    def get(self, request, *args, **kwargs):
        # TODO: Implement activity refresh
        return JsonResponse({'activities': []})


# System views

class SystemStatusView(AdminRequiredMixin, TemplateView):
    """System status dashboard."""
    template_name = 'dashboard/system/status.html'


class HealthCheckView(AdminRequiredMixin, TemplateView):
    """System health check endpoint."""
    
    def get(self, request, *args, **kwargs):
        # TODO: Implement actual health checks
        return JsonResponse({
            'status': 'healthy',
            'timestamp': timezone.now().isoformat(),
            'checks': {
                'database': 'ok',
                'cache': 'ok', 
                'storage': 'ok',
                'email': 'ok'
            }
        })


class SystemMetricsView(AdminRequiredMixin, TemplateView):
    """System metrics endpoint."""
    
    def get(self, request, *args, **kwargs):
        # TODO: Implement system metrics
        return JsonResponse({'metrics': {}})


# Help views

class HelpView(LoginRequiredMixin, TemplateView):
    """Main help page."""
    template_name = 'dashboard/help/main.html'


class GettingStartedView(LoginRequiredMixin, TemplateView):
    """Getting started guide."""
    template_name = 'dashboard/help/getting_started.html'


class TutorialsView(LoginRequiredMixin, TemplateView):
    """Tutorials page."""
    template_name = 'dashboard/help/tutorials.html'


class FAQView(LoginRequiredMixin, TemplateView):
    """FAQ page."""
    template_name = 'dashboard/help/faq.html'