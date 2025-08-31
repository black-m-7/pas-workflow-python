"""
URL configuration for notifications app.
"""

from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    # Notification management
    path('', views.NotificationListView.as_view(), name='notification_list'),
    path('<int:notification_id>/', views.NotificationDetailView.as_view(), name='notification_detail'),
    path('<int:notification_id>/read/', views.MarkAsReadView.as_view(), name='mark_as_read'),
    path('<int:notification_id>/unread/', views.MarkAsUnreadView.as_view(), name='mark_as_unread'),
    path('<int:notification_id>/delete/', views.DeleteNotificationView.as_view(), name='delete_notification'),
    
    # Bulk actions
    path('mark-all-read/', views.MarkAllReadView.as_view(), name='mark_all_read'),
    path('delete-read/', views.DeleteReadView.as_view(), name='delete_read'),
    path('delete-all/', views.DeleteAllView.as_view(), name='delete_all'),
    
    # Notification preferences
    path('preferences/', views.NotificationPreferencesView.as_view(), name='preferences'),
    path('preferences/edit/', views.EditPreferencesView.as_view(), name='edit_preferences'),
    path('preferences/reset/', views.ResetPreferencesView.as_view(), name='reset_preferences'),
    
    # Email templates and management
    path('templates/', views.EmailTemplateListView.as_view(), name='template_list'),
    path('templates/create/', views.CreateEmailTemplateView.as_view(), name='create_template'),
    path('templates/<int:template_id>/', views.EmailTemplateDetailView.as_view(), name='template_detail'),
    path('templates/<int:template_id>/edit/', views.EditEmailTemplateView.as_view(), name='edit_template'),
    path('templates/<int:template_id>/preview/', views.PreviewTemplateView.as_view(), name='preview_template'),
    path('templates/<int:template_id>/test/', views.TestTemplateView.as_view(), name='test_template'),
    
    # Automated notifications and rules
    path('automation/', views.NotificationAutomationView.as_view(), name='automation'),
    path('automation/create/', views.CreateAutomationRuleView.as_view(), name='create_automation_rule'),
    path('automation/<int:rule_id>/', views.AutomationRuleDetailView.as_view(), name='automation_rule_detail'),
    path('automation/<int:rule_id>/edit/', views.EditAutomationRuleView.as_view(), name='edit_automation_rule'),
    path('automation/<int:rule_id>/toggle/', views.ToggleAutomationRuleView.as_view(), name='toggle_automation_rule'),
    
    # Delivery status and analytics
    path('delivery/', views.DeliveryStatusView.as_view(), name='delivery_status'),
    path('delivery/<int:notification_id>/', views.DeliveryDetailView.as_view(), name='delivery_detail'),
    path('analytics/', views.NotificationAnalyticsView.as_view(), name='analytics'),
    path('analytics/engagement/', views.EngagementAnalyticsView.as_view(), name='engagement_analytics'),
    
    # System notifications and announcements
    path('announcements/', views.AnnouncementListView.as_view(), name='announcement_list'),
    path('announcements/create/', views.CreateAnnouncementView.as_view(), name='create_announcement'),
    path('announcements/<int:announcement_id>/', views.AnnouncementDetailView.as_view(), name='announcement_detail'),
    path('announcements/<int:announcement_id>/edit/', views.EditAnnouncementView.as_view(), name='edit_announcement'),
    path('announcements/<int:announcement_id>/publish/', views.PublishAnnouncementView.as_view(), name='publish_announcement'),
    
    # Digest and summary emails
    path('digests/', views.DigestManagementView.as_view(), name='digest_management'),
    path('digests/preview/', views.PreviewDigestView.as_view(), name='preview_digest'),
    path('digests/send/', views.SendDigestView.as_view(), name='send_digest'),
    
    # HTMX endpoints
    path('unread-count/', views.UnreadCountView.as_view(), name='unread_count'),
    path('recent/', views.RecentNotificationsView.as_view(), name='recent_notifications'),
    path('<int:notification_id>/toggle-read/', views.ToggleReadStatusView.as_view(), name='toggle_read_status'),
    
    # API for third-party integrations
    path('webhooks/', views.WebhookListView.as_view(), name='webhook_list'),
    path('webhooks/create/', views.CreateWebhookView.as_view(), name='create_webhook'),
    path('webhooks/<int:webhook_id>/test/', views.TestWebhookView.as_view(), name='test_webhook'),
]