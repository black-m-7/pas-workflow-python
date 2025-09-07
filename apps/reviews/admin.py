"""
Django admin configuration for Review models.

This module configures the Django admin interface for all review-related models,
providing comprehensive management capabilities for the peer review system.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import (
    ReviewCriteria, ReviewTemplate, ReviewTemplateCriteria,
    ReviewAssignment, Review, ReviewCriteriaScore,
    ReviewFile, ReviewerPerformance
)


class ReviewTemplateCriteriaInline(admin.TabularInline):
    """Inline admin for managing criteria within review templates."""
    model = ReviewTemplateCriteria
    extra = 1
    ordering = ['order']
    fields = ['criteria', 'order', 'is_required', 'is_active', 'custom_instructions']


class ReviewCriteriaScoreInline(admin.TabularInline):
    """Inline admin for managing criteria scores within reviews."""
    model = ReviewCriteriaScore
    extra = 0
    readonly_fields = ['get_weighted_score']
    fields = ['criteria', 'score', 'comments', 'confidence', 'get_weighted_score']
    
    def get_weighted_score(self, obj):
        """Display calculated weighted score."""
        if obj.pk:
            return f"{obj.get_weighted_score():.1f}"
        return "-"
    get_weighted_score.short_description = "Weighted Score"


class ReviewFileInline(admin.TabularInline):
    """Inline admin for managing review files."""
    model = ReviewFile
    extra = 0
    readonly_fields = ['file_hash', 'get_file_size_display', 'uploaded_at']
    fields = ['file_type', 'original_filename', 'description', 'is_confidential', 'get_file_size_display', 'uploaded_at']
    
    def get_file_size_display(self, obj):
        """Display human-readable file size."""
        if obj.pk:
            return obj.get_file_size_display()
        return "-"
    get_file_size_display.short_description = "File Size"


@admin.register(ReviewCriteria)
class ReviewCriteriaAdmin(admin.ModelAdmin):
    """Admin configuration for ReviewCriteria model."""
    
    list_display = [
        'name', 'category', 'scoring_scale', 'score_range', 
        'weight', 'is_required', 'is_active', 'usage_count'
    ]
    list_filter = ['category', 'scoring_scale', 'is_required', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['category', 'name']
    readonly_fields = ['usage_count', 'created_at', 'updated_at']
    
    fieldsets = [
        ('Basic Information', {
            'fields': ['name', 'description', 'category']
        }),
        ('Scoring Configuration', {
            'fields': ['scoring_scale', 'min_score', 'max_score', 'weight']
        }),
        ('Settings', {
            'fields': ['is_required', 'is_active', 'allows_comments']
        }),
        ('Metadata', {
            'fields': ['usage_count', 'created_by', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def score_range(self, obj):
        """Display score range."""
        return obj.get_score_range_display()
    score_range.short_description = "Score Range"
    
    def save_model(self, request, obj, form, change):
        """Set created_by when creating new criteria."""
        if not change:  # Creating new object
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(ReviewTemplate)
class ReviewTemplateAdmin(admin.ModelAdmin):
    """Admin configuration for ReviewTemplate model."""
    
    list_display = [
        'name', 'template_type', 'is_active', 'is_default',
        'estimated_time_hours', 'usage_count', 'criteria_count'
    ]
    list_filter = ['template_type', 'is_active', 'is_default']
    search_fields = ['name', 'description']
    ordering = ['template_type', 'name']
    readonly_fields = ['usage_count', 'created_at', 'updated_at', 'calculate_max_score']
    inlines = [ReviewTemplateCriteriaInline]
    
    fieldsets = [
        ('Basic Information', {
            'fields': ['name', 'description', 'template_type']
        }),
        ('Configuration', {
            'fields': ['instructions', 'estimated_time_hours', 'version']
        }),
        ('Settings', {
            'fields': ['is_active', 'is_default', 'requires_files', 'allows_anonymous']
        }),
        ('Metadata', {
            'fields': ['usage_count', 'calculate_max_score', 'created_by', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def criteria_count(self, obj):
        """Display number of criteria in template."""
        return obj.criteria.count()
    criteria_count.short_description = "Criteria Count"
    
    def calculate_max_score(self, obj):
        """Display maximum possible score for template."""
        if obj.pk:
            return f"{obj.calculate_max_score():.1f}"
        return "-"
    calculate_max_score.short_description = "Max Score"
    
    def save_model(self, request, obj, form, change):
        """Set created_by when creating new template."""
        if not change:  # Creating new object
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(ReviewAssignment)
class ReviewAssignmentAdmin(admin.ModelAdmin):
    """Admin configuration for ReviewAssignment model."""
    
    list_display = [
        'manuscript_title', 'reviewer_name', 'status', 'priority',
        'ai_match_score', 'assigned_at', 'response_deadline', 'review_deadline',
        'days_until_deadline', 'reminder_count'
    ]
    list_filter = [
        'status', 'priority', 'assigned_at', 'response_deadline', 'review_deadline'
    ]
    search_fields = [
        'manuscript__title', 'manuscript__tracking_id',
        'reviewer__first_name', 'reviewer__last_name', 'reviewer__email'
    ]
    ordering = ['-assigned_at']
    readonly_fields = [
        'assigned_at', 'days_to_complete', 'quality_score', 'timeliness_score',
        'get_days_until_deadline', 'is_overdue'
    ]
    
    fieldsets = [
        ('Assignment Details', {
            'fields': ['manuscript', 'reviewer', 'assigned_by', 'status', 'priority']
        }),
        ('AI Matching', {
            'fields': ['ai_match_score', 'ai_match_reasoning'],
            'classes': ['collapse']
        }),
        ('Deadlines', {
            'fields': ['response_deadline', 'review_deadline', 'get_days_until_deadline', 'is_overdue']
        }),
        ('Response Tracking', {
            'fields': ['invitation_sent_at', 'accepted_at', 'declined_at', 'decline_reason', 'decline_notes'],
            'classes': ['collapse']
        }),
        ('Completion', {
            'fields': ['completed_at', 'days_to_complete', 'quality_score', 'timeliness_score'],
            'classes': ['collapse']
        }),
        ('Reminders', {
            'fields': ['reminder_count', 'last_reminder_sent'],
            'classes': ['collapse']
        }),
        ('Replacement', {
            'fields': ['replaced_by', 'replacement_reason'],
            'classes': ['collapse']
        })
    ]
    
    def manuscript_title(self, obj):
        """Display manuscript title and tracking ID."""
        return f"[{obj.manuscript.tracking_id}] {obj.manuscript.title[:50]}..."
    manuscript_title.short_description = "Manuscript"
    
    def reviewer_name(self, obj):
        """Display reviewer name."""
        return obj.reviewer.get_full_name()
    reviewer_name.short_description = "Reviewer"
    
    def days_until_deadline(self, obj):
        """Display days until deadline with color coding."""
        days = obj.get_days_until_deadline()
        if days is None:
            return "-"
        
        if days < 0:
            return format_html('<span style="color: red;">Overdue</span>')
        elif days <= 3:
            return format_html('<span style="color: orange;">{} days</span>', days)
        else:
            return f"{days} days"
    days_until_deadline.short_description = "Days to Deadline"
    
    def get_days_until_deadline(self, obj):
        """Readonly field for days until deadline."""
        return obj.get_days_until_deadline()
    get_days_until_deadline.short_description = "Days Until Deadline"
    
    def is_overdue(self, obj):
        """Readonly field for overdue status."""
        return obj.is_overdue()
    is_overdue.short_description = "Is Overdue"
    is_overdue.boolean = True
    
    actions = ['send_reminder', 'mark_overdue']
    
    def send_reminder(self, request, queryset):
        """Send reminder emails to reviewers."""
        count = 0
        for assignment in queryset:
            if assignment.status in ['invited', 'accepted', 'in_progress']:
                assignment.send_reminder()
                count += 1
        
        self.message_user(request, f"Sent reminders to {count} reviewers.")
    send_reminder.short_description = "Send reminder emails"
    
    def mark_overdue(self, request, queryset):
        """Mark assignments as overdue."""
        count = queryset.filter(
            status__in=['invited', 'accepted', 'in_progress']
        ).update(status='overdue')
        
        self.message_user(request, f"Marked {count} assignments as overdue.")
    mark_overdue.short_description = "Mark as overdue"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Admin configuration for Review model."""
    
    list_display = [
        'manuscript_title', 'reviewer_name', 'recommendation', 'overall_score',
        'confidence_level', 'completeness_score', 'word_count', 'is_draft', 'submitted_at'
    ]
    list_filter = [
        'recommendation', 'confidence_level', 'is_draft', 'is_anonymous',
        'submitted_at', 'requires_statistics_review', 'requires_ethics_review'
    ]
    search_fields = [
        'assignment__manuscript__title', 'assignment__manuscript__tracking_id',
        'assignment__reviewer__first_name', 'assignment__reviewer__last_name'
    ]
    ordering = ['-submitted_at']
    readonly_fields = [
        'completeness_score', 'word_count', 'overall_score',
        'submitted_at', 'last_modified', 'get_scores_summary'
    ]
    inlines = [ReviewCriteriaScoreInline, ReviewFileInline]
    
    fieldsets = [
        ('Review Assignment', {
            'fields': ['assignment', 'template']
        }),
        ('Overall Assessment', {
            'fields': ['recommendation', 'confidence_level', 'overall_score', 'get_scores_summary']
        }),
        ('Review Content', {
            'fields': ['summary', 'strengths', 'weaknesses']
        }),
        ('Comments', {
            'fields': ['comments_to_authors', 'confidential_comments']
        }),
        ('Detailed Feedback', {
            'fields': ['methodology_comments', 'results_comments', 'discussion_comments'],
            'classes': ['collapse']
        }),
        ('Individual Scores', {
            'fields': ['originality_score', 'methodology_score', 'clarity_score', 'significance_score'],
            'classes': ['collapse']
        }),
        ('Recommendations', {
            'fields': ['requires_statistics_review', 'requires_ethics_review', 'requires_language_editing'],
            'classes': ['collapse']
        }),
        ('Conflicts & Anonymity', {
            'fields': ['is_anonymous', 'has_conflicts', 'conflict_details'],
            'classes': ['collapse']
        }),
        ('Metadata', {
            'fields': ['completeness_score', 'word_count', 'is_draft', 'version', 'submitted_at', 'last_modified'],
            'classes': ['collapse']
        })
    ]
    
    def manuscript_title(self, obj):
        """Display manuscript title and tracking ID."""
        return f"[{obj.assignment.manuscript.tracking_id}] {obj.assignment.manuscript.title[:40]}..."
    manuscript_title.short_description = "Manuscript"
    
    def reviewer_name(self, obj):
        """Display reviewer name."""
        return obj.assignment.reviewer.get_full_name()
    reviewer_name.short_description = "Reviewer"
    
    def get_scores_summary(self, obj):
        """Display summary of all scores."""
        if obj.pk:
            scores = obj.get_scores_summary()
            if scores:
                return ", ".join([f"{k}: {v}" for k, v in scores.items()])
        return "-"
    get_scores_summary.short_description = "Individual Scores"
    
    actions = ['finalize_reviews', 'mark_as_draft']
    
    def finalize_reviews(self, request, queryset):
        """Finalize selected draft reviews."""
        count = 0
        for review in queryset.filter(is_draft=True):
            review.finalize_review()
            count += 1
        
        self.message_user(request, f"Finalized {count} reviews.")
    finalize_reviews.short_description = "Finalize selected reviews"
    
    def mark_as_draft(self, request, queryset):
        """Mark selected reviews as draft."""
        count = queryset.update(is_draft=True)
        self.message_user(request, f"Marked {count} reviews as draft.")
    mark_as_draft.short_description = "Mark as draft"


@admin.register(ReviewerPerformance)
class ReviewerPerformanceAdmin(admin.ModelAdmin):
    """Admin configuration for ReviewerPerformance model."""
    
    list_display = [
        'reviewer_name', 'overall_rating', 'total_assignments', 'completed_reviews',
        'completion_rate_percent', 'on_time_rate_percent', 'average_quality_score',
        'last_assignment_date'
    ]
    list_filter = ['overall_rating', 'last_assignment_date']
    search_fields = [
        'reviewer__first_name', 'reviewer__last_name', 'reviewer__email'
    ]
    ordering = ['-average_quality_score', '-completion_rate']
    readonly_fields = [
        'total_assignments', 'completed_reviews', 'declined_reviews', 'overdue_reviews',
        'average_completion_days', 'average_quality_score', 'average_timeliness_score',
        'completion_rate', 'on_time_rate', 'decline_rate',
        'last_assignment_date', 'last_completed_review', 'last_updated'
    ]
    
    fieldsets = [
        ('Reviewer', {
            'fields': ['reviewer', 'overall_rating']
        }),
        ('Statistics', {
            'fields': ['total_assignments', 'completed_reviews', 'declined_reviews', 'overdue_reviews']
        }),
        ('Performance Metrics', {
            'fields': [
                'completion_rate', 'on_time_rate', 'decline_rate',
                'average_completion_days', 'average_quality_score', 'average_timeliness_score'
            ]
        }),
        ('Recent Activity', {
            'fields': ['last_assignment_date', 'last_completed_review']
        }),
        ('Expertise', {
            'fields': ['review_areas'],
            'classes': ['collapse']
        }),
        ('Metadata', {
            'fields': ['last_updated'],
            'classes': ['collapse']
        })
    ]
    
    def reviewer_name(self, obj):
        """Display reviewer name with rating color."""
        color_class = obj.get_rating_color_class()
        name = obj.reviewer.get_full_name()
        return format_html('<span class="{}">{}</span>', color_class, name)
    reviewer_name.short_description = "Reviewer"
    
    def completion_rate_percent(self, obj):
        """Display completion rate as percentage."""
        return f"{obj.completion_rate * 100:.1f}%"
    completion_rate_percent.short_description = "Completion Rate"
    
    def on_time_rate_percent(self, obj):
        """Display on-time rate as percentage."""
        return f"{obj.on_time_rate * 100:.1f}%"
    on_time_rate_percent.short_description = "On-Time Rate"
    
    actions = ['update_performance_metrics']
    
    def update_performance_metrics(self, request, queryset):
        """Update performance metrics for selected reviewers."""
        count = 0
        for performance in queryset:
            performance.update_metrics()
            count += 1
        
        self.message_user(request, f"Updated performance metrics for {count} reviewers.")
    update_performance_metrics.short_description = "Update performance metrics"