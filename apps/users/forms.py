"""
User registration and profile forms for PAS Publication Workflow System.
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.utils.html import format_html
from .models import User, UserProfile
import re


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