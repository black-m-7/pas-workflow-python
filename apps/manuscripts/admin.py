"""
Django Admin configuration for Manuscript models.

This module provides comprehensive admin interfaces for managing manuscripts,
authors, files, and keywords with proper filtering and search capabilities.
"""

from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import (
    Manuscript,
    ManuscriptAuthor,
    ManuscriptFile,
    ManuscriptKeyword
)


class ManuscriptAuthorInline(admin.TabularInline):
    """Inline admin for manuscript authors."""
    model = ManuscriptAuthor
    extra = 1
    min_num = 1
    fields = (
        'order', 'first_name', 'last_name', 'email', 
        'institution', 'is_corresponding', 'orcid'
    )
    ordering = ['order']


class ManuscriptFileInline(admin.TabularInline):
    """Inline admin for manuscript files."""
    model = ManuscriptFile
    extra = 0
    fields = (
        'file_type', 'original_filename', 'file_size', 
        'uploaded_by', 'uploaded_at'
    )
    readonly_fields = ('uploaded_at', 'file_size')
    
    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('uploaded_by')


class ManuscriptKeywordInline(admin.TabularInline):
    """Inline admin for manuscript keywords."""
    model = ManuscriptKeyword
    extra = 3
    fields = ('keyword', 'keyword_type', 'confidence_score')


@admin.register(Manuscript)
class ManuscriptAdmin(admin.ModelAdmin):
    """Admin interface for Manuscript model."""
    
    # Display configuration
    list_display = [
        'tracking_id_link',
        'title_truncated',
        'primary_contact',
        'status_colored',
        'manuscript_type',
        'submitted_at',
        'deadline',
        'priority',
        'author_count',
        'file_count',
    ]
    
    list_filter = [
        'status',
        'manuscript_type',
        'priority',
        'research_area',
        'submitted_at',
        'has_supplementary_files',
        'has_ethics_statement',
    ]
    
    search_fields = [
        'tracking_id',
        'title',
        'abstract',
        'primary_contact__first_name',
        'primary_contact__last_name',
        'primary_contact__email',
        'authors__first_name',
        'authors__last_name',
        'authors__email',
    ]
    
    # Fieldset organization
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'tracking_id',
                'title',
                'short_title',
                'abstract',
                'manuscript_type',
            )
        }),
        ('Authors & Contact', {
            'fields': (
                'primary_contact',
                'corresponding_author_email',
            )
        }),
        ('Research Classification', {
            'fields': (
                'research_area',
                'subject_classification',
            )
        }),
        ('Content Metadata', {
            'fields': (
                ('word_count', 'page_count'),
                ('figure_count', 'table_count'),
            ),
            'classes': ('collapse',)
        }),
        ('Status & Workflow', {
            'fields': (
                'status',
                'priority',
                'deadline',
                'version',
                'revision_count',
            )
        }),
        ('Supplementary Information', {
            'fields': (
                'has_supplementary_files',
                'has_data_availability',
                'has_ethics_statement',
                'funding_info',
            ),
            'classes': ('collapse',)
        }),
        ('Decision & Publication', {
            'fields': (
                'decision_date',
                'decision_notes',
                'published_date',
                'doi',
                ('volume', 'issue'),
                ('first_page', 'last_page'),
            ),
            'classes': ('collapse',)
        }),
        ('Performance Metrics', {
            'fields': (
                'total_processing_days',
            ),
            'classes': ('collapse',)
        }),
    )
    
    # Read-only fields
    readonly_fields = [
        'submitted_at',
        'last_modified',
        'total_processing_days',
    ]
    
    # Inline models
    inlines = [
        ManuscriptAuthorInline,
        ManuscriptKeywordInline,
        ManuscriptFileInline,
    ]
    
    # Ordering and pagination
    ordering = ['-submitted_at']
    list_per_page = 25
    
    # Date hierarchy
    date_hierarchy = 'submitted_at'
    
    # Actions
    actions = [
        'mark_as_submitted',
        'mark_as_je_assessment',
        'mark_as_published',
        'export_selected_manuscripts',
    ]
    
    def get_queryset(self, request):
        """Optimize queryset with annotations and select_related."""
        return super().get_queryset(request).select_related(
            'primary_contact'
        ).annotate(
            author_count=Count('authors'),
            file_count=Count('files'),
        )
    
    def tracking_id_link(self, obj):
        """Return clickable tracking ID link."""
        url = reverse('admin:manuscripts_manuscript_change', args=[obj.pk])
        return format_html('<a href="{}">{}</a>', url, obj.tracking_id)
    tracking_id_link.short_description = 'Tracking ID'
    tracking_id_link.admin_order_field = 'tracking_id'
    
    def title_truncated(self, obj):
        """Return truncated title for list display."""
        return obj.title[:50] + "..." if len(obj.title) > 50 else obj.title
    title_truncated.short_description = 'Title'
    title_truncated.admin_order_field = 'title'
    
    def status_colored(self, obj):
        """Return colored status display."""
        colors = {
            'submitted': '#3b82f6',
            'je_assessment': '#f59e0b',
            'se_evaluation': '#f59e0b',
            'reviewer_assignment': '#f59e0b',
            'external_review': '#f59e0b',
            'author_revision': '#8b5cf6',
            'final_decision': '#06b6d4',
            'published': '#10b981',
            'rejected': '#ef4444',
        }
        color = colors.get(obj.status, '#6b7280')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_colored.short_description = 'Status'
    status_colored.admin_order_field = 'status'
    
    def author_count(self, obj):
        """Return number of authors."""
        return obj.author_count
    author_count.short_description = 'Authors'
    
    def file_count(self, obj):
        """Return number of files."""
        return obj.file_count
    file_count.short_description = 'Files'
    
    # Custom actions
    def mark_as_submitted(self, request, queryset):
        """Mark selected manuscripts as submitted."""
        updated = queryset.update(status='submitted')
        self.message_user(request, f'{updated} manuscripts marked as submitted.')
    mark_as_submitted.short_description = "Mark selected manuscripts as submitted"
    
    def mark_as_je_assessment(self, request, queryset):
        """Mark selected manuscripts as under journal editor assessment."""
        updated = queryset.update(status='je_assessment')
        self.message_user(request, f'{updated} manuscripts marked for JE assessment.')
    mark_as_je_assessment.short_description = "Mark for Journal Editor assessment"
    
    def mark_as_published(self, request, queryset):
        """Mark selected manuscripts as published."""
        updated = queryset.update(
            status='published',
            published_date=timezone.now()
        )
        self.message_user(request, f'{updated} manuscripts marked as published.')
    mark_as_published.short_description = "Mark selected manuscripts as published"


@admin.register(ManuscriptAuthor)
class ManuscriptAuthorAdmin(admin.ModelAdmin):
    """Admin interface for ManuscriptAuthor model."""
    
    list_display = [
        'manuscript_link',
        'full_name',
        'email',
        'institution',
        'order',
        'is_corresponding',
        'orcid',
    ]
    
    list_filter = [
        'is_corresponding',
        'institution',
        'manuscript__status',
    ]
    
    search_fields = [
        'first_name',
        'last_name',
        'email',
        'institution',
        'orcid',
        'manuscript__title',
        'manuscript__tracking_id',
    ]
    
    ordering = ['manuscript', 'order']
    list_per_page = 50
    
    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('manuscript')
    
    def manuscript_link(self, obj):
        """Return clickable manuscript link."""
        url = reverse('admin:manuscripts_manuscript_change', args=[obj.manuscript.pk])
        return format_html('<a href="{}">{}</a>', url, obj.manuscript.tracking_id)
    manuscript_link.short_description = 'Manuscript'
    manuscript_link.admin_order_field = 'manuscript__tracking_id'
    
    def full_name(self, obj):
        """Return author's full name."""
        return obj.get_full_name()
    full_name.short_description = 'Name'
    full_name.admin_order_field = 'last_name'


@admin.register(ManuscriptFile)
class ManuscriptFileAdmin(admin.ModelAdmin):
    """Admin interface for ManuscriptFile model."""
    
    list_display = [
        'manuscript_link',
        'original_filename',
        'file_type',
        'file_size_display',
        'uploaded_by',
        'uploaded_at',
        'is_processed',
    ]
    
    list_filter = [
        'file_type',
        'is_processed',
        'is_public',
        'uploaded_at',
        'manuscript__status',
    ]
    
    search_fields = [
        'original_filename',
        'stored_filename',
        'manuscript__title',
        'manuscript__tracking_id',
        'uploaded_by__first_name',
        'uploaded_by__last_name',
    ]
    
    readonly_fields = [
        'file_hash',
        'file_size',
        'file_extension',
        'stored_filename',
        'uploaded_at',
    ]
    
    ordering = ['-uploaded_at']
    list_per_page = 50
    
    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related(
            'manuscript',
            'uploaded_by'
        )
    
    def manuscript_link(self, obj):
        """Return clickable manuscript link."""
        url = reverse('admin:manuscripts_manuscript_change', args=[obj.manuscript.pk])
        return format_html('<a href="{}">{}</a>', url, obj.manuscript.tracking_id)
    manuscript_link.short_description = 'Manuscript'
    manuscript_link.admin_order_field = 'manuscript__tracking_id'
    
    def file_size_display(self, obj):
        """Return human-readable file size."""
        return obj.get_file_size_display()
    file_size_display.short_description = 'Size'
    file_size_display.admin_order_field = 'file_size'


@admin.register(ManuscriptKeyword)
class ManuscriptKeywordAdmin(admin.ModelAdmin):
    """Admin interface for ManuscriptKeyword model."""
    
    list_display = [
        'keyword',
        'manuscript_link',
        'keyword_type',
        'confidence_score',
        'created_by',
        'created_at',
    ]
    
    list_filter = [
        'keyword_type',
        'created_at',
        'manuscript__status',
    ]
    
    search_fields = [
        'keyword',
        'manuscript__title',
        'manuscript__tracking_id',
        'created_by__first_name',
        'created_by__last_name',
    ]
    
    ordering = ['keyword']
    list_per_page = 100
    
    # Custom actions
    actions = ['merge_keywords', 'export_keyword_statistics']
    
    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related(
            'manuscript',
            'created_by'
        )
    
    def manuscript_link(self, obj):
        """Return clickable manuscript link."""
        url = reverse('admin:manuscripts_manuscript_change', args=[obj.manuscript.pk])
        return format_html('<a href="{}">{}</a>', url, obj.manuscript.tracking_id)
    manuscript_link.short_description = 'Manuscript'
    manuscript_link.admin_order_field = 'manuscript__tracking_id'
    
    def merge_keywords(self, request, queryset):
        """Merge selected keywords (placeholder for future implementation)."""
        self.message_user(request, f'Keyword merge functionality to be implemented.')
    merge_keywords.short_description = "Merge selected keywords"
    
    def export_keyword_statistics(self, request, queryset):
        """Export keyword statistics (placeholder for future implementation)."""
        self.message_user(request, f'Keyword statistics export to be implemented.')
    export_keyword_statistics.short_description = "Export keyword statistics"


# Customize the admin site header and title
admin.site.site_header = "PAS Manuscript Workflow System"
admin.site.site_title = "PAS Admin"
admin.site.index_title = "Manuscript Management System"