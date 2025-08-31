"""
URL configuration for workflow app.
"""

from django.urls import path
from . import views

app_name = 'workflow'

urlpatterns = [
    # Workflow overview and management
    path('', views.WorkflowDashboardView.as_view(), name='dashboard'),
    path('queue/', views.WorkflowQueueView.as_view(), name='queue'),
    
    # Step management
    path('steps/', views.WorkflowStepListView.as_view(), name='step_list'),
    path('steps/<int:step_id>/', views.WorkflowStepDetailView.as_view(), name='step_detail'),
    path('steps/<int:step_id>/complete/', views.CompleteStepView.as_view(), name='complete_step'),
    path('steps/<int:step_id>/assign/', views.AssignStepView.as_view(), name='assign_step'),
    
    # Journal Editor workflow
    path('je-assessment/', views.JEAssessmentView.as_view(), name='je_assessment'),
    path('je-assessment/<str:tracking_id>/', views.JEAssessmentDetailView.as_view(), name='je_assessment_detail'),
    path('je-assessment/<str:tracking_id>/decision/', views.JEDecisionView.as_view(), name='je_decision'),
    
    # Section Editor workflow
    path('se-evaluation/', views.SEEvaluationView.as_view(), name='se_evaluation'),
    path('se-evaluation/<str:tracking_id>/', views.SEEvaluationDetailView.as_view(), name='se_evaluation_detail'),
    path('se-evaluation/<str:tracking_id>/assign-reviewers/', views.AssignReviewersView.as_view(), name='assign_reviewers'),
    path('se-evaluation/<str:tracking_id>/recommendation/', views.SERecommendationView.as_view(), name='se_recommendation'),
    
    # Editor-in-Chief workflow
    path('eic-decision/', views.EICDecisionView.as_view(), name='eic_decision'),
    path('eic-decision/<str:tracking_id>/', views.EICDecisionDetailView.as_view(), name='eic_decision_detail'),
    path('eic-decision/<str:tracking_id>/final/', views.FinalDecisionView.as_view(), name='final_decision'),
    
    # Deadline management
    path('deadlines/', views.DeadlineManagementView.as_view(), name='deadlines'),
    path('deadlines/overdue/', views.OverdueTasksView.as_view(), name='overdue_tasks'),
    path('deadlines/<int:step_id>/extend/', views.ExtendDeadlineView.as_view(), name='extend_deadline'),
    
    # Automation and rules
    path('automation/', views.AutomationRulesView.as_view(), name='automation_rules'),
    path('automation/create/', views.CreateAutomationRuleView.as_view(), name='create_automation_rule'),
    path('automation/<int:rule_id>/edit/', views.EditAutomationRuleView.as_view(), name='edit_automation_rule'),
    
    # HTMX endpoints
    path('steps/<int:step_id>/status/', views.StepStatusUpdateView.as_view(), name='step_status_update'),
    path('queue/refresh/', views.QueueRefreshView.as_view(), name='queue_refresh'),
    
    # Analytics and reporting
    path('analytics/', views.WorkflowAnalyticsView.as_view(), name='analytics'),
    path('analytics/performance/', views.PerformanceMetricsView.as_view(), name='performance_metrics'),
    path('analytics/bottlenecks/', views.BottleneckAnalysisView.as_view(), name='bottleneck_analysis'),
]