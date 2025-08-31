"""
URL configuration for reviews app.
"""

from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    # Review assignment and management
    path('', views.ReviewDashboardView.as_view(), name='dashboard'),
    path('assignments/', views.ReviewAssignmentListView.as_view(), name='assignment_list'),
    path('assignments/<int:assignment_id>/', views.ReviewAssignmentDetailView.as_view(), name='assignment_detail'),
    
    # Review process
    path('assignments/<int:assignment_id>/accept/', views.AcceptReviewView.as_view(), name='accept_review'),
    path('assignments/<int:assignment_id>/decline/', views.DeclineReviewView.as_view(), name='decline_review'),
    path('assignments/<int:assignment_id>/review/', views.SubmitReviewView.as_view(), name='submit_review'),
    path('assignments/<int:assignment_id>/edit/', views.EditReviewView.as_view(), name='edit_review'),
    
    # Review forms and templates
    path('forms/', views.ReviewFormListView.as_view(), name='form_list'),
    path('forms/create/', views.CreateReviewFormView.as_view(), name='create_form'),
    path('forms/<int:form_id>/', views.ReviewFormDetailView.as_view(), name='form_detail'),
    path('forms/<int:form_id>/edit/', views.EditReviewFormView.as_view(), name='edit_form'),
    
    # AI-powered reviewer matching
    path('matching/', views.ReviewerMatchingView.as_view(), name='reviewer_matching'),
    path('matching/<str:tracking_id>/', views.ManuscriptMatchingView.as_view(), name='manuscript_matching'),
    path('matching/<str:tracking_id>/suggestions/', views.ReviewerSuggestionsView.as_view(), name='reviewer_suggestions'),
    path('matching/train-model/', views.TrainMatchingModelView.as_view(), name='train_matching_model'),
    
    # Review quality and feedback
    path('quality/', views.ReviewQualityView.as_view(), name='review_quality'),
    path('quality/<int:review_id>/evaluate/', views.EvaluateReviewView.as_view(), name='evaluate_review'),
    path('feedback/', views.ReviewerFeedbackView.as_view(), name='reviewer_feedback'),
    path('feedback/<int:assignment_id>/', views.ReviewerFeedbackDetailView.as_view(), name='feedback_detail'),
    
    # Reviewer performance and analytics
    path('performance/', views.ReviewerPerformanceView.as_view(), name='reviewer_performance'),
    path('performance/<int:reviewer_id>/', views.ReviewerPerformanceDetailView.as_view(), name='reviewer_performance_detail'),
    path('analytics/', views.ReviewAnalyticsView.as_view(), name='review_analytics'),
    
    # Conflict of interest management
    path('conflicts/', views.ConflictManagementView.as_view(), name='conflict_management'),
    path('conflicts/check/', views.ConflictCheckView.as_view(), name='conflict_check'),
    path('conflicts/<int:conflict_id>/resolve/', views.ResolveConflictView.as_view(), name='resolve_conflict'),
    
    # Review history and archives
    path('history/', views.ReviewHistoryView.as_view(), name='review_history'),
    path('history/<int:review_id>/', views.ReviewHistoryDetailView.as_view(), name='review_history_detail'),
    path('archive/', views.ReviewArchiveView.as_view(), name='review_archive'),
    
    # HTMX endpoints
    path('assignments/<int:assignment_id>/status/', views.ReviewStatusUpdateView.as_view(), name='review_status_update'),
    path('matching/suggestions/refresh/', views.RefreshSuggestionsView.as_view(), name='refresh_suggestions'),
    
    # Export and reporting
    path('export/', views.ReviewExportView.as_view(), name='review_export'),
    path('reports/', views.ReviewReportsView.as_view(), name='review_reports'),
    path('reports/reviewer-workload/', views.ReviewerWorkloadReportView.as_view(), name='reviewer_workload_report'),
]