"""
User registration and profile forms for PAS Publication Workflow System.
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.html import format_html
from .models import User, UserProfile
import re
import logging

logger = logging.getLogger('pas')


class PASBaseForm(forms.Form):
    """
    Base form class with PAS styling and common functionality.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Apply PAS CSS classes to all form fields
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.TextInput):
                field.widget.attrs.update({'class': 'pas-form-input'})
            elif isinstance(field.widget, forms.EmailInput):
                field.widget.attrs.update({'class': 'pas-form-input'})
            elif isinstance(field.widget, forms.PasswordInput):
                field.widget.attrs.update({'class': 'pas-form-input'})
            elif isinstance(field.widget, forms.Textarea):
                field.widget.attrs.update({'class': 'pas-form-textarea'})
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs.update({'class': 'pas-form-select'})
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': 'rounded border-gray-300 text-blue-600 focus:ring-blue-500'})


class PASModelForm(forms.ModelForm):
    """
    Base model form class with PAS styling.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Apply PAS CSS classes to all form fields
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.TextInput):
                field.widget.attrs.update({'class': 'pas-form-input'})
            elif isinstance(field.widget, forms.EmailInput):
                field.widget.attrs.update({'class': 'pas-form-input'})
            elif isinstance(field.widget, forms.PasswordInput):
                field.widget.attrs.update({'class': 'pas-form-input'})
            elif isinstance(field.widget, forms.Textarea):
                field.widget.attrs.update({'class': 'pas-form-textarea'})
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs.update({'class': 'pas-form-select'})
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': 'rounded border-gray-300 text-blue-600 focus:ring-blue-500'})


class UserRegistrationForm(UserCreationForm, PASModelForm):
    """
    User registration form with role-specific field handling.
    """
    
    email = forms.EmailField(
        required=True,
        help_text="Enter a valid email address. This will be used for account verification."
    )
    
    first_name = forms.CharField(
        max_length=30,
        required=True,
        help_text="Enter your first name"
    )
    
    last_name = forms.CharField(
        max_length=30,
        required=True,
        help_text="Enter your last name"
    )
    
    role = forms.ChoiceField(
        choices=User.ROLE_CHOICES,
        required=True,
        help_text="Select your primary role in the publication workflow",
        widget=forms.RadioSelect(attrs={'class': 'form-radio text-blue-600 focus:ring-blue-500'})
    )
    
    institution = forms.CharField(
        max_length=255,
        required=True,
        help_text="Enter your affiliated institution or organization"
    )
    
    department = forms.CharField(
        max_length=255,
        required=False,
        help_text="Enter your department or division (optional)"
    )
    
    position = forms.CharField(
        max_length=100,
        required=False,
        help_text="Enter your professional position or title (optional)"
    )
    
    phone = forms.CharField(
        max_length=20,
        required=False,
        help_text="Enter your contact phone number (optional)"
    )
    
    # Conditional fields based on role
    expertise_keywords = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        help_text="Enter your research expertise areas and keywords (comma-separated). Required for reviewers and authors."
    )
    
    research_areas = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        help_text="Describe your main research areas and specializations. Required for reviewers."
    )
    
    max_concurrent_reviews = forms.IntegerField(
        initial=3,
        min_value=1,
        max_value=10,
        required=False,
        help_text="Maximum number of concurrent review assignments (for reviewers only)"
    )
    
    # Terms and conditions
    terms_accepted = forms.BooleanField(
        required=True,
        help_text="You must accept the terms and conditions to register"
    )
    
    class Meta:
        model = User
        fields = (
            'username', 'email', 'first_name', 'last_name', 'password1', 'password2',
            'role', 'institution', 'department', 'position', 'phone',
            'expertise_keywords', 'research_areas', 'max_concurrent_reviews'
        )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Customize field widgets and help text
        self.fields['username'].help_text = "Enter a unique username (letters, digits and @/./+/-/_ only)"
        self.fields['password1'].help_text = format_html(
            "Your password must contain at least 8 characters and cannot be entirely numeric.<br>"
            "It should not be too similar to your other personal information."
        )
        self.fields['password2'].help_text = "Enter the same password as before, for verification"
        
        # Set placeholders
        self.fields['username'].widget.attrs.update({'placeholder': 'Choose a username'})
        self.fields['email'].widget.attrs.update({'placeholder': 'your.email@example.com'})
        self.fields['first_name'].widget.attrs.update({'placeholder': 'First Name'})
        self.fields['last_name'].widget.attrs.update({'placeholder': 'Last Name'})
        self.fields['institution'].widget.attrs.update({'placeholder': 'University or Organization'})
        self.fields['department'].widget.attrs.update({'placeholder': 'Department or Division'})
        self.fields['position'].widget.attrs.update({'placeholder': 'Professor, Researcher, Student, etc.'})
        self.fields['phone'].widget.attrs.update({'placeholder': '+1234567890'})
        self.fields['expertise_keywords'].widget.attrs.update({
            'placeholder': 'Plant Biology, Soil Science, Agricultural Engineering, etc.'
        })
        self.fields['research_areas'].widget.attrs.update({
            'placeholder': 'Describe your main research focus and areas of expertise...'
        })

    def clean_email(self):
        """Validate email uniqueness."""
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise ValidationError("A user with this email address already exists.")
        return email

    def clean_username(self):
        """Validate username format and uniqueness."""
        username = self.cleaned_data['username']
        
        # Check format
        if not re.match(r'^[\w.@+-]+$', username):
            raise ValidationError(
                "Username may only contain letters, digits and @/./+/-/_ characters."
            )
        
        # Check uniqueness
        if User.objects.filter(username=username).exists():
            raise ValidationError("A user with this username already exists.")
            
        return username

    def clean(self):
        """Perform cross-field validation based on role."""
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        expertise_keywords = cleaned_data.get('expertise_keywords')
        research_areas = cleaned_data.get('research_areas')
        
        # Role-specific validation
        if role in ['author', 'reviewer']:
            if not expertise_keywords:
                self.add_error('expertise_keywords', 
                    f"Expertise keywords are required for {dict(User.ROLE_CHOICES)[role].lower()}s.")
        
        if role == 'reviewer':
            if not research_areas:
                self.add_error('research_areas', 
                    "Research areas description is required for reviewers.")
        
        return cleaned_data

    def save(self, commit=True):
        """Save user with additional profile setup."""
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = self.cleaned_data['role']
        user.institution = self.cleaned_data['institution']
        user.department = self.cleaned_data.get('department', '')
        user.position = self.cleaned_data.get('position', '')
        user.phone = self.cleaned_data.get('phone', '')
        user.expertise_keywords = self.cleaned_data.get('expertise_keywords', '')
        user.research_areas = self.cleaned_data.get('research_areas', '')
        
        if self.cleaned_data['role'] == 'reviewer':
            user.max_concurrent_reviews = self.cleaned_data.get('max_concurrent_reviews', 3)
        
        if commit:
            user.save()
            # Create associated profile
            UserProfile.objects.create(user=user)
        
        return user


class PASLoginForm(AuthenticationForm):
    """
    Custom login form with PAS styling and enhanced functionality.
    """
    
    username = forms.CharField(
        max_length=254,
        widget=forms.TextInput(attrs={
            'class': 'pas-form-input',
            'placeholder': 'Username or email address',
            'autocomplete': 'username',
        }),
        help_text="Enter your username or email address"
    )
    
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'pas-form-input',
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password',
        }),
    )
    
    remember_me = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'rounded border-gray-300 text-blue-600 focus:ring-blue-500'
        }),
        help_text="Keep me signed in for 30 days"
    )
    
    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        
        # Allow login with email as well as username
        self.username_field = User._meta.get_field(User.USERNAME_FIELD)
    
    def clean_username(self):
        """Allow login with either username or email."""
        username_or_email = self.cleaned_data['username']
        
        # Try to find user by email if username doesn't exist
        if '@' in username_or_email:
            try:
                user = User.objects.get(email=username_or_email)
                return user.username
            except User.DoesNotExist:
                pass  # Will be handled by parent clean method
        
        return username_or_email
    
    def confirm_login_allowed(self, user):
        """
        Controls whether the given User may log in. This is a policy setting,
        independent of end-user authentication. This default behavior is to
        allow login by active users, and reject login by inactive users.
        """
        super().confirm_login_allowed(user)
        
        # Additional PAS-specific checks can be added here
        # For example, we could check email verification status
        # but we'll allow login and handle it in the view


class QuickRegistrationForm(PASModelForm):
    """
    Simplified registration form for quick user creation (admin use).
    """
    
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput,
        help_text="Enter a strong password"
    )
    
    password2 = forms.CharField(
        label="Password confirmation",
        widget=forms.PasswordInput,
        help_text="Enter the same password as before, for verification"
    )
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'role', 'institution')
    
    def clean_password2(self):
        """Validate password confirmation."""
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("The two password fields didn't match.")
        return password2

    def save(self, commit=True):
        """Save user with hashed password."""
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
            UserProfile.objects.create(user=user)
        return user


class ProfileCompletionForm(PASModelForm):
    """
    Form for completing user profile after registration.
    """
    
    bio = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 4}),
        required=False,
        help_text="Brief professional biography or description"
    )
    
    website = forms.URLField(
        required=False,
        help_text="Personal or professional website URL"
    )
    
    orcid = forms.CharField(
        max_length=19,
        required=False,
        help_text="ORCID identifier (format: 0000-0000-0000-0000)"
    )
    
    google_scholar = forms.URLField(
        required=False,
        help_text="Google Scholar profile URL"
    )
    
    linkedin = forms.URLField(
        required=False,
        help_text="LinkedIn profile URL"
    )
    
    class Meta:
        model = UserProfile
        fields = ('bio', 'website', 'orcid', 'google_scholar', 'linkedin')
    
    def clean_orcid(self):
        """Validate ORCID format."""
        orcid = self.cleaned_data.get('orcid')
        if orcid and not re.match(r'^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$', orcid):
            raise ValidationError(
                "ORCID must be in the format: 0000-0000-0000-0000 (with digits or X for the last character)"
            )
        return orcid


class EmailVerificationResendForm(PASBaseForm):
    """
    Form for resending email verification.
    """
    
    email = forms.EmailField(
        help_text="Enter the email address you registered with"
    )
    
    def clean_email(self):
        """Validate that email exists and is not already verified."""
        email = self.cleaned_data['email']
        try:
            user = User.objects.get(email=email)
            if user.email_verified:
                raise ValidationError("This email address is already verified.")
        except User.DoesNotExist:
            raise ValidationError("No account found with this email address.")
        return email


class ReviewerAvailabilityForm(PASModelForm):
    """
    Form for reviewers to update their availability settings.
    """
    
    class Meta:
        model = User
        fields = ('is_available', 'max_concurrent_reviews', 'expertise_keywords', 'research_areas')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['is_available'].help_text = "Check this if you are available for review assignments"
        self.fields['max_concurrent_reviews'].help_text = "Maximum number of reviews you can handle simultaneously"
        self.fields['expertise_keywords'].widget = forms.Textarea(attrs={'rows': 3})
        self.fields['research_areas'].widget = forms.Textarea(attrs={'rows': 3})


class UserEditForm(PASModelForm):
    """
    Form for editing user information (admin use).
    """
    
    class Meta:
        model = User
        fields = (
            'username', 'email', 'first_name', 'last_name', 'role', 
            'institution', 'department', 'position', 'phone',
            'expertise_keywords', 'research_areas', 'is_available',
            'max_concurrent_reviews', 'email_verified', 'is_active'
        )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['expertise_keywords'].widget = forms.Textarea(attrs={'rows': 3})
        self.fields['research_areas'].widget = forms.Textarea(attrs={'rows': 3})


# Research areas choices for Philippine Agricultural Sciences
RESEARCH_AREAS_CHOICES = [
    ('agricultural_chemistry', 'Agricultural Chemistry'),
    ('agricultural_economics', 'Agricultural Economics and Agribusiness Management'),
    ('agricultural_engineering', 'Agricultural Engineering'),
    ('agricultural_extension', 'Agricultural Extension and Rural Sociology'),
    ('animal_biotechnology', 'Animal Biotechnology'),
    ('animal_physiology', 'Animal Physiology'),
    ('community_development', 'Community Development'),
    ('crop_breeding', 'Crop Breeding and Genetics'),
    ('crop_physiology', 'Crop Physiology'),
    ('crop_production', 'Crop Production and Management'),
    ('crop_protection', 'Crop Protection'),
    ('crop_science', 'Crop Science and Statistics'),
    ('entomology', 'Entomology'),
    ('fisheries', 'Fisheries and Marine Sciences'),
    ('food_processing', 'Food/Crop Processing/Storage'),
    ('food_science', 'Food Science'),
    ('insect_taxonomy', 'Insect Taxonomy and Systematics'),
    ('land_water_resources', 'Land and Water Resources Engineering'),
    ('plant_pathology', 'Plant Pathology'),
    ('postharvest_technology', 'Postharvest Technology'),
    ('soil_science', 'Soil Science'),
    ('weed_science', 'Weed Science'),
]


class AuthorProfileForm(PASModelForm):
    """
    Comprehensive profile form for authors.
    """
    
    # Basic professional information
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    position = forms.CharField(max_length=100, required=False)
    institution = forms.CharField(max_length=255, required=True)
    department = forms.CharField(max_length=255, required=False)
    phone = forms.CharField(max_length=20, required=False)
    
    # Research expertise
    research_areas = forms.MultipleChoiceField(
        choices=RESEARCH_AREAS_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=True,
        help_text="Select your primary research areas (choose 3-5 main areas)"
    )
    expertise_keywords = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=True,
        help_text="Enter specific research keywords (comma-separated). These help identify appropriate reviewers."
    )
    
    # Profile data
    bio = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 4}),
        required=False,
        help_text="Brief professional biography (may be included in published manuscripts)"
    )
    orcid = forms.CharField(
        max_length=19,
        required=False,
        help_text="ORCID identifier (format: 0000-0000-0000-0000)"
    )
    google_scholar = forms.URLField(
        required=False,
        help_text="Google Scholar profile URL"
    )
    website = forms.URLField(
        required=False,
        help_text="Personal or professional website"
    )
    linkedin = forms.URLField(
        required=False,
        help_text="LinkedIn profile URL"
    )
    
    # Communication preferences
    email_notifications = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Receive email notifications for submission updates"
    )
    notification_frequency = forms.ChoiceField(
        choices=User._meta.get_field('notification_frequency').choices,
        required=True,
        initial='immediate'
    )
    
    class Meta:
        model = User
        fields = (
            'first_name', 'last_name', 'position', 'institution', 'department', 'phone',
            'expertise_keywords', 'email_notifications', 'notification_frequency'
        )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            # Pre-populate research areas
            if self.user.research_areas:
                areas = [area.strip() for area in self.user.research_areas.split(',')]
                self.fields['research_areas'].initial = areas
            
            # Pre-populate profile data
            if hasattr(self.user, 'profile'):
                profile = self.user.profile
                self.fields['bio'].initial = profile.bio
                self.fields['orcid'].initial = profile.orcid
                self.fields['google_scholar'].initial = profile.google_scholar
                self.fields['website'].initial = profile.website
                self.fields['linkedin'].initial = profile.linkedin
    
    def clean_orcid(self):
        """Validate ORCID format."""
        orcid = self.cleaned_data.get('orcid')
        if orcid and not re.match(r'^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$', orcid):
            raise ValidationError(
                "ORCID must be in the format: 0000-0000-0000-0000 (with digits or X for the last character)"
            )
        return orcid
    
    def clean_research_areas(self):
        """Validate research areas selection."""
        areas = self.cleaned_data.get('research_areas')
        if not areas:
            raise ValidationError("Please select at least one research area.")
        if len(areas) > 8:
            raise ValidationError("Please select no more than 8 research areas to maintain focus.")
        return areas
    
    def save(self, commit=True):
        """Save user and profile data."""
        user = super().save(commit=commit)
        
        if commit:
            # Save research areas as comma-separated string
            research_areas = self.cleaned_data.get('research_areas', [])
            user.research_areas = ', '.join(research_areas)
            user.save(update_fields=['research_areas'])
            
            # Update profile
            profile, created = UserProfile.objects.get_or_create(user=user)
            profile.bio = self.cleaned_data.get('bio', '')
            profile.orcid = self.cleaned_data.get('orcid', '')
            profile.google_scholar = self.cleaned_data.get('google_scholar', '')
            profile.website = self.cleaned_data.get('website', '')
            profile.linkedin = self.cleaned_data.get('linkedin', '')
            profile.save()
        
        return user


class ReviewerProfileForm(PASModelForm):
    """
    Comprehensive profile form for reviewers.
    """
    
    # Basic professional information
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    position = forms.CharField(max_length=100, required=True)
    institution = forms.CharField(max_length=255, required=True)
    department = forms.CharField(max_length=255, required=False)
    phone = forms.CharField(max_length=20, required=False)
    
    # Research expertise
    research_areas = forms.MultipleChoiceField(
        choices=RESEARCH_AREAS_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=True,
        help_text="Select your primary research areas for manuscript matching (3-5 main areas)"
    )
    expertise_keywords = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=True,
        help_text="Specific expertise keywords (comma-separated). Critical for AI matching system."
    )
    
    # Professional credentials
    bio = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        help_text="Brief professional biography"
    )
    orcid = forms.CharField(
        max_length=19,
        required=False,
        help_text="ORCID identifier for publication verification"
    )
    google_scholar = forms.URLField(
        required=False,
        help_text="Google Scholar profile URL"
    )
    h_index = forms.IntegerField(
        required=False,
        min_value=0,
        help_text="H-index (if known)"
    )
    
    # Review preferences and availability
    is_available = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Available for new review assignments"
    )
    max_concurrent_reviews = forms.ChoiceField(
        choices=[(i, f"{i} review{'s' if i != 1 else ''} at a time") for i in range(1, 6)],
        required=True,
        initial=3,
        help_text="Maximum concurrent review assignments"
    )
    preferred_frequency = forms.ChoiceField(
        choices=[
            ('light', 'Light Load (1-2 reviews per quarter)'),
            ('moderate', 'Moderate Load (3-5 reviews per quarter)'),
            ('heavy', 'Heavy Load (6+ reviews per quarter)'),
        ],
        required=True,
        initial='moderate',
        help_text="Preferred review workload"
    )
    
    # Communication preferences
    email_notifications = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Email notifications for review invitations"
    )
    deadline_reminders = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Email reminders about upcoming deadlines"
    )
    response_time_preference = forms.ChoiceField(
        choices=[
            ('1-2', '1-2 days to respond to invitations'),
            ('3-5', '3-5 days to respond to invitations'),
            ('5-7', 'Up to 7 days to respond to invitations'),
        ],
        required=True,
        initial='3-5',
        help_text="Preferred response time for review invitations"
    )
    
    # AI and learning preferences
    allow_ai_learning = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Allow AI to learn from my review responses for better matching"
    )
    performance_tracking = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Track my review performance for quality metrics"
    )
    
    class Meta:
        model = User
        fields = (
            'first_name', 'last_name', 'position', 'institution', 'department', 'phone',
            'expertise_keywords', 'is_available', 'max_concurrent_reviews', 'email_notifications'
        )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            # Pre-populate research areas
            if self.user.research_areas:
                areas = [area.strip() for area in self.user.research_areas.split(',')]
                self.fields['research_areas'].initial = areas
            
            # Pre-populate profile data
            if hasattr(self.user, 'profile'):
                profile = self.user.profile
                self.fields['bio'].initial = profile.bio
                self.fields['orcid'].initial = profile.orcid
                self.fields['google_scholar'].initial = profile.google_scholar
    
    def clean_research_areas(self):
        """Validate research areas selection for reviewers."""
        areas = self.cleaned_data.get('research_areas')
        if not areas:
            raise ValidationError("Please select at least one research area.")
        if len(areas) < 2:
            raise ValidationError("Reviewers should select at least 2 research areas for better manuscript matching.")
        if len(areas) > 6:
            raise ValidationError("Please select no more than 6 research areas to maintain focus.")
        return areas


class EditorProfileForm(PASModelForm):
    """
    Profile form for journal editors and section editors.
    """
    
    # Basic professional information
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    position = forms.CharField(max_length=100, required=True)
    institution = forms.CharField(max_length=255, required=True)
    department = forms.CharField(max_length=255, required=False)
    phone = forms.CharField(max_length=20, required=False)
    
    # Editorial expertise
    research_areas = forms.MultipleChoiceField(
        choices=RESEARCH_AREAS_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=True,
        help_text="Research areas you can assess and oversee"
    )
    expertise_keywords = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        help_text="Editorial expertise keywords (optional)"
    )
    
    # Professional credentials
    bio = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        help_text="Editorial background and experience"
    )
    orcid = forms.CharField(
        max_length=19,
        required=False,
        help_text="ORCID identifier"
    )
    google_scholar = forms.URLField(
        required=False,
        help_text="Google Scholar profile URL"
    )
    
    # Editorial preferences
    assessment_preference = forms.ChoiceField(
        choices=[
            ('standard', 'Standard (Day 1: Scope, Days 2-4: Full review)'),
            ('accelerated', 'Accelerated (Complete within 2-3 days)'),
            ('thorough', 'Thorough (Up to 5 days for complex manuscripts)'),
        ],
        required=True,
        initial='standard',
        help_text="Preferred assessment timeline"
    )
    max_concurrent_assessments = forms.ChoiceField(
        choices=[(i, f"{i} manuscript{'s' if i != 1 else ''} at a time") for i in range(1, 9)],
        required=True,
        initial=5,
        help_text="Maximum concurrent manuscript assessments"
    )
    
    # Communication preferences
    email_notifications = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Email notifications for new assignments"
    )
    deadline_reminders = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Deadline reminder emails"
    )
    
    class Meta:
        model = User
        fields = (
            'first_name', 'last_name', 'position', 'institution', 'department', 'phone',
            'expertise_keywords', 'email_notifications'
        )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            # Pre-populate research areas
            if self.user.research_areas:
                areas = [area.strip() for area in self.user.research_areas.split(',')]
                self.fields['research_areas'].initial = areas
            
            # Pre-populate profile data
            if hasattr(self.user, 'profile'):
                profile = self.user.profile
                self.fields['bio'].initial = profile.bio
                self.fields['orcid'].initial = profile.orcid
                self.fields['google_scholar'].initial = profile.google_scholar


class AdministratorProfileForm(PASModelForm):
    """
    Profile form for system administrators.
    """
    
    # Basic information
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    position = forms.CharField(max_length=100, required=True)
    institution = forms.CharField(max_length=255, required=True, initial="Philippine Agricultural Sciences")
    phone = forms.CharField(max_length=20, required=False)
    
    # Secondary contact
    secondary_email = forms.EmailField(
        required=False,
        help_text="Backup email address"
    )
    
    # System monitoring preferences
    alert_priority = forms.ChoiceField(
        choices=[
            ('critical', 'Critical only'),
            ('high', 'High & Critical'),
            ('medium', 'Medium, High & Critical'),
            ('all', 'All alerts'),
        ],
        required=True,
        initial='high',
        help_text="Alert priority level"
    )
    notification_method = forms.ChoiceField(
        choices=[
            ('email', 'Email only'),
            ('dashboard', 'Dashboard only'),
            ('both', 'Email + Dashboard'),
        ],
        required=True,
        initial='both',
        help_text="Notification delivery method"
    )
    
    # Security settings
    session_timeout = forms.ChoiceField(
        choices=[
            ('30', '30 minutes'),
            ('60', '1 hour'),
            ('120', '2 hours'),
            ('240', '4 hours'),
        ],
        required=True,
        initial='120',
        help_text="Session timeout preference"
    )
    
    # Profile information
    bio = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        help_text="Administrative role description"
    )
    
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'position', 'institution', 'phone')
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user and hasattr(self.user, 'profile'):
            profile = self.user.profile
            self.fields['bio'].initial = profile.bio


class ExpertiseManagementForm(PASBaseForm):
    """
    Form for managing expertise keywords and research areas.
    """
    
    research_areas = forms.MultipleChoiceField(
        choices=RESEARCH_AREAS_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=True,
        help_text="Select your research areas"
    )
    
    expertise_keywords = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 4}),
        required=True,
        help_text="Enter specific expertise keywords (comma-separated)"
    )
    
    keyword_suggestions = forms.CharField(
        widget=forms.HiddenInput(),
        required=False,
        help_text="AI-suggested keywords based on your profile"
    )
    
    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        
        # Pre-populate with current data
        if user.research_areas:
            areas = [area.strip() for area in user.research_areas.split(',')]
            self.fields['research_areas'].initial = areas
        
        self.fields['expertise_keywords'].initial = user.expertise_keywords
    
    def clean_expertise_keywords(self):
        """Validate and clean expertise keywords."""
        keywords = self.cleaned_data.get('expertise_keywords', '')
        
        # Split by comma and clean
        keyword_list = [k.strip().lower() for k in keywords.split(',') if k.strip()]
        
        # Remove duplicates while preserving order
        seen = set()
        unique_keywords = []
        for keyword in keyword_list:
            if keyword not in seen:
                seen.add(keyword)
                unique_keywords.append(keyword)
        
        if len(unique_keywords) < 3:
            raise ValidationError("Please provide at least 3 expertise keywords.")
        
        if len(unique_keywords) > 20:
            raise ValidationError("Please limit to 20 expertise keywords for better matching.")
        
        return ', '.join(unique_keywords)
    
    def save(self):
        """Save expertise data to user."""
        research_areas = self.cleaned_data.get('research_areas', [])
        expertise_keywords = self.cleaned_data.get('expertise_keywords', '')
        
        self.user.research_areas = ', '.join(research_areas)
        self.user.expertise_keywords = expertise_keywords
        self.user.save(update_fields=['research_areas', 'expertise_keywords'])
        
        return self.user


class ProfileVisibilityForm(PASBaseForm):
    """
    Form for managing profile visibility and privacy settings.
    """
    
    show_email = forms.BooleanField(
        required=False,
        help_text="Show email address in public profile"
    )
    show_phone = forms.BooleanField(
        required=False,
        help_text="Show phone number in public profile"
    )
    show_institution = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Show institution affiliation"
    )
    show_research_areas = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Show research areas and expertise"
    )
    allow_contact = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Allow other users to contact you through the system"
    )
    
    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)


class PASPasswordResetForm(PASBaseForm):
    """
    Custom password reset form with enhanced security and validation.
    """
    
    email = forms.EmailField(
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': 'pas-form-input',
            'placeholder': 'Enter your email address',
            'autocomplete': 'email',
        }),
        help_text="Enter the email address associated with your account"
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].widget.attrs.update({
            'autofocus': True,
        })
    
    def clean_email(self):
        """Validate email exists and account is active."""
        email = self.cleaned_data.get('email')
        
        if not email:
            raise ValidationError("Email address is required.")
        
        # Check if user exists
        try:
            user = User.objects.get(email=email)
            
            if not user.is_active:
                raise ValidationError(
                    "This account has been deactivated. Please contact support for assistance."
                )
            
            # Store user for later use in view
            self.user_cache = user
            
        except User.DoesNotExist:
            # Don't reveal that user doesn't exist for security
            # But still raise an error to prevent enumeration
            logger.warning(f"Password reset attempted for non-existent email: {email}")
            raise ValidationError(
                "If this email address exists in our system, you will receive a password reset link."
            )
        
        return email
    
    def get_users(self, email):
        """
        Get users associated with email (required by Django's password reset views).
        """
        return User.objects.filter(email__iexact=email, is_active=True)


class PASSetPasswordForm(PASBaseForm):
    """
    Custom set password form with enhanced password requirements and validation.
    """
    
    new_password1 = forms.CharField(
        label="New password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'pas-form-input',
            'placeholder': 'Enter new password',
            'autocomplete': 'new-password',
        }),
        help_text=(
            "Your password must contain at least 8 characters and should include "
            "a mix of letters, numbers, and special characters."
        )
    )
    
    new_password2 = forms.CharField(
        label="Confirm new password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'pas-form-input',
            'placeholder': 'Confirm new password',
            'autocomplete': 'new-password',
        }),
        help_text="Enter the same password as above, for verification"
    )
    
    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
    
    def clean_new_password1(self):
        """Validate password strength."""
        password = self.cleaned_data.get('new_password1')
        
        if not password:
            raise ValidationError("Password is required.")
        
        # Custom password validation
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters long.")
        
        # Check for at least one letter and one digit
        if not re.search(r'[A-Za-z]', password):
            raise ValidationError("Password must contain at least one letter.")
        
        if not re.search(r'\d', password):
            raise ValidationError("Password must contain at least one number.")
        
        # Check if password is too similar to user info
        if self.user:
            user_info = [
                self.user.username.lower(),
                self.user.email.lower(),
                self.user.first_name.lower(),
                self.user.last_name.lower(),
            ]
            
            for info in user_info:
                if info and info in password.lower():
                    raise ValidationError(
                        "Password is too similar to your personal information."
                    )
        
        # Check for common passwords
        common_passwords = [
            'password', '12345678', 'qwerty123', 'password123', 
            'admin123', 'welcome123', 'letmein123'
        ]
        
        if password.lower() in [cp.lower() for cp in common_passwords]:
            raise ValidationError("This password is too common. Please choose a stronger password.")
        
        return password
    
    def clean_new_password2(self):
        """Validate password confirmation."""
        password1 = self.cleaned_data.get('new_password1')
        password2 = self.cleaned_data.get('new_password2')
        
        if password1 and password2:
            if password1 != password2:
                raise ValidationError("The two password fields didn't match.")
        
        return password2
    
    def save(self, commit=True):
        """Save the new password."""
        password = self.cleaned_data["new_password1"]
        self.user.set_password(password)
        
        if commit:
            self.user.save()
            
            # Log password change activity
            from .models import UserActivityLog
            UserActivityLog.log_activity(
                user=self.user,
                action='password_reset',
                description='Password reset completed successfully'
            )
        
        return self.user


class PasswordResetConfirmForm(PASBaseForm):
    """
    Form for confirming password reset with token validation.
    """
    
    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
    
    def clean(self):
        """Validate that user account is still active."""
        cleaned_data = super().clean()
        
        if self.user and not self.user.is_active:
            raise ValidationError(
                "This account has been deactivated. Please contact support for assistance."
            )
        
        return cleaned_data