"""
URL configuration for common app.
"""

from django.urls import path
from . import views

app_name = 'common'

urlpatterns = [
    # Utility endpoints
    path('health/', views.HealthCheckView.as_view(), name='health_check'),
    path('version/', views.VersionInfoView.as_view(), name='version_info'),
    
    # File handling utilities
    path('files/validate/', views.FileValidationView.as_view(), name='file_validation'),
    path('files/upload/', views.UtilityFileUploadView.as_view(), name='utility_file_upload'),
    
    # Search and autocomplete
    path('search/users/', views.UserSearchView.as_view(), name='user_search'),
    path('search/institutions/', views.InstitutionSearchView.as_view(), name='institution_search'),
    path('search/keywords/', views.KeywordSearchView.as_view(), name='keyword_search'),
    
    # Location and address utilities
    path('locations/countries/', views.CountryListView.as_view(), name='country_list'),
    path('locations/timezones/', views.TimezoneListView.as_view(), name='timezone_list'),
    
    # Error pages and handlers
    path('errors/404/', views.NotFoundView.as_view(), name='not_found'),
    path('errors/403/', views.ForbiddenView.as_view(), name='forbidden'),
    path('errors/500/', views.ServerErrorView.as_view(), name='server_error'),
    
    # HTMX utility endpoints
    path('htmx/modal/', views.ModalView.as_view(), name='modal'),
    path('htmx/toast/', views.ToastView.as_view(), name='toast'),
    path('htmx/confirm/', views.ConfirmationView.as_view(), name='confirmation'),
    
    # API utilities
    path('api/csrf-token/', views.CSRFTokenView.as_view(), name='csrf_token'),
    path('api/time/', views.ServerTimeView.as_view(), name='server_time'),
]