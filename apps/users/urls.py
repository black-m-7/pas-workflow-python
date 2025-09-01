"""
URL configuration for users app.
"""

from django.urls import path
from django.contrib.auth import views as auth_views
from django.views.generic import TemplateView
from . import views

app_name = 'users'

urlpatterns = [
    # Authentication URLs
    path('login/', views.PASLoginView.as_view(), name='login'),
    path('logout/', views.PASLogoutView.as_view(), name='logout'),
    path('logout/success/', TemplateView.as_view(template_name='users/logout_success.html'), name='logout_success'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('register/success/', views.RegistrationSuccessView.as_view(), name='registration_success'),
    
    # Password management
    path('password_change/', auth_views.PasswordChangeView.as_view(
        template_name='users/password_change.html'
    ), name='password_change'),
    path('password_change/done/', auth_views.PasswordChangeDoneView.as_view(
        template_name='users/password_change_done.html'
    ), name='password_change_done'),
    
    # Custom password reset with enhanced security
    path('password_reset/', views.PASPasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', views.PASPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', views.PASPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', views.PASPasswordResetCompleteView.as_view(), name='password_reset_complete'),
    
    # Security dashboard
    path('security/', views.SecurityDashboardView.as_view(), name='security_dashboard'),
    
    # Profile management - Legacy views (keep for compatibility)
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/edit/', views.ProfileEditView.as_view(), name='profile_edit'),
    path('profile/complete/', views.ProfileCompleteView.as_view(), name='profile_complete'),
    
    # New comprehensive profile management
    path('profile/detail/', views.ProfileDetailView.as_view(), name='profile_detail'),
    path('profile/update/', views.ProfileUpdateView.as_view(), name='profile_update'),
    path('profile/completion/', views.ProfileCompletionView.as_view(), name='profile_completion'),
    path('profile/analytics/', views.ProfileAnalyticsView.as_view(), name='profile_analytics'),
    
    # Expertise management
    path('profile/expertise/', views.ExpertiseManagementView.as_view(), name='expertise_management'),
    path('profile/availability/', views.ReviewerAvailabilityManagementView.as_view(), name='reviewer_availability_management'),
    
    # HTMX partial views
    path('profile/completion-progress/', views.ProfileCompletionProgressView.as_view(), name='profile_completion_progress'),
    path('profile/keyword-suggestions/', views.ExpertiseKeywordSuggestionsView.as_view(), name='keyword_suggestions'),
    
    # Email verification
    path('verify-email/<uidb64>/<token>/', views.EmailVerifyView.as_view(), name='email_verify'),
    path('resend-verification/', views.ResendVerificationView.as_view(), name='resend_verification'),
    
    # User management (for admins)
    path('users/', views.UserListView.as_view(), name='user_list'),
    path('users/<int:pk>/', views.UserDetailView.as_view(), name='user_detail'),
    path('users/<int:pk>/edit/', views.UserEditView.as_view(), name='user_edit'),
    path('admin/password-reset-stats/', views.AdminPasswordResetStatsView.as_view(), name='admin_password_reset_stats'),
    
    # Reviewer management
    path('reviewers/', views.ReviewerListView.as_view(), name='reviewer_list'),
    path('reviewers/<int:pk>/', views.ReviewerDetailView.as_view(), name='reviewer_detail'),
    path('reviewers/availability/', views.ReviewerAvailabilityView.as_view(), name='reviewer_availability'),
]