"""
Manuscript models for PAS Publication Workflow System.

This module contains all models related to manuscript submission, management,
and tracking through the publication workflow.
"""

from django.db import models
from django.core.validators import (
    FileExtensionValidator, 
    MinLengthValidator, 
    MaxLengthValidator,
    ValidationError
)
from django.utils import timezone
from django.urls import reverse
from django.conf import settings
import uuid
import os
import hashlib
import logging

logger = logging.getLogger('pas')


class Manuscript(models.Model):
    """
    Core manuscript model representing a submitted academic paper.
    
    This model manages the entire lifecycle of a manuscript from initial
    submission through final publication or rejection.
    """
    
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('je_assessment', 'Journal Editor Assessment'),
        ('se_evaluation', 'Section Editor Evaluation'), 
        ('reviewer_assignment', 'Reviewer Assignment'),
        ('external_review', 'External Review'),
        ('author_revision', 'Author Revision'),
        ('final_decision', 'Final Decision'),
        ('published', 'Published'),
        ('rejected', 'Rejected'),
    ]
    
    MANUSCRIPT_TYPE_CHOICES = [
        ('research_article', 'Research Article'),
        ('review_article', 'Review Article'),
        ('short_communication', 'Short Communication'),
        ('technical_note', 'Technical Note'),
        ('case_study', 'Case Study'),
        ('editorial', 'Editorial'),
        ('letter_to_editor', 'Letter to Editor'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    # Basic manuscript information
    tracking_id = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        help_text="Unique tracking identifier for the manuscript"
    )
    
    title = models.CharField(
        max_length=500,
        validators=[MinLengthValidator(10)],
        help_text="Full title of the manuscript"
    )
    
    short_title = models.CharField(
        max_length=100,
        blank=True,
        help_text="Abbreviated title for headers and references"
    )
    
    abstract = models.TextField(
        validators=[
            MinLengthValidator(100),
            MaxLengthValidator(5000)
        ],
        help_text="Complete abstract of the manuscript (100-5000 characters)"
    )
    
    manuscript_type = models.CharField(
        max_length=30,
        choices=MANUSCRIPT_TYPE_CHOICES,
        default='research_article',
        help_text="Type/category of the manuscript"
    )
    
    # Status and workflow
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='submitted',
        db_index=True,
        help_text="Current status in the publication workflow"
    )
    
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='normal',
        help_text="Processing priority for the manuscript"
    )
    
    # Author and contact information
    primary_contact = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='primary_manuscripts',
        help_text="Primary author responsible for correspondence"
    )
    
    corresponding_author_email = models.EmailField(
        blank=True,
        help_text="Email for correspondence (if different from primary contact)"
    )
    
    # Research classification
    research_area = models.CharField(
        max_length=100,
        help_text="Primary research area/discipline"
    )
    
    subject_classification = models.CharField(
        max_length=200,
        blank=True,
        help_text="Subject classification codes (e.g., JEL, MSC)"
    )
    
    # Content metadata
    word_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Total word count of the manuscript"
    )
    
    page_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Total page count of the manuscript"
    )
    
    figure_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of figures in the manuscript"
    )
    
    table_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of tables in the manuscript"
    )
    
    # Supplementary information
    has_supplementary_files = models.BooleanField(
        default=False,
        help_text="Whether manuscript includes supplementary files"
    )
    
    has_data_availability = models.BooleanField(
        default=False,
        help_text="Whether data availability statement is provided"
    )
    
    has_ethics_statement = models.BooleanField(
        default=False,
        help_text="Whether ethics statement is required and provided"
    )
    
    funding_info = models.TextField(
        blank=True,
        help_text="Information about funding sources and grants"
    )
    
    # Workflow tracking
    submitted_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the manuscript was initially submitted"
    )
    
    last_modified = models.DateTimeField(
        auto_now=True,
        help_text="Last time manuscript data was modified"
    )
    
    deadline = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Current workflow step deadline"
    )
    
    # Version control
    version = models.PositiveIntegerField(
        default=1,
        help_text="Current version number of the manuscript"
    )
    
    revision_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of revisions made"
    )
    
    # Decision tracking
    decision_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date of final editorial decision"
    )
    
    decision_notes = models.TextField(
        blank=True,
        help_text="Editorial notes about the decision"
    )
    
    # Publication information
    published_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date of publication (if accepted)"
    )
    
    doi = models.CharField(
        max_length=255,
        blank=True,
        help_text="Digital Object Identifier (if published)"
    )
    
    volume = models.CharField(
        max_length=10,
        blank=True,
        help_text="Journal volume number"
    )
    
    issue = models.CharField(
        max_length=10,
        blank=True,
        help_text="Journal issue number"
    )
    
    first_page = models.CharField(
        max_length=10,
        blank=True,
        help_text="First page number"
    )
    
    last_page = models.CharField(
        max_length=10,
        blank=True,
        help_text="Last page number"
    )
    
    # Performance metrics
    total_processing_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Total days from submission to final decision"
    )
    
    class Meta:
        db_table = 'pas_manuscripts'
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['tracking_id']),
            models.Index(fields=['status', 'submitted_at']),
            models.Index(fields=['primary_contact', 'status']),
            models.Index(fields=['research_area']),
            models.Index(fields=['manuscript_type']),
            models.Index(fields=['deadline']),
            models.Index(fields=['priority', 'status']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(word_count__gte=0),
                name='positive_word_count'
            ),
            models.CheckConstraint(
                check=models.Q(page_count__gte=0),
                name='positive_page_count'
            ),
            models.CheckConstraint(
                check=models.Q(figure_count__gte=0),
                name='positive_figure_count'
            ),
            models.CheckConstraint(
                check=models.Q(table_count__gte=0),
                name='positive_table_count'
            ),
        ]
    
    def __str__(self):
        return f"[{self.tracking_id}] {self.title[:50]}..."
    
    def save(self, *args, **kwargs):
        """Override save to generate tracking ID and update metadata."""
        if not self.tracking_id:
            self.tracking_id = self.generate_tracking_id()
        
        # Generate short title if not provided
        if not self.short_title and self.title:
            self.short_title = self.title[:100]
        
        # Update processing time if decision is made
        if self.decision_date and self.submitted_at and not self.total_processing_days:
            delta = self.decision_date - self.submitted_at
            self.total_processing_days = delta.days
        
        super().save(*args, **kwargs)
    
    def generate_tracking_id(self):
        """Generate a unique tracking ID for the manuscript."""
        prefix = "PAS"
        year = timezone.now().year
        
        # Get the count of manuscripts this year to create sequential number
        year_count = Manuscript.objects.filter(
            submitted_at__year=year
        ).count() + 1
        
        return f"{prefix}{year}{year_count:04d}"
    
    def get_absolute_url(self):
        """Return the canonical URL for this manuscript."""
        return reverse('manuscripts:detail', kwargs={'pk': self.pk})
    
    def get_status_display_class(self):
        """Return CSS class for status display."""
        status_classes = {
            'submitted': 'pas-status-submitted',
            'je_assessment': 'pas-status-review',
            'se_evaluation': 'pas-status-review',
            'reviewer_assignment': 'pas-status-review',
            'external_review': 'pas-status-review',
            'author_revision': 'pas-status-revision',
            'final_decision': 'pas-status-decision',
            'published': 'pas-status-approved',
            'rejected': 'pas-status-rejected',
        }
        return status_classes.get(self.status, 'pas-status-badge')
    
    def get_authors_display(self):
        """Return formatted string of all authors."""
        authors = self.authors.all().order_by('order')
        if not authors:
            return "No authors listed"
        
        author_names = []
        for author in authors:
            name = f"{author.first_name} {author.last_name}".strip()
            if author.is_corresponding:
                name += "*"
            author_names.append(name)
        
        return ", ".join(author_names)
    
    def get_keyword_list(self):
        """Return list of keywords associated with this manuscript."""
        return [kw.keyword for kw in self.keywords.all()]
    
    def get_keyword_string(self):
        """Return comma-separated string of keywords."""
        return ", ".join(self.get_keyword_list())
    
    def can_edit(self, user):
        """Check if user can edit this manuscript."""
        if user.is_anonymous:
            return False
        
        # Primary contact can always edit
        if user == self.primary_contact:
            return True
        
        # Co-authors can edit before final decision
        if self.authors.filter(email=user.email).exists():
            return self.status not in ['published', 'rejected']
        
        # Editors and administrators can edit
        if user.role in ['administrator', 'editor_in_chief', 'journal_editor']:
            return True
        
        return False
    
    def can_view(self, user):
        """Check if user can view this manuscript."""
        if user.is_anonymous:
            return False
        
        # Authors can always view
        if self.can_edit(user):
            return True
        
        # Reviewers can view if assigned
        if hasattr(user, 'review_assignments'):
            if user.review_assignments.filter(manuscript=self).exists():
                return True
        
        # Section editors can view manuscripts in their area
        if user.role == 'section_editor':
            return True  # TODO: Add research area filtering
        
        return False
    
    def get_current_workflow_step(self):
        """Get the current workflow step for this manuscript."""
        try:
            from apps.workflow.models import WorkflowStep
            return self.workflow_steps.filter(
                status__in=['active', 'pending']
            ).first()
        except ImportError:
            return None
    
    def get_days_since_submission(self):
        """Calculate days since initial submission."""
        delta = timezone.now() - self.submitted_at
        return delta.days
    
    def get_days_until_deadline(self):
        """Calculate days until current deadline."""
        if not self.deadline:
            return None
        
        delta = self.deadline - timezone.now()
        return delta.days if delta.days >= 0 else 0
    
    def is_overdue(self):
        """Check if manuscript is past its deadline."""
        if not self.deadline:
            return False
        return timezone.now() > self.deadline
    
    def calculate_completion_percentage(self):
        """Calculate workflow completion percentage."""
        status_order = [choice[0] for choice in self.STATUS_CHOICES]
        if self.status in status_order:
            current_index = status_order.index(self.status)
            return int((current_index + 1) / len(status_order) * 100)
        return 0


class ManuscriptAuthor(models.Model):
    """
    Represents an author of a manuscript with their contribution details.
    
    This model allows for multiple authors per manuscript with proper
    ordering and contribution tracking.
    """
    
    manuscript = models.ForeignKey(
        Manuscript,
        on_delete=models.CASCADE,
        related_name='authors',
        help_text="The manuscript this author contributed to"
    )
    
    # Author information
    first_name = models.CharField(
        max_length=100,
        help_text="Author's first name"
    )
    
    last_name = models.CharField(
        max_length=100,
        help_text="Author's last name"
    )
    
    middle_name = models.CharField(
        max_length=100,
        blank=True,
        help_text="Author's middle name or initial"
    )
    
    email = models.EmailField(
        help_text="Author's email address"
    )
    
    # Institutional affiliation
    institution = models.CharField(
        max_length=255,
        help_text="Author's institutional affiliation"
    )
    
    department = models.CharField(
        max_length=255,
        blank=True,
        help_text="Department or division within institution"
    )
    
    # Identifiers
    orcid = models.CharField(
        max_length=19,  # ORCID format: 0000-0000-0000-0000
        blank=True,
        help_text="ORCID identifier"
    )
    
    # Author role and ordering
    order = models.PositiveIntegerField(
        help_text="Order of authorship (1 = first author)"
    )
    
    is_corresponding = models.BooleanField(
        default=False,
        help_text="Whether this author is a corresponding author"
    )
    
    # Contribution details
    contribution = models.TextField(
        blank=True,
        help_text="Description of author's contribution to the work"
    )
    
    # Contact information
    phone = models.CharField(
        max_length=20,
        blank=True,
        help_text="Contact phone number"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_manuscript_authors'
        ordering = ['manuscript', 'order']
        indexes = [
            models.Index(fields=['manuscript', 'order']),
            models.Index(fields=['email']),
            models.Index(fields=['orcid']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['manuscript', 'order'],
                name='unique_manuscript_author_order'
            ),
            models.CheckConstraint(
                check=models.Q(order__gt=0),
                name='positive_author_order'
            ),
        ]
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.manuscript.tracking_id})"
    
    def get_full_name(self):
        """Return the author's full name."""
        if self.middle_name:
            return f"{self.first_name} {self.middle_name} {self.last_name}"
        return f"{self.first_name} {self.last_name}"
    
    def get_short_name(self):
        """Return the author's name in citation format."""
        if self.middle_name:
            return f"{self.last_name}, {self.first_name[0]}. {self.middle_name[0]}."
        return f"{self.last_name}, {self.first_name[0]}."
    
    def get_affiliation_display(self):
        """Return formatted affiliation string."""
        if self.department:
            return f"{self.department}, {self.institution}"
        return self.institution


class ManuscriptFile(models.Model):
    """
    Represents a file associated with a manuscript.
    
    This model manages all types of files: manuscript document, figures,
    supplementary materials, etc., with secure storage and access control.
    """
    
    FILE_TYPE_CHOICES = [
        ('manuscript', 'Main Manuscript'),
        ('cover_letter', 'Cover Letter'),
        ('figure', 'Figure'),
        ('table', 'Table'),
        ('supplementary', 'Supplementary Material'),
        ('data_file', 'Data File'),
        ('video', 'Video File'),
        ('audio', 'Audio File'),
        ('revision', 'Revised Manuscript'),
        ('response_to_reviewers', 'Response to Reviewers'),
        ('other', 'Other'),
    ]
    
    # Allowed file extensions by category
    ALLOWED_EXTENSIONS = {
        'manuscript': ['pdf', 'doc', 'docx', 'tex', 'rtf'],
        'cover_letter': ['pdf', 'doc', 'docx', 'txt'],
        'figure': ['pdf', 'png', 'jpg', 'jpeg', 'tiff', 'eps', 'svg'],
        'table': ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'csv'],
        'supplementary': ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'zip', 'rar'],
        'data_file': ['csv', 'xlsx', 'json', 'xml', 'zip', 'rar'],
        'video': ['mp4', 'avi', 'mov', 'wmv'],
        'audio': ['mp3', 'wav', 'aac'],
        'revision': ['pdf', 'doc', 'docx', 'tex'],
        'response_to_reviewers': ['pdf', 'doc', 'docx'],
        'other': ['pdf', 'doc', 'docx', 'txt', 'zip'],
    }
    
    manuscript = models.ForeignKey(
        Manuscript,
        on_delete=models.CASCADE,
        related_name='files',
        help_text="The manuscript this file belongs to"
    )
    
    file_type = models.CharField(
        max_length=30,
        choices=FILE_TYPE_CHOICES,
        help_text="Category/type of the file"
    )
    
    # File information
    original_filename = models.CharField(
        max_length=255,
        help_text="Original name of the uploaded file"
    )
    
    stored_filename = models.CharField(
        max_length=255,
        help_text="Name of the file as stored in the system"
    )
    
    file_path = models.CharField(
        max_length=500,
        help_text="Full path to the stored file"
    )
    
    file_size = models.PositiveIntegerField(
        help_text="Size of the file in bytes"
    )
    
    file_extension = models.CharField(
        max_length=10,
        help_text="File extension (without dot)"
    )
    
    mime_type = models.CharField(
        max_length=100,
        blank=True,
        help_text="MIME type of the file"
    )
    
    # File security
    file_hash = models.CharField(
        max_length=64,
        help_text="SHA-256 hash of the file for integrity checking"
    )
    
    is_public = models.BooleanField(
        default=False,
        help_text="Whether file can be accessed publicly"
    )
    
    # Metadata
    description = models.TextField(
        blank=True,
        help_text="Description or caption for the file"
    )
    
    version = models.PositiveIntegerField(
        default=1,
        help_text="Version number of this file"
    )
    
    # Upload information
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_files',
        help_text="User who uploaded this file"
    )
    
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the file was uploaded"
    )
    
    # Processing status
    is_processed = models.BooleanField(
        default=False,
        help_text="Whether file has been processed/validated"
    )
    
    processing_error = models.TextField(
        blank=True,
        help_text="Error message if processing failed"
    )
    
    class Meta:
        db_table = 'pas_manuscript_files'
        ordering = ['manuscript', 'file_type', 'uploaded_at']
        indexes = [
            models.Index(fields=['manuscript', 'file_type']),
            models.Index(fields=['file_hash']),
            models.Index(fields=['uploaded_by']),
            models.Index(fields=['uploaded_at']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(file_size__gt=0),
                name='positive_file_size'
            ),
            models.CheckConstraint(
                check=models.Q(version__gt=0),
                name='positive_file_version'
            ),
        ]
    
    def __str__(self):
        return f"{self.original_filename} ({self.get_file_type_display()})"
    
    def save(self, *args, **kwargs):
        """Override save to generate filename and calculate hash."""
        if not self.stored_filename:
            self.stored_filename = self.generate_stored_filename()
        
        if not self.file_extension and self.original_filename:
            self.file_extension = os.path.splitext(self.original_filename)[1][1:].lower()
        
        super().save(*args, **kwargs)
    
    def generate_stored_filename(self):
        """Generate a secure filename for storage."""
        if not self.original_filename:
            return str(uuid.uuid4())
        
        # Extract extension
        name, ext = os.path.splitext(self.original_filename)
        
        # Generate unique filename
        unique_id = str(uuid.uuid4())[:8]
        timestamp = timezone.now().strftime("%Y%m%d_%H%M%S")
        
        return f"{self.manuscript.tracking_id}_{self.file_type}_{timestamp}_{unique_id}{ext}"
    
    def calculate_file_hash(self, file_content):
        """Calculate SHA-256 hash of file content."""
        hasher = hashlib.sha256()
        if hasattr(file_content, 'read'):
            for chunk in iter(lambda: file_content.read(4096), b""):
                hasher.update(chunk)
        else:
            hasher.update(file_content)
        return hasher.hexdigest()
    
    def get_file_size_display(self):
        """Return human-readable file size."""
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        elif self.file_size < 1024 * 1024 * 1024:
            return f"{self.file_size / (1024 * 1024):.1f} MB"
        else:
            return f"{self.file_size / (1024 * 1024 * 1024):.1f} GB"
    
    def is_valid_file_type(self):
        """Check if file extension is allowed for this file type."""
        allowed_extensions = self.ALLOWED_EXTENSIONS.get(self.file_type, [])
        return self.file_extension.lower() in allowed_extensions
    
    def clean(self):
        """Custom validation for the file."""
        super().clean()
        
        if not self.is_valid_file_type():
            allowed_extensions = ", ".join(self.ALLOWED_EXTENSIONS.get(self.file_type, []))
            raise ValidationError(
                f"File type '{self.file_extension}' not allowed for {self.get_file_type_display()}. "
                f"Allowed types: {allowed_extensions}"
            )
    
    def can_access(self, user):
        """Check if user can access this file."""
        if user.is_anonymous:
            return self.is_public
        
        # Authors and editors can access
        if self.manuscript.can_view(user):
            return True
        
        # Reviewers can access during review
        if hasattr(user, 'review_assignments'):
            if user.review_assignments.filter(
                manuscript=self.manuscript,
                status__in=['assigned', 'in_progress', 'completed']
            ).exists():
                return True
        
        return False


class ManuscriptKeyword(models.Model):
    """
    Represents keywords/tags associated with manuscripts for classification
    and search functionality.
    """
    
    manuscript = models.ForeignKey(
        Manuscript,
        on_delete=models.CASCADE,
        related_name='keywords',
        help_text="The manuscript this keyword describes"
    )
    
    keyword = models.CharField(
        max_length=100,
        help_text="The keyword or phrase"
    )
    
    # Keyword categorization
    keyword_type = models.CharField(
        max_length=20,
        choices=[
            ('author', 'Author-provided'),
            ('system', 'System-generated'),
            ('editor', 'Editor-assigned'),
            ('ai_extracted', 'AI-extracted'),
        ],
        default='author',
        help_text="Source of the keyword"
    )
    
    # Confidence score for AI-generated keywords
    confidence_score = models.FloatField(
        null=True,
        blank=True,
        help_text="Confidence score for AI-generated keywords (0.0-1.0)"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_keywords',
        help_text="User who created this keyword"
    )
    
    class Meta:
        db_table = 'pas_manuscript_keywords'
        ordering = ['manuscript', 'keyword']
        indexes = [
            models.Index(fields=['manuscript']),
            models.Index(fields=['keyword']),
            models.Index(fields=['keyword_type']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['manuscript', 'keyword'],
                name='unique_manuscript_keyword'
            ),
        ]
    
    def __str__(self):
        return f"{self.keyword} ({self.manuscript.tracking_id})"
    
    def clean(self):
        """Custom validation for keywords."""
        super().clean()
        
        # Normalize keyword
        if self.keyword:
            self.keyword = self.keyword.strip().lower()
        
        # Validate confidence score
        if self.confidence_score is not None:
            if not (0.0 <= self.confidence_score <= 1.0):
                raise ValidationError("Confidence score must be between 0.0 and 1.0")
    
    @classmethod
    def add_keywords(cls, manuscript, keywords, keyword_type='author', user=None):
        """Bulk add keywords to a manuscript."""
        created_keywords = []
        
        for keyword in keywords:
            keyword = keyword.strip().lower()
            if keyword and len(keyword) <= 100:
                keyword_obj, created = cls.objects.get_or_create(
                    manuscript=manuscript,
                    keyword=keyword,
                    defaults={
                        'keyword_type': keyword_type,
                        'created_by': user,
                    }
                )
                if created:
                    created_keywords.append(keyword_obj)
        
        return created_keywords
    
    @classmethod
    def get_popular_keywords(cls, limit=50):
        """Get most frequently used keywords across all manuscripts."""
        from django.db.models import Count
        
        return cls.objects.values('keyword').annotate(
            count=Count('manuscript')
        ).order_by('-count')[:limit]
    
    @classmethod
    def get_similar_manuscripts(cls, manuscript, limit=10):
        """Find manuscripts with similar keywords."""
        manuscript_keywords = cls.objects.filter(
            manuscript=manuscript
        ).values_list('keyword', flat=True)
        
        if not manuscript_keywords:
            return Manuscript.objects.none()
        
        from django.db.models import Count, Q
        
        # Find manuscripts that share keywords
        similar_manuscripts = Manuscript.objects.filter(
            keywords__keyword__in=manuscript_keywords
        ).exclude(
            pk=manuscript.pk
        ).annotate(
            shared_keywords=Count('keywords__keyword')
        ).order_by('-shared_keywords')[:limit]
        
        return similar_manuscripts