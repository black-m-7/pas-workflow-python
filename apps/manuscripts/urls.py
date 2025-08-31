"""
URL configuration for manuscripts app.
"""

from django.urls import path
from . import views

app_name = 'manuscripts'

urlpatterns = [
    # Manuscript submission and management
    path('', views.ManuscriptListView.as_view(), name='manuscript_list'),
    path('submit/', views.ManuscriptSubmitView.as_view(), name='manuscript_submit'),
    path('<str:tracking_id>/', views.ManuscriptDetailView.as_view(), name='manuscript_detail'),
    path('<str:tracking_id>/edit/', views.ManuscriptEditView.as_view(), name='manuscript_edit'),
    path('<str:tracking_id>/withdraw/', views.ManuscriptWithdrawView.as_view(), name='manuscript_withdraw'),
    
    # Author management
    path('<str:tracking_id>/authors/', views.ManuscriptAuthorsView.as_view(), name='manuscript_authors'),
    path('<str:tracking_id>/authors/add/', views.AddAuthorView.as_view(), name='add_author'),
    path('<str:tracking_id>/authors/<int:author_id>/remove/', views.RemoveAuthorView.as_view(), name='remove_author'),
    
    # File management
    path('<str:tracking_id>/files/', views.ManuscriptFilesView.as_view(), name='manuscript_files'),
    path('<str:tracking_id>/files/upload/', views.FileUploadView.as_view(), name='file_upload'),
    path('<str:tracking_id>/files/<int:file_id>/download/', views.FileDownloadView.as_view(), name='file_download'),
    path('<str:tracking_id>/files/<int:file_id>/delete/', views.FileDeleteView.as_view(), name='file_delete'),
    
    # Version management
    path('<str:tracking_id>/versions/', views.VersionHistoryView.as_view(), name='version_history'),
    path('<str:tracking_id>/versions/<int:version_id>/', views.VersionDetailView.as_view(), name='version_detail'),
    path('<str:tracking_id>/revisions/submit/', views.RevisionSubmitView.as_view(), name='revision_submit'),
    
    # Status and tracking
    path('<str:tracking_id>/status/', views.ManuscriptStatusView.as_view(), name='manuscript_status'),
    path('<str:tracking_id>/timeline/', views.ManuscriptTimelineView.as_view(), name='manuscript_timeline'),
    
    # HTMX endpoints for dynamic updates
    path('<str:tracking_id>/status-update/', views.StatusUpdateView.as_view(), name='status_update'),
    path('<str:tracking_id>/progress-bar/', views.ProgressBarView.as_view(), name='progress_bar'),
    
    # Search and filtering
    path('search/', views.ManuscriptSearchView.as_view(), name='manuscript_search'),
    path('filter/', views.ManuscriptFilterView.as_view(), name='manuscript_filter'),
    
    # Bulk actions (for editors/admins)
    path('bulk/assign/', views.BulkAssignView.as_view(), name='bulk_assign'),
    path('bulk/export/', views.BulkExportView.as_view(), name='bulk_export'),
]