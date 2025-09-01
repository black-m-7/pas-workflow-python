"""
Django admin configuration for PAS User models.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import User, UserProfile, UserActivityLog, LoginAttempt


class UserProfileInline(admin.StackedInline):
    """Inline admin for UserProfile."""
    model = UserProfile
    can_delete = False
    verbose_name_plural = "Profile Information"
    fields = (
        'bio', 'website', 'orcid', 'google_scholar', 'linkedin', 'avatar'
    )


class UserActivityLogInline(admin.TabularInline):
    """Inline admin for UserActivityLog - read only."""
    model = UserActivityLog
    extra = 0
    can_delete = False
    readonly_fields = ('action', 'description', 'ip_address', 'user_agent', 'timestamp')
    fields = ('timestamp', 'action', 'description', 'ip_address')
    
    def has_add_permission(self, request, obj):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Custom admin for User model with role-based fields."""
    
    inlines = [UserProfileInline, UserActivityLogInline]
    
    # List display
    list_display = (
        'username', 'email', 'get_full_name', 'role', 'institution', 
        'is_available', 'email_verified', 'profile_completed', 
        'last_activity', 'is_active', 'is_staff'
    )
    
    # Filters
    list_filter = (
        'role', 'is_available', 'email_verified', 'profile_completed',
        'is_active', 'is_staff', 'is_superuser', 'date_joined', 'last_login',
        'notification_frequency'
    )
    
    # Search
    search_fields = (
        'username', 'email', 'first_name', 'last_name', 'institution',
        'department', 'position', 'expertise_keywords', 'research_areas'
    )
    
    # Ordering
    ordering = ('-date_joined',)
    
    # Fields organization
    fieldsets = (
        ('Authentication', {
            'fields': ('username', 'password')
        }),
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'email', 'phone')
        }),
        ('Professional Information', {
            'fields': (
                'role', 'institution', 'department', 'position',
                'expertise_keywords', 'research_areas'
            )
        }),
        ('Availability & Preferences', {
            'fields': (
                'is_available', 'max_concurrent_reviews',
                'email_notifications', 'notification_frequency'
            )
        }),
        ('Status & Verification', {
            'fields': (
                'profile_completed', 'email_verified', 'last_activity'
            )
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
            'classes': ('collapse',)
        }),
        ('Important Dates', {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',)
        }),
    )
    
    # Add user fields
    add_fieldsets = (
        ('Required Information', {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'role')
        }),
        ('Optional Information', {
            'classes': ('wide',),
            'fields': ('first_name', 'last_name', 'institution')
        }),
    )
    
    # Read-only fields
    readonly_fields = ('last_activity', 'date_joined', 'last_login')
    
    # Custom methods for list display
    def get_full_name(self, obj):
        """Display user's full name."""
        full_name = obj.get_full_name()
        return full_name if full_name != obj.username else '-'
    get_full_name.short_description = 'Full Name'
    
    def get_current_reviews(self, obj):
        """Display current review count for reviewers."""
        if obj.role in ['reviewer', 'section_editor']:
            count = obj.current_review_count()
            color = 'red' if count >= obj.max_concurrent_reviews else 'green'
            return format_html(
                '<span style="color: {};">{}/{}</span>',
                color, count, obj.max_concurrent_reviews
            )
        return '-'
    get_current_reviews.short_description = 'Reviews (Current/Max)'
    
    # Actions
    actions = ['make_available', 'make_unavailable', 'verify_email', 'mark_profile_complete']
    
    def make_available(self, request, queryset):
        """Mark selected users as available."""
        updated = queryset.update(is_available=True)
        self.message_user(
            request,
            f'{updated} user(s) marked as available.'
        )
    make_available.short_description = 'Mark selected users as available'
    
    def make_unavailable(self, request, queryset):
        """Mark selected users as unavailable."""
        updated = queryset.update(is_available=False)
        self.message_user(
            request,
            f'{updated} user(s) marked as unavailable.'
        )
    make_unavailable.short_description = 'Mark selected users as unavailable'
    
    def verify_email(self, request, queryset):
        """Mark selected users' emails as verified."""
        updated = queryset.update(email_verified=True)
        self.message_user(
            request,
            f'{updated} user email(s) verified.'
        )
    verify_email.short_description = 'Verify selected user emails'
    
    def mark_profile_complete(self, request, queryset):
        """Mark selected user profiles as complete."""
        updated = queryset.update(profile_completed=True)
        self.message_user(
            request,
            f'{updated} user profile(s) marked as complete.'
        )
    mark_profile_complete.short_description = 'Mark selected profiles as complete'


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Admin for UserProfile model."""
    
    list_display = ('user', 'has_bio', 'has_orcid', 'has_website', 'created_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name', 'bio')
    
    fields = (
        'user', 'bio', 'website', 'orcid', 'google_scholar', 'linkedin', 'avatar',
        'created_at', 'updated_at'
    )
    readonly_fields = ('created_at', 'updated_at')
    
    def has_bio(self, obj):
        """Check if profile has bio."""
        return bool(obj.bio)
    has_bio.boolean = True
    has_bio.short_description = 'Has Bio'
    
    def has_orcid(self, obj):
        """Check if profile has ORCID."""
        return bool(obj.orcid)
    has_orcid.boolean = True
    has_orcid.short_description = 'Has ORCID'
    
    def has_website(self, obj):
        """Check if profile has website."""
        return bool(obj.website)
    has_website.boolean = True
    has_website.short_description = 'Has Website'


@admin.register(UserActivityLog)
class UserActivityLogAdmin(admin.ModelAdmin):
    """Admin for UserActivityLog model."""
    
    list_display = ('user', 'action', 'timestamp', 'ip_address')
    list_filter = ('action', 'timestamp')
    search_fields = ('user__username', 'user__email', 'action', 'description')
    readonly_fields = ('user', 'action', 'description', 'ip_address', 'user_agent', 'timestamp')
    
    # Make it read-only
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    """Admin for LoginAttempt model."""
    
    list_display = ('username', 'ip_address', 'success', 'failure_reason', 'timestamp')
    list_filter = ('success', 'failure_reason', 'timestamp')
    search_fields = ('username', 'ip_address')
    readonly_fields = ('username', 'ip_address', 'user_agent', 'success', 'failure_reason', 'timestamp')
    
    # Make it read-only
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
    
    def get_queryset(self, request):
        """Limit queryset to recent attempts to improve performance."""
        from django.utils import timezone
        from datetime import timedelta
        
        qs = super().get_queryset(request)
        # Show only attempts from last 30 days by default
        cutoff_date = timezone.now() - timedelta(days=30)
        return qs.filter(timestamp__gte=cutoff_date)


# Customize admin site headers
admin.site.site_header = 'PAS Manuscript Workflow System'
admin.site.site_title = 'PAS Admin'
admin.site.index_title = 'Administration Dashboard'
