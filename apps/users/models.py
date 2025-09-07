"""
User models for PAS Publication Workflow System.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.core.validators import EmailValidator, MinValueValidator, MaxValueValidator
import logging

logger = logging.getLogger('pas')


class User(AbstractUser):
    """
    Custom User model with role-based permissions for the PAS workflow system.
    """
    
    ROLE_CHOICES = [
        ('author', 'Author'),
        ('reviewer', 'External Reviewer'), 
        ('journal_editor', 'Journal Editor'),
        ('section_editor', 'Section Editor'),
        ('editor_in_chief', 'Editor-in-Chief'),
        ('administrator', 'Administrator'),
    ]
    
    # Role and permissions
    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES, 
        default='author',
        help_text="User's primary role in the publication workflow"
    )
    
    # Professional information
    institution = models.CharField(
        max_length=255,
        blank=True,
        help_text="User's affiliated institution or organization"
    )
    
    department = models.CharField(
        max_length=255,
        blank=True,
        help_text="Department or division within the institution"
    )
    
    position = models.CharField(
        max_length=100,
        blank=True,
        help_text="Professional position or title"
    )
    
    # Contact information
    phone = models.CharField(
        max_length=20,
        blank=True,
        help_text="Contact phone number"
    )
    
    # Research expertise (for reviewers and authors)
    expertise_keywords = models.TextField(
        blank=True,
        help_text="Comma-separated list of research expertise areas and keywords"
    )
    
    research_areas = models.TextField(
        blank=True,
        help_text="Main research areas and specializations"
    )
    
    # Availability and status (primarily for reviewers)
    is_available = models.BooleanField(
        default=True,
        help_text="Whether the user is available for assignments (reviewers/editors)"
    )
    
    max_concurrent_reviews = models.PositiveIntegerField(
        default=3,
        help_text="Maximum number of concurrent review assignments"
    )
    
    # Profile completion and verification
    profile_completed = models.BooleanField(
        default=False,
        help_text="Whether the user has completed their profile setup"
    )
    
    email_verified = models.BooleanField(
        default=False,
        help_text="Whether the user's email address has been verified"
    )
    
    # Activity tracking
    last_activity = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last time user was active in the system"
    )
    
    # Preferences
    email_notifications = models.BooleanField(
        default=True,
        help_text="Whether to receive email notifications"
    )
    
    notification_frequency = models.CharField(
        max_length=20,
        choices=[
            ('immediate', 'Immediate'),
            ('daily', 'Daily digest'),
            ('weekly', 'Weekly digest'),
        ],
        default='immediate',
        help_text="Frequency of email notifications"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_users'
        indexes = [
            models.Index(fields=['role']),
            models.Index(fields=['institution']),
            models.Index(fields=['is_available', 'role']),
            models.Index(fields=['email_verified']),
            models.Index(fields=['last_activity']),
        ]
        
    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"
    
    def get_full_name(self):
        """Return the user's full name."""
        return f"{self.first_name} {self.last_name}".strip() or self.username
    
    def get_short_name(self):
        """Return the user's first name."""
        return self.first_name or self.username
    
    def update_last_activity(self):
        """Update the user's last activity timestamp."""
        self.last_activity = timezone.now()
        self.save(update_fields=['last_activity'])
    
    def get_expertise_list(self):
        """Return expertise keywords as a list."""
        if self.expertise_keywords:
            return [keyword.strip() for keyword in self.expertise_keywords.split(',')]
        return []
    
    def add_expertise_keyword(self, keyword):
        """Add a keyword to the user's expertise."""
        current_keywords = self.get_expertise_list()
        if keyword.lower() not in [k.lower() for k in current_keywords]:
            current_keywords.append(keyword)
            self.expertise_keywords = ', '.join(current_keywords)
            self.save(update_fields=['expertise_keywords'])
    
    def remove_expertise_keyword(self, keyword):
        """Remove a keyword from the user's expertise."""
        current_keywords = self.get_expertise_list()
        updated_keywords = [k for k in current_keywords if k.lower() != keyword.lower()]
        self.expertise_keywords = ', '.join(updated_keywords)
        self.save(update_fields=['expertise_keywords'])
    
    def can_review(self):
        """Check if the user can be assigned reviews."""
        return (
            self.role in ['reviewer', 'section_editor'] and
            self.is_available and
            self.email_verified
        )
    
    def current_review_count(self):
        """Get the number of active review assignments."""
        from apps.reviews.models import ReviewAssignment
        return ReviewAssignment.objects.filter(
            reviewer=self,
            status__in=['assigned', 'in_progress']
        ).count()
    
    def can_accept_review(self):
        """Check if the user can accept another review assignment."""
        return self.can_review() and self.current_review_count() < self.max_concurrent_reviews
    
    def has_role_permissions(self, required_roles):
        """Check if user has any of the required roles."""
        if isinstance(required_roles, str):
            required_roles = [required_roles]
        return self.role in required_roles
    
    def is_editor(self):
        """Check if user has any editor role."""
        return self.role in ['journal_editor', 'section_editor', 'editor_in_chief']
    
    def is_admin(self):
        """Check if user has admin privileges."""
        return self.role == 'administrator' or self.is_superuser


class LoginAttempt(models.Model):
    """
    Track login attempts for security monitoring and account protection.
    """
    
    username = models.CharField(
        max_length=150,
        help_text="Username or email used in login attempt"
    )
    
    ip_address = models.GenericIPAddressField(
        help_text="IP address of the login attempt"
    )
    
    user_agent = models.TextField(
        blank=True,
        help_text="Browser user agent string"
    )
    
    success = models.BooleanField(
        default=False,
        help_text="Whether the login attempt was successful"
    )
    
    failure_reason = models.CharField(
        max_length=100,
        blank=True,
        choices=[
            ('invalid_credentials', 'Invalid Credentials'),
            ('account_inactive', 'Account Inactive'),
            ('account_locked', 'Account Locked'),
            ('email_unverified', 'Email Unverified'),
            ('too_many_attempts', 'Too Many Attempts'),
        ],
        help_text="Reason for failed login attempt"
    )
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'pas_login_attempts'
        indexes = [
            models.Index(fields=['username', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
            models.Index(fields=['success', 'timestamp']),
        ]
        ordering = ['-timestamp']
    
    def __str__(self):
        status = "Success" if self.success else "Failed"
        return f"{self.username} - {status} at {self.timestamp}"
    
    @classmethod
    def record_attempt(cls, username, ip_address, user_agent='', success=False, failure_reason=''):
        """Record a login attempt."""
        return cls.objects.create(
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            failure_reason=failure_reason
        )
    
    @classmethod
    def get_recent_failed_attempts(cls, username=None, ip_address=None, minutes=15):
        """Get recent failed login attempts by username or IP."""
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_time = timezone.now() - timedelta(minutes=minutes)
        queryset = cls.objects.filter(
            success=False,
            timestamp__gte=cutoff_time
        )
        
        if username:
            queryset = queryset.filter(username=username)
        if ip_address:
            queryset = queryset.filter(ip_address=ip_address)
        
        return queryset.count()
    
    @classmethod
    def is_locked_out(cls, username=None, ip_address=None, max_attempts=5, minutes=15):
        """Check if username or IP is locked out due to failed attempts."""
        attempts = cls.get_recent_failed_attempts(username, ip_address, minutes)
        return attempts >= max_attempts


class UserProfile(models.Model):
    """
    Extended user profile information.
    """
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    # Additional profile fields
    bio = models.TextField(
        blank=True,
        help_text="Short biography or description"
    )
    
    website = models.URLField(
        blank=True,
        help_text="Personal or professional website"
    )
    
    orcid = models.CharField(
        max_length=19,  # ORCID format: 0000-0000-0000-0000
        blank=True,
        help_text="ORCID identifier"
    )
    
    google_scholar = models.URLField(
        blank=True,
        help_text="Google Scholar profile URL"
    )
    
    linkedin = models.URLField(
        blank=True,
        help_text="LinkedIn profile URL"
    )
    
    # Avatar/profile image
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        help_text="Profile picture"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_user_profiles'
        
    def __str__(self):
        return f"{self.user.get_full_name()} Profile"


class UserActivityLog(models.Model):
    """
    Track user activity for security and analytics.
    """
    
    ACTION_CHOICES = [
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('login_failed', 'Login Failed'),
        ('register', 'Registration'),
        ('email_verified', 'Email Verified'),
        ('manuscript_submit', 'Manuscript Submitted'),
        ('review_submit', 'Review Submitted'),
        ('profile_update', 'Profile Updated'),
        ('password_change', 'Password Changed'),
        ('password_reset', 'Password Reset'),
        ('account_locked', 'Account Locked'),
        ('account_unlocked', 'Account Unlocked'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='activity_logs'
    )
    
    action = models.CharField(
        max_length=50,
        choices=ACTION_CHOICES
    )
    
    description = models.TextField(
        blank=True,
        help_text="Additional details about the action"
    )
    
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the user when action was performed"
    )
    
    user_agent = models.TextField(
        blank=True,
        help_text="Browser user agent string"
    )
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'pas_user_activity_logs'
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action']),
            models.Index(fields=['timestamp']),
        ]
        ordering = ['-timestamp']
        
    def __str__(self):
        return f"{self.user.username} - {self.get_action_display()} at {self.timestamp}"
    
    @classmethod
    def log_activity(cls, user, action, description='', ip_address=None, user_agent=''):
        """Create an activity log entry."""
        return cls.objects.create(
            user=user,
            action=action,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent
        )


class ReviewerProfile(models.Model):
    """
    AI-powered reviewer profile for sophisticated manuscript-reviewer matching.
    
    This model extends the basic User model with comprehensive data structures
    for AI algorithms, semantic matching, and advanced reviewer selection.
    Supports the multi-criteria scoring system from PLANNING.md:
    - 40% expertise matching (semantic vectors & keywords)
    - 30% performance history (quality & reliability metrics)
    - 20% availability (workload & capacity)
    - 10% conflict of interest (penalty system)
    """
    
    RESEARCH_AREA_CHOICES = [
        # Philippine Agricultural Sciences Research Areas
        ('crop_science', 'Crop Science and Agronomy'),
        ('soil_science', 'Soil Science and Fertility'),
        ('plant_breeding', 'Plant Breeding and Genetics'),
        ('plant_pathology', 'Plant Pathology and Disease Management'),
        ('entomology', 'Entomology and Pest Management'),
        ('horticulture', 'Horticulture and Vegetable Science'),
        ('fruit_science', 'Fruit Science and Pomology'),
        ('floriculture', 'Floriculture and Ornamental Plants'),
        ('agricultural_economics', 'Agricultural Economics and Farm Management'),
        ('agricultural_engineering', 'Agricultural Engineering and Mechanization'),
        ('irrigation', 'Irrigation and Water Management'),
        ('post_harvest', 'Post-Harvest Technology and Processing'),
        ('food_science', 'Food Science and Technology'),
        ('animal_science', 'Animal Science and Livestock'),
        ('poultry_science', 'Poultry Science and Management'),
        ('fisheries', 'Fisheries and Aquaculture'),
        ('forestry', 'Forestry and Agroforestry'),
        ('agricultural_extension', 'Agricultural Extension and Communication'),
        ('rural_development', 'Rural Development and Sociology'),
        ('sustainable_agriculture', 'Sustainable Agriculture and Organic farming'),
        ('climate_change', 'Climate Change and Agriculture'),
        ('biotechnology', 'Agricultural Biotechnology'),
        ('bioinformatics', 'Bioinformatics and Computational Biology'),
    ]
    
    EXPERTISE_CONFIDENCE_CHOICES = [
        ('beginner', 'Beginner (1-2 years)'),
        ('intermediate', 'Intermediate (3-5 years)'),
        ('advanced', 'Advanced (6-10 years)'),
        ('expert', 'Expert (10+ years)'),
        ('authority', 'Recognized Authority (15+ years)'),
    ]
    
    LANGUAGE_PROFICIENCY_CHOICES = [
        ('basic', 'Basic'),
        ('conversational', 'Conversational'),
        ('fluent', 'Fluent'),
        ('native', 'Native/Bilingual'),
    ]
    
    reviewer = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='reviewer_profile',
        limit_choices_to={'role': 'reviewer'},
        help_text="The reviewer this profile belongs to"
    )
    
    # === EXPERTISE & RESEARCH AREAS ===
    primary_research_areas = models.JSONField(
        default=list,
        help_text="List of primary research area codes from RESEARCH_AREA_CHOICES"
    )
    
    secondary_research_areas = models.JSONField(
        default=list,
        help_text="List of secondary research area codes"
    )
    
    expertise_keywords = models.JSONField(
        default=dict,
        help_text="Dictionary of {keyword: confidence_weight} for AI matching"
    )
    
    research_methods = models.JSONField(
        default=list,
        help_text="List of research methodologies and techniques"
    )
    
    statistical_expertise = models.JSONField(
        default=list,
        help_text="Statistical analysis methods and software proficiency"
    )
    
    # === AI MATCHING VECTORS ===
    semantic_vector = models.JSONField(
        default=list,
        help_text="768-dimensional vector for semantic similarity matching"
    )
    
    keyword_vector = models.JSONField(
        default=dict,
        help_text="TF-IDF weighted keyword vector for content matching"
    )
    
    research_area_weights = models.JSONField(
        default=dict,
        help_text="Normalized weights for each research area (0.0-1.0)"
    )
    
    topic_modeling_vector = models.JSONField(
        default=list,
        help_text="LDA topic modeling vector for manuscript categorization"
    )
    
    # === PUBLICATION & CITATION METRICS ===
    total_publications = models.PositiveIntegerField(
        default=0,
        help_text="Total number of peer-reviewed publications"
    )
    
    h_index = models.PositiveIntegerField(
        default=0,
        help_text="Current h-index from Google Scholar or similar"
    )
    
    total_citations = models.PositiveIntegerField(
        default=0,
        help_text="Total citation count"
    )
    
    recent_publications = models.PositiveIntegerField(
        default=0,
        help_text="Publications in the last 5 years"
    )
    
    first_author_publications = models.PositiveIntegerField(
        default=0,
        help_text="Number of first-author publications"
    )
    
    publication_venues = models.JSONField(
        default=list,
        help_text="List of journals/conferences where reviewer has published"
    )
    
    # === REVIEW PERFORMANCE METRICS ===
    reviews_completed = models.PositiveIntegerField(
        default=0,
        help_text="Total number of peer reviews completed"
    )
    
    average_review_time_days = models.FloatField(
        default=21.0,
        validators=[MinValueValidator(1.0), MaxValueValidator(180.0)],
        help_text="Average days to complete a review"
    )
    
    review_quality_score = models.FloatField(
        default=4.0,
        validators=[MinValueValidator(1.0), MaxValueValidator(5.0)],
        help_text="Average review quality score from editors (1.0-5.0)"
    )
    
    review_acceptance_rate = models.FloatField(
        default=0.75,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Percentage of review invitations accepted (0.0-1.0)"
    )
    
    on_time_completion_rate = models.FloatField(
        default=0.85,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Percentage of reviews completed on time (0.0-1.0)"
    )
    
    # === AVAILABILITY & WORKLOAD ===
    max_concurrent_reviews = models.PositiveIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Maximum number of concurrent review assignments"
    )
    
    current_review_load = models.PositiveIntegerField(
        default=0,
        help_text="Current number of active review assignments"
    )
    
    preferred_review_frequency = models.CharField(
        max_length=20,
        choices=[
            ('high', 'High (4+ reviews/year)'),
            ('medium', 'Medium (2-3 reviews/year)'),
            ('low', 'Low (1-2 reviews/year)'),
            ('occasional', 'Occasional (<1 review/year)'),
        ],
        default='medium',
        help_text="Preferred annual review frequency"
    )
    
    availability_status = models.CharField(
        max_length=20,
        choices=[
            ('available', 'Available'),
            ('limited', 'Limited Availability'),
            ('sabbatical', 'On Sabbatical'),
            ('unavailable', 'Temporarily Unavailable'),
        ],
        default='available',
        help_text="Current availability status"
    )
    
    # === LANGUAGE & COMMUNICATION ===
    primary_language = models.CharField(
        max_length=50,
        default='English',
        help_text="Primary language for communication"
    )
    
    language_proficiencies = models.JSONField(
        default=dict,
        help_text="Dictionary of {language: proficiency_level}"
    )
    
    communication_preferences = models.JSONField(
        default=dict,
        help_text="Preferences for communication methods and timing"
    )
    
    # === CONFLICT OF INTEREST MANAGEMENT ===
    institutional_affiliations = models.JSONField(
        default=list,
        help_text="List of current and past institutional affiliations"
    )
    
    collaboration_history = models.JSONField(
        default=dict,
        help_text="Dictionary of {author_id: collaboration_details}"
    )
    
    conflict_keywords = models.JSONField(
        default=list,
        help_text="Keywords that indicate potential conflicts of interest"
    )
    
    excluded_authors = models.JSONField(
        default=list,
        help_text="List of author IDs to exclude from assignments"
    )
    
    excluded_institutions = models.JSONField(
        default=list,
        help_text="List of institutions to exclude from assignments"
    )
    
    # === TEMPORAL PATTERNS ===
    review_time_patterns = models.JSONField(
        default=dict,
        help_text="Historical review completion time patterns by month/season"
    )
    
    preferred_months = models.JSONField(
        default=list,
        help_text="Preferred months for review assignments (1-12)"
    )
    
    blackout_periods = models.JSONField(
        default=list,
        help_text="List of {start_date, end_date, reason} for unavailability periods"
    )
    
    # === AI LEARNING & FEEDBACK ===
    matching_feedback_history = models.JSONField(
        default=dict,
        help_text="History of editor feedback on AI matching accuracy"
    )
    
    specialty_detection_accuracy = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Accuracy of AI specialty detection based on editor feedback"
    )
    
    learning_rate_adjustments = models.JSONField(
        default=dict,
        help_text="AI model learning rate adjustments for this reviewer"
    )
    
    # === PROFILE METADATA ===
    profile_completeness = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Completeness score of profile data (0.0-1.0)"
    )
    
    last_vector_update = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When semantic vectors were last updated"
    )
    
    last_metrics_update = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When performance metrics were last calculated"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_reviewer_profiles'
        indexes = [
            models.Index(fields=['availability_status']),
            models.Index(fields=['review_quality_score']),
            models.Index(fields=['current_review_load']),
            models.Index(fields=['max_concurrent_reviews']),
            models.Index(fields=['profile_completeness']),
            models.Index(fields=['last_metrics_update']),
        ]
    
    def __str__(self):
        return f"Reviewer Profile: {self.reviewer.get_full_name()}"
    
    def get_primary_research_areas_display(self):
        """Return human-readable primary research areas."""
        area_dict = dict(self.RESEARCH_AREA_CHOICES)
        return [area_dict.get(area, area) for area in self.primary_research_areas]
    
    def can_accept_review(self):
        """Check if reviewer can accept another review assignment."""
        return (
            self.availability_status == 'available' and
            self.current_review_load < self.max_concurrent_reviews and
            self.reviewer.is_available and
            self.reviewer.email_verified
        )
    
    def calculate_availability_score(self):
        """Calculate availability score for AI matching (0.0-1.0)."""
        if self.availability_status == 'unavailable':
            return 0.0
        elif self.availability_status == 'sabbatical':
            return 0.1
        elif self.availability_status == 'limited':
            return 0.5
        
        # Calculate based on current workload
        workload_ratio = self.current_review_load / self.max_concurrent_reviews
        availability_score = max(0.0, 1.0 - workload_ratio)
        
        # Adjust based on recent performance
        if self.on_time_completion_rate < 0.7:
            availability_score *= 0.8  # Penalty for late completions
        
        return availability_score
    
    def calculate_expertise_match_score(self, manuscript_keywords, manuscript_areas):
        """Calculate expertise match score for a manuscript."""
        if not manuscript_keywords and not manuscript_areas:
            return 0.0
        
        expertise_score = 0.0
        
        # Research area matching
        if manuscript_areas:
            area_matches = set(manuscript_areas) & set(self.primary_research_areas)
            secondary_matches = set(manuscript_areas) & set(self.secondary_research_areas)
            
            # Primary area matches get full weight, secondary get half weight
            expertise_score += len(area_matches) * 1.0
            expertise_score += len(secondary_matches) * 0.5
            expertise_score = expertise_score / len(manuscript_areas)
        
        # Keyword matching with confidence weights
        if manuscript_keywords and self.expertise_keywords:
            keyword_score = 0.0
            matched_keywords = 0
            
            for keyword in manuscript_keywords:
                keyword_lower = keyword.lower()
                # Check for exact matches and partial matches
                for expert_keyword, confidence in self.expertise_keywords.items():
                    if keyword_lower in expert_keyword.lower() or expert_keyword.lower() in keyword_lower:
                        keyword_score += confidence
                        matched_keywords += 1
                        break
            
            if matched_keywords > 0:
                keyword_score = keyword_score / matched_keywords
                expertise_score = (expertise_score + keyword_score) / 2
        
        return min(1.0, expertise_score)
    
    def calculate_performance_score(self):
        """Calculate performance score for AI matching (0.0-1.0)."""
        # Weighted average of performance metrics
        quality_weight = 0.4
        timeliness_weight = 0.3
        acceptance_weight = 0.2
        experience_weight = 0.1
        
        # Normalize quality score (1-5 to 0-1)
        quality_score = (self.review_quality_score - 1.0) / 4.0
        
        # Timeliness score (lower time is better, cap at 30 days)
        max_days = 30.0
        timeliness_score = max(0.0, 1.0 - (self.average_review_time_days / max_days))
        
        # Acceptance rate as-is
        acceptance_score = self.review_acceptance_rate
        
        # Experience score based on reviews completed (logarithmic)
        import math
        experience_score = min(1.0, math.log10(max(1, self.reviews_completed)) / 2.0)
        
        performance_score = (
            quality_score * quality_weight +
            timeliness_score * timeliness_weight +
            acceptance_score * acceptance_weight +
            experience_score * experience_weight
        )
        
        return performance_score
    
    def detect_conflicts(self, manuscript):
        """Detect potential conflicts of interest with a manuscript."""
        conflicts = []
        
        # Check author collaborations
        manuscript_authors = manuscript.authors.all()
        for author in manuscript_authors:
            if str(author.id) in self.collaboration_history:
                collaboration = self.collaboration_history[str(author.id)]
                conflicts.append({
                    'type': 'collaboration',
                    'author': author.get_full_name(),
                    'details': collaboration
                })
        
        # Check institutional affiliations
        for author in manuscript_authors:
            if author.institution in self.excluded_institutions:
                conflicts.append({
                    'type': 'institutional',
                    'author': author.get_full_name(),
                    'institution': author.institution
                })
        
        # Check excluded authors
        excluded_author_ids = [int(aid) for aid in self.excluded_authors if aid.isdigit()]
        for author in manuscript_authors:
            if author.id in excluded_author_ids:
                conflicts.append({
                    'type': 'excluded_author',
                    'author': author.get_full_name()
                })
        
        return conflicts
    
    def calculate_conflict_penalty(self, manuscript):
        """Calculate conflict of interest penalty (0.0-1.0, higher = more penalty)."""
        conflicts = self.detect_conflicts(manuscript)
        
        if not conflicts:
            return 0.0
        
        penalty = 0.0
        for conflict in conflicts:
            if conflict['type'] == 'excluded_author':
                penalty += 1.0  # Complete disqualification
            elif conflict['type'] == 'institutional':
                penalty += 0.8  # High penalty for same institution
            elif conflict['type'] == 'collaboration':
                penalty += 0.6  # Moderate penalty for collaboration
        
        return min(1.0, penalty)
    
    def calculate_overall_match_score(self, manuscript, manuscript_keywords=None, manuscript_areas=None):
        """Calculate overall match score using PLANNING.md algorithm."""
        # Extract manuscript data if not provided
        if manuscript_keywords is None:
            manuscript_keywords = manuscript.get_keywords_list()
        if manuscript_areas is None:
            manuscript_areas = manuscript.get_research_areas_list()
        
        # Calculate component scores
        expertise_score = self.calculate_expertise_match_score(manuscript_keywords, manuscript_areas)
        performance_score = self.calculate_performance_score()
        availability_score = self.calculate_availability_score()
        conflict_penalty = self.calculate_conflict_penalty(manuscript)
        
        # Apply PLANNING.md weights: 40% expertise, 30% performance, 20% availability, 10% conflict penalty
        overall_score = (
            expertise_score * 0.4 +
            performance_score * 0.3 +
            availability_score * 0.2 -
            conflict_penalty * 0.1
        )
        
        # Ensure score is between 0 and 1
        return max(0.0, min(1.0, overall_score))
    
    def update_semantic_vector(self, force=False):
        """Update semantic vector using NLP processing."""
        from datetime import timedelta
        from django.utils import timezone
        
        # Check if update is needed
        if not force and self.last_vector_update:
            week_ago = timezone.now() - timedelta(days=7)
            if self.last_vector_update > week_ago:
                return  # Updated recently
        
        # Combine text data for vector generation
        text_data = []
        
        # Add research areas
        text_data.extend(self.get_primary_research_areas_display())
        
        # Add expertise keywords
        text_data.extend(self.expertise_keywords.keys())
        
        # Add research methods
        text_data.extend(self.research_methods)
        
        # Combine all text
        combined_text = ' '.join(text_data)
        
        # TODO: Implement actual NLP vector generation here
        # This would typically use services like:
        # - Google Natural Language API
        # - OpenAI Embeddings
        # - Custom trained models
        
        # Placeholder: Generate random vector for now
        import random
        self.semantic_vector = [random.random() for _ in range(768)]
        
        self.last_vector_update = timezone.now()
        self.save(update_fields=['semantic_vector', 'last_vector_update'])
    
    def calculate_profile_completeness(self):
        """Calculate and update profile completeness score."""
        # Required fields and their weights
        required_fields = {
            'primary_research_areas': 0.2,
            'expertise_keywords': 0.2,
            'research_methods': 0.1,
            'total_publications': 0.1,
            'reviews_completed': 0.1,
            'language_proficiencies': 0.1,
            'institutional_affiliations': 0.1,
            'max_concurrent_reviews': 0.1,
        }
        
        completeness = 0.0
        
        for field, weight in required_fields.items():
            value = getattr(self, field, None)
            
            if isinstance(value, (list, dict)):
                if value:  # Non-empty list or dict
                    completeness += weight
            elif isinstance(value, (int, float)):
                if value > 0:  # Positive number
                    completeness += weight
            elif value:  # Non-empty string or other truthy value
                completeness += weight
        
        self.profile_completeness = completeness
        return completeness
    
    def update_metrics(self):
        """Update all calculated metrics and derived fields."""
        # Update profile completeness
        self.calculate_profile_completeness()
        
        # Update semantic vector if needed
        self.update_semantic_vector()
        
        # Update timestamp
        self.last_metrics_update = timezone.now()
        self.save()
    
    @classmethod
    def get_available_reviewers(cls, manuscript, limit=20):
        """Get available reviewers for a manuscript, ranked by match score."""
        # Filter available reviewers
        available_reviewers = cls.objects.filter(
            availability_status__in=['available', 'limited'],
            current_review_load__lt=models.F('max_concurrent_reviews'),
            reviewer__is_available=True,
            reviewer__email_verified=True,
            profile_completeness__gte=0.5
        )
        
        # Calculate match scores and rank
        scored_reviewers = []
        
        for reviewer_profile in available_reviewers:
            # Check for disqualifying conflicts
            conflict_penalty = reviewer_profile.calculate_conflict_penalty(manuscript)
            if conflict_penalty >= 1.0:
                continue  # Skip completely conflicted reviewers
            
            match_score = reviewer_profile.calculate_overall_match_score(manuscript)
            
            scored_reviewers.append({
                'profile': reviewer_profile,
                'match_score': match_score,
                'conflict_penalty': conflict_penalty
            })
        
        # Sort by match score (descending)
        scored_reviewers.sort(key=lambda x: x['match_score'], reverse=True)
        
        return scored_reviewers[:limit]


class ReviewerExpertise(models.Model):
    """
    Detailed expertise tracking for reviewers with temporal evolution.
    
    This model tracks the evolution of reviewer expertise over time,
    including validation from publication history and performance feedback.
    """
    
    EXPERTISE_SOURCE_CHOICES = [
        ('self_reported', 'Self-Reported'),
        ('publication_analysis', 'Publication Analysis'),
        ('review_performance', 'Review Performance'),
        ('editor_validation', 'Editor Validation'),
        ('ai_inferred', 'AI Inferred'),
    ]
    
    CONFIDENCE_LEVEL_CHOICES = [
        ('low', 'Low Confidence'),
        ('medium', 'Medium Confidence'),
        ('high', 'High Confidence'),
        ('verified', 'Verified by Editor'),
    ]
    
    reviewer_profile = models.ForeignKey(
        ReviewerProfile,
        on_delete=models.CASCADE,
        related_name='expertise_records',
        help_text="The reviewer profile this expertise belongs to"
    )
    
    research_area = models.CharField(
        max_length=50,
        choices=ReviewerProfile.RESEARCH_AREA_CHOICES,
        help_text="Research area code"
    )
    
    expertise_level = models.CharField(
        max_length=20,
        choices=ReviewerProfile.EXPERTISE_CONFIDENCE_CHOICES,
        default='intermediate',
        help_text="Self-assessed expertise level"
    )
    
    keywords = models.JSONField(
        default=list,
        help_text="Specific keywords for this research area"
    )
    
    # Validation and Evidence
    source = models.CharField(
        max_length=30,
        choices=EXPERTISE_SOURCE_CHOICES,
        default='self_reported',
        help_text="Source of this expertise claim"
    )
    
    confidence_level = models.CharField(
        max_length=20,
        choices=CONFIDENCE_LEVEL_CHOICES,
        default='medium',
        help_text="Confidence level in this expertise claim"
    )
    
    validation_score = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="AI-calculated validation score based on publications and reviews"
    )
    
    # Publication Evidence
    related_publications = models.JSONField(
        default=list,
        help_text="List of publication IDs that support this expertise"
    )
    
    publication_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of publications in this area"
    )
    
    citation_count = models.PositiveIntegerField(
        default=0,
        help_text="Citations for publications in this area"
    )
    
    # Review Performance Evidence
    reviews_in_area = models.PositiveIntegerField(
        default=0,
        help_text="Number of reviews completed in this area"
    )
    
    average_review_quality = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1.0), MaxValueValidator(5.0)],
        help_text="Average review quality score for this area"
    )
    
    # Temporal Evolution
    first_claimed_date = models.DateTimeField(
        auto_now_add=True,
        help_text="When this expertise was first claimed"
    )
    
    last_validated_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this expertise was last validated"
    )
    
    expertise_trend = models.CharField(
        max_length=20,
        choices=[
            ('growing', 'Growing'),
            ('stable', 'Stable'),
            ('declining', 'Declining'),
            ('emerging', 'Emerging'),
        ],
        default='stable',
        help_text="Trend in expertise development"
    )
    
    # Machine Learning Features
    tf_idf_vector = models.JSONField(
        default=dict,
        help_text="TF-IDF vector for this expertise area"
    )
    
    topic_coherence_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Topic coherence score for keyword consistency"
    )
    
    class Meta:
        db_table = 'pas_reviewer_expertise'
        ordering = ['-validation_score', '-expertise_level']
        indexes = [
            models.Index(fields=['reviewer_profile', 'research_area']),
            models.Index(fields=['validation_score']),
            models.Index(fields=['confidence_level']),
            models.Index(fields=['expertise_level']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['reviewer_profile', 'research_area'],
                name='unique_reviewer_area_expertise'
            ),
        ]
    
    def __str__(self):
        return f"{self.reviewer_profile.reviewer.get_full_name()} - {self.get_research_area_display()}"
    
    def update_validation_score(self):
        """Update validation score based on evidence."""
        score = 0.0
        
        # Publication evidence (40% weight)
        if self.publication_count > 0:
            pub_score = min(1.0, self.publication_count / 10.0)  # Normalize to 10 publications
            score += pub_score * 0.4
        
        # Review performance evidence (30% weight)
        if self.reviews_in_area > 0 and self.average_review_quality:
            review_score = (self.average_review_quality - 1.0) / 4.0  # Normalize 1-5 to 0-1
            score += review_score * 0.3
        
        # Citation evidence (20% weight)
        if self.citation_count > 0:
            citation_score = min(1.0, self.citation_count / 100.0)  # Normalize to 100 citations
            score += citation_score * 0.2
        
        # Time and consistency evidence (10% weight)
        time_score = 0.1  # Base score for having the expertise
        score += time_score
        
        self.validation_score = score
        self.last_validated_date = timezone.now()
        self.save(update_fields=['validation_score', 'last_validated_date'])
    
    def get_weighted_keywords(self):
        """Get keywords weighted by validation score."""
        return {keyword: self.validation_score for keyword in self.keywords}


class ReviewerAvailability(models.Model):
    """
    Dynamic availability management for reviewers with predictive modeling.
    
    This model tracks reviewer availability patterns, workload, and provides
    predictive availability scoring for optimal assignment timing.
    """
    
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('busy', 'Busy'),
        ('overloaded', 'Overloaded'),
        ('sabbatical', 'On Sabbatical'),
        ('vacation', 'On Vacation'),
        ('conference', 'At Conference'),
        ('unavailable', 'Unavailable'),
    ]
    
    WORKLOAD_PERIOD_CHOICES = [
        ('current', 'Current'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('seasonal', 'Seasonal'),
        ('annual', 'Annual'),
    ]
    
    reviewer_profile = models.OneToOneField(
        ReviewerProfile,
        on_delete=models.CASCADE,
        related_name='availability',
        help_text="The reviewer profile this availability belongs to"
    )
    
    # Current Status
    current_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='available',
        help_text="Current availability status"
    )
    
    status_until = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When current status expires (if applicable)"
    )
    
    # Workload Tracking
    current_assignments = models.PositiveIntegerField(
        default=0,
        help_text="Current number of active review assignments"
    )
    
    pending_invitations = models.PositiveIntegerField(
        default=0,
        help_text="Number of pending review invitations"
    )
    
    workload_capacity = models.PositiveIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(20)],
        help_text="Maximum concurrent review capacity"
    )
    
    # Response Time Patterns
    average_response_time_hours = models.FloatField(
        default=48.0,
        validators=[MinValueValidator(0.1)],
        help_text="Average hours to respond to review invitations"
    )
    
    response_time_by_day = models.JSONField(
        default=dict,
        help_text="Response time patterns by day of week (0=Monday)"
    )
    
    response_time_by_month = models.JSONField(
        default=dict,
        help_text="Response time patterns by month (1-12)"
    )
    
    # Completion Time Patterns
    average_completion_days = models.FloatField(
        default=21.0,
        validators=[MinValueValidator(0.1)],
        help_text="Average days to complete reviews"
    )
    
    completion_time_variance = models.FloatField(
        default=7.0,
        validators=[MinValueValidator(0.0)],
        help_text="Standard deviation in completion times"
    )
    
    seasonal_patterns = models.JSONField(
        default=dict,
        help_text="Seasonal availability and completion patterns"
    )
    
    # Availability Windows
    preferred_months = models.JSONField(
        default=list,
        help_text="List of preferred months for review assignments (1-12)"
    )
    
    busy_periods = models.JSONField(
        default=list,
        help_text="List of {start_month, end_month, description} for busy periods"
    )
    
    blackout_dates = models.JSONField(
        default=list,
        help_text="List of {start_date, end_date, reason} for unavailable periods"
    )
    
    # Workload Preferences
    preferred_review_types = models.JSONField(
        default=list,
        help_text="Preferred types of reviews (standard, statistical, etc.)"
    )
    
    manuscript_length_preference = models.CharField(
        max_length=20,
        choices=[
            ('short', 'Short (<20 pages)'),
            ('medium', 'Medium (20-40 pages)'),
            ('long', 'Long (40+ pages)'),
            ('any', 'Any Length'),
        ],
        default='any',
        help_text="Preference for manuscript length"
    )
    
    # Predictive Metrics
    predicted_availability_30d = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Predicted availability score for next 30 days"
    )
    
    predicted_response_likelihood = models.FloatField(
        default=0.75,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Likelihood of accepting next invitation"
    )
    
    optimal_assignment_window = models.JSONField(
        default=dict,
        help_text="Optimal time windows for assignments based on patterns"
    )
    
    # Historical Tracking
    availability_history = models.JSONField(
        default=list,
        help_text="Historical availability status changes"
    )
    
    workload_history = models.JSONField(
        default=list,
        help_text="Historical workload levels by month"
    )
    
    # Metadata
    last_status_update = models.DateTimeField(
        auto_now=True,
        help_text="When availability status was last updated"
    )
    
    last_prediction_update = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When predictive metrics were last calculated"
    )
    
    class Meta:
        db_table = 'pas_reviewer_availability'
        indexes = [
            models.Index(fields=['current_status']),
            models.Index(fields=['current_assignments']),
            models.Index(fields=['predicted_availability_30d']),
            models.Index(fields=['last_status_update']),
        ]
    
    def __str__(self):
        return f"Availability: {self.reviewer_profile.reviewer.get_full_name()} ({self.current_status})"
    
    def calculate_current_availability_score(self):
        """Calculate current availability score (0.0-1.0)."""
        if self.current_status in ['unavailable', 'sabbatical']:
            return 0.0
        elif self.current_status in ['overloaded', 'vacation']:
            return 0.2
        elif self.current_status in ['busy', 'conference']:
            return 0.5
        
        # Calculate based on workload
        total_load = self.current_assignments + self.pending_invitations
        if total_load >= self.workload_capacity:
            return 0.1
        
        workload_ratio = total_load / self.workload_capacity
        return max(0.0, 1.0 - workload_ratio)
    
    def is_in_blackout_period(self, date=None):
        """Check if reviewer is in a blackout period."""
        if date is None:
            date = timezone.now().date()
        
        for period in self.blackout_dates:
            start_date = period.get('start_date')
            end_date = period.get('end_date')
            
            if start_date and end_date:
                from datetime import datetime
                start = datetime.strptime(start_date, '%Y-%m-%d').date()
                end = datetime.strptime(end_date, '%Y-%m-%d').date()
                
                if start <= date <= end:
                    return True, period.get('reason', 'Blackout period')
        
        return False, None
    
    def predict_acceptance_likelihood(self, manuscript_metadata=None):
        """Predict likelihood of accepting a review invitation."""
        base_likelihood = self.predicted_response_likelihood
        
        # Adjust based on current workload
        availability_score = self.calculate_current_availability_score()
        workload_adjustment = availability_score
        
        # Adjust based on manuscript characteristics
        manuscript_adjustment = 1.0
        if manuscript_metadata:
            # Adjust based on manuscript length preference
            if self.manuscript_length_preference != 'any':
                manuscript_pages = manuscript_metadata.get('page_count', 30)
                if self.manuscript_length_preference == 'short' and manuscript_pages > 20:
                    manuscript_adjustment *= 0.8
                elif self.manuscript_length_preference == 'medium' and (manuscript_pages < 20 or manuscript_pages > 40):
                    manuscript_adjustment *= 0.8
                elif self.manuscript_length_preference == 'long' and manuscript_pages < 40:
                    manuscript_adjustment *= 0.8
        
        # Adjust based on seasonal patterns
        current_month = timezone.now().month
        seasonal_adjustment = self.seasonal_patterns.get(str(current_month), {}).get('acceptance_rate', 1.0)
        
        # Calculate final likelihood
        final_likelihood = base_likelihood * workload_adjustment * manuscript_adjustment * seasonal_adjustment
        return max(0.0, min(1.0, final_likelihood))
    
    def update_workload(self):
        """Update current workload from actual assignments."""
        from apps.reviews.models import ReviewAssignment
        
        # Count active assignments
        active_count = ReviewAssignment.objects.filter(
            reviewer=self.reviewer_profile.reviewer,
            status__in=['accepted', 'in_progress']
        ).count()
        
        # Count pending invitations
        pending_count = ReviewAssignment.objects.filter(
            reviewer=self.reviewer_profile.reviewer,
            status='invited'
        ).count()
        
        self.current_assignments = active_count
        self.pending_invitations = pending_count
        
        # Update status based on workload
        total_load = active_count + pending_count
        if total_load >= self.workload_capacity:
            self.current_status = 'overloaded'
        elif total_load >= self.workload_capacity * 0.8:
            self.current_status = 'busy'
        elif self.current_status in ['busy', 'overloaded'] and total_load < self.workload_capacity * 0.5:
            self.current_status = 'available'
        
        self.save()
    
    def record_status_change(self, old_status, reason=''):
        """Record availability status change for pattern learning."""
        change_record = {
            'timestamp': timezone.now().isoformat(),
            'old_status': old_status,
            'new_status': self.current_status,
            'reason': reason,
        }
        
        if not isinstance(self.availability_history, list):
            self.availability_history = []
        
        self.availability_history.append(change_record)
        
        # Keep only last 100 changes
        if len(self.availability_history) > 100:
            self.availability_history = self.availability_history[-100:]
        
        self.save(update_fields=['availability_history'])


class ReviewerMatchingProfile(models.Model):
    """
    AI algorithm-specific data for reviewer matching optimization.
    
    This model stores machine learning features, algorithm parameters,
    and performance feedback for continuous improvement of matching accuracy.
    """
    
    ALGORITHM_VERSION_CHOICES = [
        ('v1.0', 'Version 1.0 - Basic Cosine Similarity'),
        ('v1.1', 'Version 1.1 - Weighted Multi-Criteria'),
        ('v2.0', 'Version 2.0 - Neural Network Enhanced'),
        ('v2.1', 'Version 2.1 - Transformer-based'),
    ]
    
    reviewer_profile = models.OneToOneField(
        ReviewerProfile,
        on_delete=models.CASCADE,
        related_name='matching_profile',
        help_text="The reviewer profile this matching data belongs to"
    )
    
    # Algorithm Versioning
    algorithm_version = models.CharField(
        max_length=10,
        choices=ALGORITHM_VERSION_CHOICES,
        default='v2.0',
        help_text="Version of matching algorithm used"
    )
    
    last_algorithm_update = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When algorithm parameters were last updated"
    )
    
    # Feature Vectors
    content_embeddings = models.JSONField(
        default=list,
        help_text="High-dimensional embeddings for content matching"
    )
    
    citation_graph_features = models.JSONField(
        default=dict,
        help_text="Features from citation network analysis"
    )
    
    collaboration_features = models.JSONField(
        default=dict,
        help_text="Features from collaboration network analysis"
    )
    
    temporal_features = models.JSONField(
        default=dict,
        help_text="Time-series features for availability prediction"
    )
    
    # Performance Metrics
    matching_accuracy = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Historical matching accuracy based on editor feedback"
    )
    
    false_positive_rate = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Rate of incorrectly high-scored matches"
    )
    
    false_negative_rate = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Rate of missed good matches"
    )
    
    # Match History and Feedback
    total_assignments_from_ai = models.PositiveIntegerField(
        default=0,
        help_text="Total assignments that came from AI recommendations"
    )
    
    successful_ai_matches = models.PositiveIntegerField(
        default=0,
        help_text="AI matches that resulted in successful reviews"
    )
    
    editor_override_count = models.PositiveIntegerField(
        default=0,
        help_text="Times editors chose different reviewer than AI top pick"
    )
    
    match_feedback_history = models.JSONField(
        default=list,
        help_text="Historical feedback on match quality from editors"
    )
    
    # Personalized Algorithm Parameters
    expertise_weight_adjustment = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.1), MaxValueValidator(3.0)],
        help_text="Personalized adjustment to expertise matching weight"
    )
    
    performance_weight_adjustment = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.1), MaxValueValidator(3.0)],
        help_text="Personalized adjustment to performance weight"
    )
    
    availability_weight_adjustment = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.1), MaxValueValidator(3.0)],
        help_text="Personalized adjustment to availability weight"
    )
    
    similarity_threshold = models.FloatField(
        default=0.3,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Minimum similarity threshold for this reviewer"
    )
    
    # Specialized Matching Features
    methodology_specialization = models.JSONField(
        default=dict,
        help_text="Specialization scores for different research methodologies"
    )
    
    statistical_method_expertise = models.JSONField(
        default=dict,
        help_text="Expertise in specific statistical methods and software"
    )
    
    domain_transfer_ability = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Ability to review outside primary expertise areas"
    )
    
    interdisciplinary_score = models.FloatField(
        default=0.3,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Score for interdisciplinary research capability"
    )
    
    # Learning and Adaptation
    learning_rate = models.FloatField(
        default=0.01,
        validators=[MinValueValidator(0.001), MaxValueValidator(0.1)],
        help_text="Learning rate for algorithm parameter updates"
    )
    
    adaptation_history = models.JSONField(
        default=list,
        help_text="History of algorithm adaptations for this reviewer"
    )
    
    feature_importance_scores = models.JSONField(
        default=dict,
        help_text="Importance scores for different matching features"
    )
    
    # Explanation Generation
    explanation_templates = models.JSONField(
        default=dict,
        help_text="Templates for generating match explanations"
    )
    
    common_match_patterns = models.JSONField(
        default=list,
        help_text="Common patterns in successful matches"
    )
    
    # Metadata
    total_matches_evaluated = models.PositiveIntegerField(
        default=0,
        help_text="Total number of matches evaluated for this reviewer"
    )
    
    last_feedback_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When feedback was last received"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'pas_reviewer_matching_profiles'
        indexes = [
            models.Index(fields=['matching_accuracy']),
            models.Index(fields=['algorithm_version']),
            models.Index(fields=['last_feedback_date']),
            models.Index(fields=['total_assignments_from_ai']),
        ]
    
    def __str__(self):
        return f"Matching Profile: {self.reviewer_profile.reviewer.get_full_name()}"
    
    def calculate_success_rate(self):
        """Calculate AI matching success rate for this reviewer."""
        if self.total_assignments_from_ai == 0:
            return 0.0
        return self.successful_ai_matches / self.total_assignments_from_ai
    
    def record_match_feedback(self, match_score, editor_selection, editor_feedback=None):
        """Record feedback on a match recommendation."""
        feedback_record = {
            'timestamp': timezone.now().isoformat(),
            'match_score': match_score,
            'editor_selected': editor_selection,
            'feedback': editor_feedback,
        }
        
        if not isinstance(self.match_feedback_history, list):
            self.match_feedback_history = []
        
        self.match_feedback_history.append(feedback_record)
        
        # Keep only last 200 feedback records
        if len(self.match_feedback_history) > 200:
            self.match_feedback_history = self.match_feedback_history[-200:]
        
        # Update counts
        self.total_matches_evaluated += 1
        
        if editor_selection:
            self.successful_ai_matches += 1
        else:
            self.editor_override_count += 1
        
        # Update accuracy
        self.matching_accuracy = self.calculate_success_rate()
        
        self.last_feedback_date = timezone.now()
        self.save()
    
    def adapt_algorithm_parameters(self):
        """Adapt algorithm parameters based on feedback history."""
        if len(self.match_feedback_history) < 10:
            return  # Need minimum feedback for adaptation
        
        # Analyze recent feedback (last 50 entries)
        recent_feedback = self.match_feedback_history[-50:]
        
        # Calculate success rate by score ranges
        high_score_success = 0
        high_score_total = 0
        medium_score_success = 0
        medium_score_total = 0
        
        for feedback in recent_feedback:
            score = feedback['match_score']
            selected = feedback['editor_selected']
            
            if score >= 0.7:
                high_score_total += 1
                if selected:
                    high_score_success += 1
            elif score >= 0.4:
                medium_score_total += 1
                if selected:
                    medium_score_success += 1
        
        # Adjust similarity threshold based on performance
        if high_score_total > 0:
            high_score_rate = high_score_success / high_score_total
            if high_score_rate < 0.5:  # High scores not performing well
                self.similarity_threshold = min(0.8, self.similarity_threshold + 0.1)
            elif high_score_rate > 0.8:  # High scores very successful
                self.similarity_threshold = max(0.1, self.similarity_threshold - 0.05)
        
        # Record adaptation
        adaptation_record = {
            'timestamp': timezone.now().isoformat(),
            'old_threshold': self.similarity_threshold,
            'high_score_rate': high_score_success / high_score_total if high_score_total > 0 else 0,
            'medium_score_rate': medium_score_success / medium_score_total if medium_score_total > 0 else 0,
        }
        
        if not isinstance(self.adaptation_history, list):
            self.adaptation_history = []
        
        self.adaptation_history.append(adaptation_record)
        
        # Keep only last 50 adaptations
        if len(self.adaptation_history) > 50:
            self.adaptation_history = self.adaptation_history[-50:]
        
        self.last_algorithm_update = timezone.now()
        self.save()
    
    def generate_match_explanation(self, match_score, expertise_score, performance_score, availability_score):
        """Generate human-readable explanation for a match."""
        explanation_parts = []
        
        # Expertise explanation
        if expertise_score >= 0.8:
            explanation_parts.append("Excellent expertise match with strong keyword overlap")
        elif expertise_score >= 0.6:
            explanation_parts.append("Good expertise alignment in related research areas")
        elif expertise_score >= 0.4:
            explanation_parts.append("Moderate expertise match with some relevant experience")
        else:
            explanation_parts.append("Limited direct expertise but capable reviewer")
        
        # Performance explanation
        if performance_score >= 0.8:
            explanation_parts.append("Outstanding review performance history")
        elif performance_score >= 0.6:
            explanation_parts.append("Strong track record of quality reviews")
        elif performance_score >= 0.4:
            explanation_parts.append("Reliable reviewer with good performance")
        else:
            explanation_parts.append("Developing reviewer with potential")
        
        # Availability explanation
        if availability_score >= 0.8:
            explanation_parts.append("High availability with light current workload")
        elif availability_score >= 0.6:
            explanation_parts.append("Good availability within current capacity")
        elif availability_score >= 0.4:
            explanation_parts.append("Available but approaching capacity limits")
        else:
            explanation_parts.append("Limited availability due to current commitments")
        
        # Overall assessment
        if match_score >= 0.8:
            overall = "Highly recommended match"
        elif match_score >= 0.6:
            overall = "Good potential match"
        elif match_score >= 0.4:
            overall = "Acceptable match with considerations"
        else:
            overall = "Consider alternative reviewers if available"
        
        return {
            'overall_assessment': overall,
            'detailed_explanation': ". ".join(explanation_parts),
            'score_breakdown': {
                'expertise': expertise_score,
                'performance': performance_score,
                'availability': availability_score,
                'overall': match_score
            }
        }
