"""
URL configuration for dashboard app.
"""

from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Main dashboard routes
    path('', views.DashboardHomeView.as_view(), name='home'),
    path('overview/', views.DashboardOverviewView.as_view(), name='overview'),
    
    # Role-specific dashboards
    path('author/', views.AuthorDashboardView.as_view(), name='author'),
    path('reviewer/', views.ReviewerDashboardView.as_view(), name='reviewer'),
    path('journal-editor/', views.JournalEditorDashboardView.as_view(), name='journal_editor'),
    path('section-editor/', views.SectionEditorDashboardView.as_view(), name='section_editor'),
    path('editor-in-chief/', views.EditorInChiefDashboardView.as_view(), name='editor_in_chief'),
    path('administrator/', views.AdministratorDashboardView.as_view(), name='administrator'),
    
    # Dashboard widgets and components
    path('widgets/manuscript-stats/', views.ManuscriptStatsWidget.as_view(), name='manuscript_stats_widget'),
    path('widgets/review-stats/', views.ReviewStatsWidget.as_view(), name='review_stats_widget'),
    path('widgets/workflow-stats/', views.WorkflowStatsWidget.as_view(), name='workflow_stats_widget'),
    path('widgets/recent-activity/', views.RecentActivityWidget.as_view(), name='recent_activity_widget'),
    path('widgets/upcoming-deadlines/', views.UpcomingDeadlinesWidget.as_view(), name='upcoming_deadlines_widget'),
    path('widgets/performance-metrics/', views.PerformanceMetricsWidget.as_view(), name='performance_metrics_widget'),
    
    # Quick actions
    path('quick-actions/', views.QuickActionsView.as_view(), name='quick_actions'),
    path('quick-actions/submit-manuscript/', views.QuickSubmitManuscriptView.as_view(), name='quick_submit_manuscript'),
    path('quick-actions/assign-reviewer/', views.QuickAssignReviewerView.as_view(), name='quick_assign_reviewer'),
    path('quick-actions/send-reminder/', views.QuickSendReminderView.as_view(), name='quick_send_reminder'),
    
    # Search and filtering
    path('search/', views.GlobalSearchView.as_view(), name='global_search'),
    path('search/suggestions/', views.SearchSuggestionsView.as_view(), name='search_suggestions'),
    path('filter/', views.DashboardFilterView.as_view(), name='dashboard_filter'),
    
    # Analytics and reporting
    path('analytics/', views.AnalyticsDashboardView.as_view(), name='analytics'),
    path('analytics/manuscripts/', views.ManuscriptAnalyticsView.as_view(), name='manuscript_analytics'),
    path('analytics/reviews/', views.ReviewAnalyticsView.as_view(), name='review_analytics'),
    path('analytics/performance/', views.PerformanceAnalyticsView.as_view(), name='performance_analytics'),
    path('analytics/trends/', views.TrendAnalyticsView.as_view(), name='trend_analytics'),
    
    # Reports generation
    path('reports/', views.ReportsView.as_view(), name='reports'),
    path('reports/generate/', views.GenerateReportView.as_view(), name='generate_report'),
    path('reports/<int:report_id>/', views.ReportDetailView.as_view(), name='report_detail'),
    path('reports/<int:report_id>/download/', views.DownloadReportView.as_view(), name='download_report'),
    
    # Calendar and scheduling
    path('calendar/', views.CalendarView.as_view(), name='calendar'),
    path('calendar/events/', views.CalendarEventsView.as_view(), name='calendar_events'),
    path('calendar/deadlines/', views.DeadlineCalendarView.as_view(), name='deadline_calendar'),
    
    # Settings and preferences
    path('settings/', views.DashboardSettingsView.as_view(), name='settings'),
    path('settings/layout/', views.LayoutSettingsView.as_view(), name='layout_settings'),
    path('settings/widgets/', views.WidgetSettingsView.as_view(), name='widget_settings'),
    path('settings/notifications/', views.NotificationSettingsView.as_view(), name='notification_settings'),
    
    # HTMX endpoints for dynamic updates
    path('refresh/', views.DashboardRefreshView.as_view(), name='refresh'),
    path('widgets/<str:widget_name>/refresh/', views.WidgetRefreshView.as_view(), name='widget_refresh'),
    path('notifications/refresh/', views.NotificationRefreshView.as_view(), name='notification_refresh'),
    path('activity/refresh/', views.ActivityRefreshView.as_view(), name='activity_refresh'),
    
    # System status and health
    path('system/', views.SystemStatusView.as_view(), name='system_status'),
    path('system/health/', views.HealthCheckView.as_view(), name='health_check'),
    path('system/metrics/', views.SystemMetricsView.as_view(), name='system_metrics'),
    
    # Help and documentation
    path('help/', views.HelpView.as_view(), name='help'),
    path('help/getting-started/', views.GettingStartedView.as_view(), name='getting_started'),
    path('help/tutorials/', views.TutorialsView.as_view(), name='tutorials'),
    path('help/faq/', views.FAQView.as_view(), name='faq'),
]