"""
URL configuration for API app - REST API endpoints.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create a router for ViewSets
router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='users')
router.register(r'manuscripts', views.ManuscriptViewSet, basename='manuscripts')
router.register(r'reviews', views.ReviewViewSet, basename='reviews')
router.register(r'workflow-steps', views.WorkflowStepViewSet, basename='workflow-steps')
router.register(r'notifications', views.NotificationViewSet, basename='notifications')

app_name = 'api'

urlpatterns = [
    # API root and router URLs
    path('', include(router.urls)),
    
    # Authentication endpoints
    path('auth/login/', views.LoginAPIView.as_view(), name='login'),
    path('auth/logout/', views.LogoutAPIView.as_view(), name='logout'),
    path('auth/register/', views.RegisterAPIView.as_view(), name='register'),
    path('auth/password-reset/', views.PasswordResetAPIView.as_view(), name='password_reset'),
    path('auth/password-change/', views.PasswordChangeAPIView.as_view(), name='password_change'),
    path('auth/token-refresh/', views.TokenRefreshAPIView.as_view(), name='token_refresh'),
    
    # User management API
    path('users/profile/', views.UserProfileAPIView.as_view(), name='user_profile'),
    path('users/preferences/', views.UserPreferencesAPIView.as_view(), name='user_preferences'),
    path('users/activity/', views.UserActivityAPIView.as_view(), name='user_activity'),
    path('users/search/', views.UserSearchAPIView.as_view(), name='user_search'),
    
    # Manuscript API
    path('manuscripts/<str:tracking_id>/authors/', views.ManuscriptAuthorsAPIView.as_view(), name='manuscript_authors'),
    path('manuscripts/<str:tracking_id>/files/', views.ManuscriptFilesAPIView.as_view(), name='manuscript_files'),
    path('manuscripts/<str:tracking_id>/status/', views.ManuscriptStatusAPIView.as_view(), name='manuscript_status'),
    path('manuscripts/<str:tracking_id>/timeline/', views.ManuscriptTimelineAPIView.as_view(), name='manuscript_timeline'),
    path('manuscripts/submit/', views.ManuscriptSubmitAPIView.as_view(), name='manuscript_submit'),
    path('manuscripts/search/', views.ManuscriptSearchAPIView.as_view(), name='manuscript_search'),
    
    # Review API
    path('reviews/assignments/', views.ReviewAssignmentAPIView.as_view(), name='review_assignments'),
    path('reviews/assignments/<int:assignment_id>/accept/', views.AcceptReviewAPIView.as_view(), name='accept_review'),
    path('reviews/assignments/<int:assignment_id>/decline/', views.DeclineReviewAPIView.as_view(), name='decline_review'),
    path('reviews/assignments/<int:assignment_id>/submit/', views.SubmitReviewAPIView.as_view(), name='submit_review'),
    path('reviews/matching/<str:tracking_id>/', views.ReviewerMatchingAPIView.as_view(), name='reviewer_matching'),
    
    # Workflow API
    path('workflow/dashboard/', views.WorkflowDashboardAPIView.as_view(), name='workflow_dashboard'),
    path('workflow/steps/<int:step_id>/complete/', views.CompleteStepAPIView.as_view(), name='complete_step'),
    path('workflow/steps/<int:step_id>/assign/', views.AssignStepAPIView.as_view(), name='assign_step'),
    path('workflow/deadlines/', views.DeadlineAPIView.as_view(), name='deadlines'),
    
    # Notification API
    path('notifications/unread/', views.UnreadNotificationsAPIView.as_view(), name='unread_notifications'),
    path('notifications/<int:notification_id>/read/', views.MarkNotificationReadAPIView.as_view(), name='mark_notification_read'),
    path('notifications/mark-all-read/', views.MarkAllNotificationsReadAPIView.as_view(), name='mark_all_notifications_read'),
    path('notifications/preferences/', views.NotificationPreferencesAPIView.as_view(), name='notification_preferences'),
    
    # Analytics API
    path('analytics/dashboard/', views.DashboardAnalyticsAPIView.as_view(), name='dashboard_analytics'),
    path('analytics/manuscripts/', views.ManuscriptAnalyticsAPIView.as_view(), name='manuscript_analytics'),
    path('analytics/reviews/', views.ReviewAnalyticsAPIView.as_view(), name='review_analytics'),
    path('analytics/performance/', views.PerformanceAnalyticsAPIView.as_view(), name='performance_analytics'),
    
    # File upload and management API
    path('files/upload/', views.FileUploadAPIView.as_view(), name='file_upload'),
    path('files/<int:file_id>/download/', views.FileDownloadAPIView.as_view(), name='file_download'),
    path('files/<int:file_id>/delete/', views.FileDeleteAPIView.as_view(), name='file_delete'),
    path('files/validate/', views.FileValidationAPIView.as_view(), name='file_validation'),
    
    # System API
    path('system/health/', views.SystemHealthAPIView.as_view(), name='system_health'),
    path('system/metrics/', views.SystemMetricsAPIView.as_view(), name='system_metrics'),
    path('system/version/', views.SystemVersionAPIView.as_view(), name='system_version'),
    
    # Search API
    path('search/', views.GlobalSearchAPIView.as_view(), name='global_search'),
    path('search/manuscripts/', views.ManuscriptSearchAPIView.as_view(), name='manuscript_search_api'),
    path('search/users/', views.UserSearchAPIView.as_view(), name='user_search_api'),
    path('search/suggestions/', views.SearchSuggestionsAPIView.as_view(), name='search_suggestions'),
    
    # AI and ML API
    path('ai/reviewer-matching/', views.AIReviewerMatchingAPIView.as_view(), name='ai_reviewer_matching'),
    path('ai/manuscript-analysis/', views.ManuscriptAnalysisAPIView.as_view(), name='manuscript_analysis'),
    path('ai/keyword-extraction/', views.KeywordExtractionAPIView.as_view(), name='keyword_extraction'),
    
    # Export and reporting API
    path('export/manuscripts/', views.ManuscriptExportAPIView.as_view(), name='manuscript_export'),
    path('export/reviews/', views.ReviewExportAPIView.as_view(), name='review_export'),
    path('reports/', views.ReportsAPIView.as_view(), name='reports'),
    path('reports/<int:report_id>/', views.ReportDetailAPIView.as_view(), name='report_detail'),
]