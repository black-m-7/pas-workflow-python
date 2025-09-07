"""
Django admin configuration for workflow models.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count, Avg
from django.utils import timezone

from .models import (
    WorkflowTemplate,
    WorkflowStep,
    WorkflowHistory,
    WorkflowPerformanceMetrics
)


@admin.register(WorkflowTemplate)
class WorkflowTemplateAdmin(admin.ModelAdmin):
    """Admin interface for WorkflowTemplate model."""
    
    list_display = [
        'name', 'template_type', 'is_active', 'is_default',
        'total_estimated_days', 'min_reviewers_required',
        'created_by', 'created_at'
    ]
    
    list_filter = [
        'template_type', 'is_active', 'is_default',
        'require_statistical_review', 'require_ethics_review',
        'created_at'
    ]
    
    search_fields = ['name', 'description']
    
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'template_type', 'description', 'is_active', 'is_default')
        }),
        ('Manuscript Types', {
            'fields': ('applicable_manuscript_types',)
        }),
        ('Deadline Configuration', {
            'fields': (
                'je_assessment_days', 'se_evaluation_days', 'reviewer_assignment_days',
                'external_review_days', 'author_revision_days', 'final_decision_days'
            )
        }),
        ('Quality Requirements', {
            'fields': ('min_reviewers_required', 'require_statistical_review', 'require_ethics_review')
        }),
        ('Advanced Configuration', {
            'fields': ('steps_configuration',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def total_estimated_days(self, obj):
        """Display total estimated processing time."""
        return f"{obj.get_total_estimated_days()} days"
    total_estimated_days.short_description = "Total Est. Days"
    
    def save_model(self, request, obj, form, change):
        """Set created_by on new objects."""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class WorkflowStepInline(admin.TabularInline):
    """Inline admin for workflow steps."""
    
    model = WorkflowStep
    fields = ['step_order', 'step_type', 'status', 'assigned_to', 'deadline', 'actual_duration_days']
    readonly_fields = ['step_order', 'actual_duration_days']
    extra = 0
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(WorkflowStep)
class WorkflowStepAdmin(admin.ModelAdmin):
    """Admin interface for WorkflowStep model."""
    
    list_display = [
        'manuscript_tracking_id', 'step_order', 'step_type', 'status',
        'assigned_to', 'deadline_status', 'duration_display', 'created_at'
    ]
    
    list_filter = [
        'step_type', 'status', 'priority', 'is_automated',
        'created_at', 'deadline'
    ]
    
    search_fields = [
        'manuscript__tracking_id', 'manuscript__title',
        'assigned_to__username', 'assigned_to__email',
        'outcome'
    ]
    
    readonly_fields = [
        'created_at', 'updated_at', 'actual_duration_days',
        'progress_percentage', 'days_until_deadline_display'
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('manuscript', 'workflow_template', 'step_type', 'step_order', 'status', 'priority')
        }),
        ('Assignment', {
            'fields': ('assigned_to', 'assigned_group')
        }),
        ('Timing', {
            'fields': ('deadline', 'started_at', 'completed_at', 'estimated_duration_days')
        }),
        ('Outcome and Data', {
            'fields': ('outcome', 'outcome_data', 'step_data')
        }),
        ('Notes', {
            'fields': ('notes', 'public_notes')
        }),
        ('Automation', {
            'fields': ('is_automated', 'auto_advance'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at', 'actual_duration_days', 'progress_percentage'),
            'classes': ('collapse',)
        })
    )
    
    actions = ['mark_completed', 'extend_deadline_7_days', 'mark_overdue']
    
    def manuscript_tracking_id(self, obj):
        """Display manuscript tracking ID with link."""
        url = reverse('admin:manuscripts_manuscript_change', args=[obj.manuscript.pk])
        return format_html('<a href="{}">{}</a>', url, obj.manuscript.tracking_id)
    manuscript_tracking_id.short_description = "Manuscript"
    manuscript_tracking_id.admin_order_field = 'manuscript__tracking_id'
    
    def deadline_status(self, obj):
        """Display deadline status with color coding."""
        if obj.status in ['completed', 'skipped']:
            return format_html('<span style="color: green;">Completed</span>')
        elif obj.is_overdue():
            days_overdue = obj.days_overdue()
            return format_html('<span style="color: red;">Overdue ({} days)</span>', days_overdue)
        else:
            days_left = obj.days_until_deadline()
            if days_left <= 2:
                color = 'red'
            elif days_left <= 5:
                color = 'orange'
            else:
                color = 'green'
            return format_html('<span style="color: {};">{} days left</span>', color, days_left)
    deadline_status.short_description = "Deadline Status"
    
    def duration_display(self, obj):
        """Display step duration."""
        duration = obj.get_duration_days()
        if duration:
            return f"{duration} days"
        return "-"
    duration_display.short_description = "Duration"
    
    def progress_percentage(self, obj):
        """Display progress percentage."""
        return f"{obj.get_progress_percentage():.0f}%"
    progress_percentage.short_description = "Progress"
    
    def days_until_deadline_display(self, obj):
        """Display days until deadline."""
        if obj.status in ['completed', 'skipped']:
            return "N/A"
        elif obj.is_overdue():
            return format_html('<span style="color: red;">Overdue by {} days</span>', obj.days_overdue())
        else:
            return f"{obj.days_until_deadline()} days"
    days_until_deadline_display.short_description = "Days Until Deadline"
    
    def mark_completed(self, request, queryset):
        """Admin action to mark steps as completed."""
        updated = 0
        for step in queryset:
            if step.status in ['active', 'overdue']:
                step.complete_step(outcome='admin_completed', user=request.user)
                updated += 1
        
        self.message_user(
            request,
            f'{updated} steps were successfully marked as completed.',
        )
    mark_completed.short_description = "Mark selected steps as completed"
    
    def extend_deadline_7_days(self, request, queryset):
        """Admin action to extend deadline by 7 days."""
        from .services import WorkflowService
        updated = 0
        
        for step in queryset:
            if step.status in ['active', 'pending', 'overdue']:
                new_deadline = step.deadline + timezone.timedelta(days=7)
                WorkflowService.extend_deadline(
                    step, new_deadline, "Extended by admin", request.user
                )
                updated += 1
        
        self.message_user(
            request,
            f'{updated} deadlines were successfully extended by 7 days.',
        )
    extend_deadline_7_days.short_description = "Extend deadline by 7 days"
    
    def mark_overdue(self, request, queryset):
        """Admin action to mark steps as overdue."""
        updated = queryset.filter(
            status='active',
            deadline__lt=timezone.now()
        ).update(status='overdue')
        
        self.message_user(
            request,
            f'{updated} steps were marked as overdue.',
        )
    mark_overdue.short_description = "Mark overdue steps"


class WorkflowHistoryInline(admin.TabularInline):
    """Inline admin for workflow history."""
    
    model = WorkflowHistory
    fields = ['timestamp', 'action', 'user', 'outcome', 'notes']
    readonly_fields = ['timestamp']
    extra = 0
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(WorkflowHistory)
class WorkflowHistoryAdmin(admin.ModelAdmin):
    """Admin interface for WorkflowHistory model."""
    
    list_display = [
        'manuscript_tracking_id', 'action', 'user', 'step_type',
        'outcome', 'timestamp'
    ]
    
    list_filter = [
        'action', 'timestamp', 'user'
    ]
    
    search_fields = [
        'manuscript__tracking_id', 'manuscript__title',
        'user__username', 'user__email', 'notes', 'outcome'
    ]
    
    readonly_fields = [
        'manuscript', 'step', 'action', 'user', 'timestamp',
        'previous_status', 'new_status', 'outcome', 'outcome_data',
        'notes', 'public_notes', 'ip_address', 'user_agent', 'metadata'
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('manuscript', 'step', 'action', 'user', 'timestamp')
        }),
        ('Status Change', {
            'fields': ('previous_status', 'new_status', 'outcome', 'outcome_data')
        }),
        ('Notes', {
            'fields': ('notes', 'public_notes')
        }),
        ('Technical Details', {
            'fields': ('ip_address', 'user_agent', 'metadata'),
            'classes': ('collapse',)
        })
    )
    
    def manuscript_tracking_id(self, obj):
        """Display manuscript tracking ID with link."""
        url = reverse('admin:manuscripts_manuscript_change', args=[obj.manuscript.pk])
        return format_html('<a href="{}">{}</a>', url, obj.manuscript.tracking_id)
    manuscript_tracking_id.short_description = "Manuscript"
    manuscript_tracking_id.admin_order_field = 'manuscript__tracking_id'
    
    def step_type(self, obj):
        """Display step type if available."""
        return obj.step.get_step_type_display() if obj.step else "-"
    step_type.short_description = "Step Type"
    step_type.admin_order_field = 'step__step_type'
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(WorkflowPerformanceMetrics)
class WorkflowPerformanceMetricsAdmin(admin.ModelAdmin):
    """Admin interface for WorkflowPerformanceMetrics model."""
    
    list_display = [
        'metric_name', 'metric_type', 'duration_days', 'count_value',
        'manuscript_type', 'measurement_date'
    ]
    
    list_filter = [
        'metric_type', 'manuscript_type', 'user_role',
        'measurement_date'
    ]
    
    search_fields = [
        'metric_name', 'manuscript__tracking_id'
    ]
    
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('manuscript', 'step', 'metric_type', 'metric_name', 'measurement_date')
        }),
        ('Values', {
            'fields': ('duration_days', 'duration_hours', 'count_value', 'percentage_value')
        }),
        ('Context', {
            'fields': ('manuscript_type', 'user_role', 'metadata')
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        """Optimize queryset with related objects."""
        queryset = super().get_queryset(request)
        return queryset.select_related('manuscript', 'step')


# Add workflow steps inline to manuscript admin (if manuscript admin exists)
try:
    from apps.manuscripts.admin import ManuscriptAdmin
    from apps.manuscripts.models import Manuscript
    
    # Remove existing registration if it exists
    if Manuscript in admin.site._registry:
        admin.site.unregister(Manuscript)
    
    # Add workflow inlines to manuscript admin
    ManuscriptAdmin.inlines = getattr(ManuscriptAdmin, 'inlines', []) + [
        WorkflowStepInline, WorkflowHistoryInline
    ]
    
    # Re-register with inlines
    admin.site.register(Manuscript, ManuscriptAdmin)
    
except ImportError:
    # Manuscript admin not available yet
    pass
