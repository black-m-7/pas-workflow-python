# CLAUDE.md - PAS Manuscript Workflow System Development Guide

## Claude Instructions
- always read PLANNING.md at the start of every new conversation
- check TASKS.md before starting your work
- mark completed tasks immediately
- add newly discovered tasks to TASKS.md

## Session Summary - Current Progress

### ✅ Completed: Task 1.1 - Development Environment Setup (December 31, 2024)

**Project Foundation Established:**
- Created comprehensive GitHub repository structure following Django best practices
- Established proper directory hierarchy: core/, apps/, static/, templates/, tests/, requirements/, docs/
- Set up all Django application directories: users, manuscripts, workflow, notifications, dashboard, reviews, common, api

**Development Environment Configured:**
- Python 3.13.7 confirmed available and virtual environment created at `venv/`
- Comprehensive dependency management with requirements files:
  - `requirements/base.txt` - Core Django 5.0+ stack with PostgreSQL, Redis, AI libraries
  - `requirements/development.txt` - Testing, debugging, and development tools
  - `requirements/production.txt` - Production-optimized dependencies

**Docker Containerization:**
- Created `docker-compose.dev.yml` for local development with PostgreSQL, Redis, and MailHog
- Configured `Dockerfile` with Python 3.11, Node.js, and multi-stage build process
- Container setup includes database, caching, and email testing services

**IDE & Development Tools:**
- Complete VS Code configuration in `.vscode/` directory:
  - Python debugging and testing configurations
  - Recommended extensions for Django development
  - Code formatting and linting integration
- Code quality tools configured:
  - Black for code formatting (88 character line length)
  - Flake8 for linting with Django-specific rules
  - isort for import organization
  - pre-commit hooks for automated quality checks
- `pyproject.toml` with pytest, coverage, and tool configurations

**Frontend Build System:**
- Tailwind CSS 3.3+ configuration with academic blue & green design system
- Custom CSS components library following PAS design specifications
- Node.js package.json with build scripts for CSS compilation
- Comprehensive design tokens and component classes in `static/css/input.css`

**Environment & Configuration:**
- Detailed `.env.example` template with all required environment variables:
  - Database URLs (PostgreSQL)
  - Redis caching configuration
  - Google Cloud Platform integration settings
  - Postmark email service configuration
  - Security and monitoring configurations
- Professional `README.md` with project overview, quick start guide, and documentation links

**Documentation:**
- Comprehensive setup guide in `docs/SETUP_GUIDE.md`:
  - Multiple installation options for PostgreSQL and Redis
  - Docker alternative setup instructions
  - Troubleshooting section for common issues
  - Development workflow guidelines

### 🔍 System Verification Status:
- **Python**: ✅ Version 3.13.7 confirmed
- **PostgreSQL**: ❓ Not installed locally (setup guide provided)
- **Redis**: ❓ Not installed locally (setup guide provided with Docker alternative)
- **Node.js**: ✅ Available (confirmed via npm in PATH)
- **Docker**: ✅ Available and configured
- **Git**: ✅ Repository initialized with proper .gitignore

### 📋 Ready for Next Phase:
- **Task 1.2**: Django Project Initialization
  - Create new Django 5.0+ project structure
  - Configure settings for multiple environments
  - Set up custom User model with role-based permissions
  - Initialize database schema and migrations

**Current Status**: All foundational components are in place. The development environment is fully configured and ready for Django project creation. Both local development (with PostgreSQL/Redis installation) and containerized development (using Docker) options are available.

## Project Overview for Claude Code Sessions

**Project Name:** PAS (Philippine Agricultural Sciences) Manuscript Workflow System  
**Architecture:** Monolithic Django application with service layer pattern  
**Development Approach:** Test-driven development with comprehensive coverage

## Complete Technology Stack

### Backend Framework & Core
```python
# Core Framework
Django==5.0.1                    # Main web framework
django-extensions==3.2.3         # Development utilities
django-environ==0.11.2           # Environment variable management
gunicorn==21.2.0                 # WSGI HTTP Server for production
whitenoise==6.6.0                # Static file serving

# Database & ORM
psycopg2-binary==2.9.9           # PostgreSQL adapter
django-model-utils==4.3.0        # Model utilities and mixins

# Caching & Performance
django-redis==5.4.0              # Redis integration for Django
redis==5.0.1                     # Redis Python client

# API & Serialization
djangorestframework==3.14.0      # REST API framework
django-filter==23.3.0            # Filtering for DRF
django-cors-headers==4.3.1       # CORS handling

# Authentication & Security
django-allauth==0.57.0           # Authentication system
cryptography==41.0.0             # Cryptographic utilities
```

### Google Cloud Platform Services
```yaml
# Database
Cloud SQL (PostgreSQL 14+):
  - Managed PostgreSQL database
  - Automated backups and point-in-time recovery
  - Read replicas for performance scaling
  - SSL encryption and private IP

# File Storage
Cloud Storage:
  - Secure file storage with lifecycle management
  - Signed URLs for controlled access
  - Automatic virus scanning integration
  - Cross-region replication

# Caching
Memorystore (Redis):
  - Managed Redis for session storage
  - High availability with automatic failover
  - VPC-native networking
  - Monitoring and alerting

# Background Processing
Cloud Tasks:
  - HTTP-based task queue service
  - Automatic retry with exponential backoff
  - Rate limiting and throttling
  - Integration with Cloud Monitoring

# Application Hosting
Cloud Run:
  - Serverless container platform
  - Automatic scaling to zero
  - Pay-per-request pricing
  - Custom domains and SSL

# CI/CD & Deployment
Cloud Build:
  - Automated builds from GitHub
  - Multi-stage Docker builds
  - Secret management integration
  - Deployment to multiple environments

# Monitoring & Logging
Cloud Monitoring + Cloud Logging:
  - Application performance monitoring
  - Centralized log aggregation
  - Custom dashboards and alerts
  - Integration with Sentry for errors
```

### Email & Communication
```python
# Email Service
postmark==0.5.1                  # Transactional email service
django-postmark==0.5.1           # Django integration

# Configuration
POSTMARK_CONFIG = {
    'api_token': env('POSTMARK_TOKEN'),
    'sender_signature': 'notifications@pas-workflow.edu',
    'track_opens': True,
    'track_links': True,
    'templates': {
        'submission_confirmation': 'submission-received',
        'review_assignment': 'reviewer-invitation',
        'deadline_reminder': 'deadline-alert',
        'status_update': 'manuscript-status',
        'final_decision': 'publication-decision'
    }
}
```

### Frontend Technology Stack
```html
<!-- HTMX for Dynamic Interactions -->
<script src="https://unpkg.com/htmx.org@1.9.6"></script>

<!-- Tailwind CSS for Styling -->
<script src="https://cdn.tailwindcss.com"></script>

<!-- Minimal JavaScript -->
<script src="{% static 'js/pas-interactions.js' %}"></script>
```

### File Processing & AI
```python
# File Handling
Pillow==10.0.1                   # Image processing
python-magic==0.4.27             # File type detection
django-storages==1.14.2          # Storage backends

# Google Cloud AI Services
google-cloud-aiplatform==1.38.0  # AI Platform for ML models
google-cloud-language==2.11.0    # Natural Language API
google-cloud-storage==2.10.0     # Cloud Storage client

# AI/ML Libraries
scikit-learn==1.3.0              # Machine learning algorithms
pandas==2.1.0                    # Data manipulation
numpy==1.24.0                    # Numerical computing
```

### Development & Testing Tools
```python
# Testing Framework
pytest==7.4.3                    # Testing framework
pytest-django==4.7.0             # Django integration for pytest
factory-boy==3.3.0               # Test data factories
coverage==7.3.0                  # Code coverage reporting

# Development Tools
django-debug-toolbar==4.2.0      # Development debugging
pre-commit==3.5.0                # Git hooks for code quality
black==23.9.1                    # Code formatting
flake8==6.1.0                    # Linting
isort==5.12.0                    # Import sorting

# Monitoring & Error Tracking
sentry-sdk==1.38.0               # Error monitoring
google-cloud-monitoring==2.16.0  # Performance monitoring
google-cloud-logging==3.8.0      # Centralized logging
```

## Design System & UI Framework

### CSS Architecture with Tailwind CSS
```css
/* Design Tokens Configuration */
:root {
  /* Colors - Academic Blue & Green Theme */
  --color-primary: #1e40af;        /* Blue 700 */
  --color-primary-light: #3b82f6;  /* Blue 500 */
  --color-primary-dark: #1e3a8a;   /* Blue 800 */
  
  --color-secondary: #059669;      /* Emerald 600 */
  --color-secondary-light: #10b981; /* Emerald 500 */
  --color-secondary-dark: #047857; /* Emerald 700 */
  
  --color-success: #10b981;        /* Emerald 500 */
  --color-warning: #f59e0b;        /* Amber 500 */
  --color-error: #ef4444;          /* Red 500 */
  --color-info: #3b82f6;           /* Blue 500 */
  
  /* Neutral Colors */
  --color-gray-50: #f8fafc;
  --color-gray-100: #f1f5f9;
  --color-gray-200: #e2e8f0;
  --color-gray-300: #cbd5e1;
  --color-gray-400: #94a3b8;
  --color-gray-500: #64748b;
  --color-gray-600: #475569;
  --color-gray-700: #334155;
  --color-gray-800: #1e293b;
  --color-gray-900: #0f172a;
  
  /* Typography */
  --font-family-sans: 'Inter', system-ui, -apple-system, sans-serif;
  --font-family-mono: 'JetBrains Mono', Monaco, 'Cascadia Code', monospace;
  
  /* Spacing Scale */
  --spacing-xs: 0.25rem;   /* 4px */
  --spacing-sm: 0.5rem;    /* 8px */
  --spacing-md: 1rem;      /* 16px */
  --spacing-lg: 1.5rem;    /* 24px */
  --spacing-xl: 2rem;      /* 32px */
  --spacing-2xl: 3rem;     /* 48px */
  --spacing-3xl: 4rem;     /* 64px */
  
  /* Border Radius */
  --radius-sm: 0.375rem;   /* 6px */
  --radius-md: 0.5rem;     /* 8px */
  --radius-lg: 0.75rem;    /* 12px */
  --radius-xl: 1rem;       /* 16px */
  --radius-full: 9999px;   /* Full rounded */
  
  /* Box Shadows */
  --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
  --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1);
  --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1);
  --shadow-xl: 0 20px 25px -5px rgb(0 0 0 / 0.1);
}
```

### Component System with Tailwind
```css
/* Custom Component Classes */
@layer components {
  /* Card Components */
  .pas-card {
    @apply bg-white rounded-xl shadow-md border border-gray-200 p-6;
  }
  
  .pas-card-header {
    @apply flex items-center justify-between mb-6 pb-4 border-b border-gray-100;
  }
  
  .pas-card-title {
    @apply text-xl font-semibold text-gray-900;
  }
  
  .pas-card-subtitle {
    @apply text-sm text-gray-600 mt-1;
  }
  
  /* Button Components */
  .pas-btn {
    @apply inline-flex items-center px-4 py-2 rounded-lg font-medium text-sm 
           transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2;
  }
  
  .pas-btn-primary {
    @apply pas-btn bg-blue-600 text-white hover:bg-blue-700 focus:ring-blue-500
           shadow-sm hover:shadow-md;
  }
  
  .pas-btn-secondary {
    @apply pas-btn bg-gray-100 text-gray-700 hover:bg-gray-200 focus:ring-gray-500
           border border-gray-300;
  }
  
  .pas-btn-success {
    @apply pas-btn bg-emerald-600 text-white hover:bg-emerald-700 focus:ring-emerald-500
           shadow-sm hover:shadow-md;
  }
  
  .pas-btn-outline {
    @apply pas-btn bg-transparent border-2 border-blue-600 text-blue-600 
           hover:bg-blue-600 hover:text-white focus:ring-blue-500;
  }
  
  .pas-btn-sm {
    @apply px-3 py-1.5 text-xs;
  }
  
  .pas-btn-lg {
    @apply px-6 py-3 text-base;
  }
  
  /* Form Components */
  .pas-form-group {
    @apply mb-6;
  }
  
  .pas-form-label {
    @apply block text-sm font-medium text-gray-700 mb-2;
  }
  
  .pas-form-input {
    @apply w-full px-3 py-2 border border-gray-300 rounded-lg text-sm
           focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500
           placeholder-gray-400 transition-colors duration-200;
  }
  
  .pas-form-textarea {
    @apply pas-form-input resize-none;
  }
  
  .pas-form-select {
    @apply pas-form-input pr-10 appearance-none bg-white;
  }
  
  .pas-form-error {
    @apply mt-1 text-sm text-red-600;
  }
  
  .pas-form-help {
    @apply mt-1 text-sm text-gray-500;
  }
  
  /* Status Components */
  .pas-status-badge {
    @apply inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium;
  }
  
  .pas-status-submitted {
    @apply pas-status-badge bg-blue-100 text-blue-800;
  }
  
  .pas-status-review {
    @apply pas-status-badge bg-yellow-100 text-yellow-800;
  }
  
  .pas-status-approved {
    @apply pas-status-badge bg-emerald-100 text-emerald-800;
  }
  
  .pas-status-rejected {
    @apply pas-status-badge bg-red-100 text-red-800;
  }
  
  /* Progress Components */
  .pas-progress-bar {
    @apply w-full bg-gray-200 rounded-full h-2 overflow-hidden;
  }
  
  .pas-progress-fill {
    @apply h-full bg-gradient-to-r from-blue-500 to-blue-600 rounded-full 
           transition-all duration-300 ease-out;
  }
  
  /* Dashboard Components */
  .pas-stat-card {
    @apply pas-card p-6 hover:shadow-lg transition-shadow duration-200;
  }
  
  .pas-stat-number {
    @apply text-3xl font-bold text-gray-900 mb-2;
  }
  
  .pas-stat-label {
    @apply text-sm font-medium text-gray-600 uppercase tracking-wide;
  }
  
  .pas-stat-change {
    @apply text-sm font-medium mt-2;
  }
  
  .pas-stat-change-positive {
    @apply pas-stat-change text-emerald-600;
  }
  
  .pas-stat-change-negative {
    @apply pas-stat-change text-red-600;
  }
  
  /* Navigation Components */
  .pas-nav-link {
    @apply flex items-center px-3 py-2 text-sm font-medium rounded-lg
           text-gray-600 hover:text-gray-900 hover:bg-gray-100
           transition-colors duration-200;
  }
  
  .pas-nav-link-active {
    @apply pas-nav-link bg-blue-50 text-blue-700 border-r-2 border-blue-600;
  }
  
  .pas-nav-icon {
    @apply w-5 h-5 mr-3 flex-shrink-0;
  }
}

/* Utility Classes for Animations */
@layer utilities {
  .animate-fade-in {
    animation: fadeIn 0.3s ease-in-out;
  }
  
  .animate-slide-up {
    animation: slideUp 0.3s ease-out;
  }
  
  .animate-pulse-slow {
    animation: pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite;
  }
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes slideUp {
  from { transform: translateY(20px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}
```

### JavaScript Architecture (Minimal)
```javascript
// pas-interactions.js - Minimal vanilla JavaScript for enhancements
class PASInteractions {
    constructor() {
        this.initializeComponents();
        this.setupHTMXIntegrations();
    }
    
    initializeComponents() {
        // File upload enhancements
        this.setupFileUploads();
        
        // Form auto-save functionality
        this.setupAutoSave();
        
        // Notification system
        this.setupNotifications();
        
        // Accessibility enhancements
        this.setupA11y();
    }
    
    setupFileUploads() {
        const fileInputs = document.querySelectorAll('input[type="file"]');
        fileInputs.forEach(input => {
            input.addEventListener('change', this.handleFileUpload.bind(this));
        });
    }
    
    handleFileUpload(event) {
        const file = event.target.files[0];
        if (!file) return;
        
        // Validate file size (50MB max)
        if (file.size > 50 * 1024 * 1024) {
            this.showNotification('File too large. Maximum size is 50MB.', 'error');
            event.target.value = '';
            return;
        }
        
        // Show upload progress
        this.showUploadProgress(event.target);
    }
    
    setupHTMXIntegrations() {
        // HTMX event listeners for enhanced UX
        document.body.addEventListener('htmx:beforeRequest', this.showLoadingState);
        document.body.addEventListener('htmx:afterRequest', this.hideLoadingState);
        document.body.addEventListener('htmx:responseError', this.handleHTMXError);
    }
    
    showLoadingState(event) {
        const button = event.detail.elt.querySelector('button[type="submit"]');
        if (button) {
            button.disabled = true;
            button.innerHTML = `
                <svg class="animate-spin -ml-1 mr-3 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" class="opacity-25"></circle>
                    <path fill="currentColor" class="opacity-75" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                Processing...
            `;
        }
    }
    
    setupNotifications() {
        // Auto-hide success messages after 5 seconds
        const successMessages = document.querySelectorAll('.alert-success');
        successMessages.forEach(message => {
            setTimeout(() => {
                message.classList.add('animate-fade-out');
                setTimeout(() => message.remove(), 300);
            }, 5000);
        });
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new PASInteractions();
});

// HTMX Configuration
document.body.addEventListener('htmx:configRequest', function(evt) {
    // Add CSRF token to all HTMX requests
    evt.detail.headers['X-CSRFToken'] = getCookie('csrftoken');
});

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
```

### Icon System with Heroicons
```html
<!-- Icon Components using Heroicons -->
<script>
// Icon mapping for consistent usage
const ICONS = {
    dashboard: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path>
    </svg>`,
    
    manuscript: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
    </svg>`,
    
    user: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"></path>
    </svg>`,
    
    check: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
    </svg>`,
    
    warning: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.34 16.5c-.77.833.192 2.5 1.732 2.5z"></path>
    </svg>`,
    
    loading: `<svg class="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24">
        <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" class="opacity-25"></circle>
        <path fill="currentColor" class="opacity-75" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
    </svg>`
};
</script>
```

### Responsive Design Breakpoints
```css
/* Tailwind CSS Responsive Design System */
/* Mobile First Approach */

.responsive-grid {
  @apply grid grid-cols-1 gap-6;
  
  /* Tablet - 768px and up */
  @apply md:grid-cols-2;
  
  /* Desktop - 1024px and up */ 
  @apply lg:grid-cols-3;
  
  /* Large Desktop - 1280px and up */
  @apply xl:grid-cols-4;
}

.responsive-padding {
  @apply px-4 py-6;
  
  /* Tablet */
  @apply md:px-6 md:py-8;
  
  /* Desktop */
  @apply lg:px-8 lg:py-10;
}

.responsive-text {
  @apply text-sm;
  
  /* Tablet */
  @apply md:text-base;
  
  /* Desktop */
  @apply lg:text-lg;
}

/* Dashboard Layout Responsive Behavior */
.dashboard-layout {
  @apply flex flex-col;
  
  /* Desktop - Side-by-side layout */
  @apply lg:flex-row;
}

.dashboard-sidebar {
  @apply w-full bg-white border-b border-gray-200;
  
  /* Desktop - Fixed width sidebar */
  @apply lg:w-64 lg:border-r lg:border-b-0;
}
```

### Design System Implementation Guide for Claude Code

#### Using the Design System
```python
# In Django templates
{% load static %}

<!-- Always use design system classes -->
<div class="pas-card">
    <div class="pas-card-header">
        <h2 class="pas-card-title">Manuscript Submission</h2>
        <p class="pas-card-subtitle">Upload your research manuscript</p>
    </div>
    
    <form class="space-y-6" hx-post="{% url 'manuscripts:submit' %}">
        <div class="pas-form-group">
            <label class="pas-form-label" for="title">Manuscript Title</label>
            <input class="pas-form-input" type="text" name="title" required>
            <div class="pas-form-help">Provide a clear, descriptive title</div>
        </div>
        
        <div class="flex gap-4">
            <button type="submit" class="pas-btn-primary pas-btn-lg">
                Submit Manuscript
            </button>
            <button type="button" class="pas-btn-secondary">
                Save Draft
            </button>
        </div>
    </form>
</div>
```

#### Status Display Patterns
```html
<!-- Consistent status display -->
<div class="flex items-center gap-3">
    <span class="pas-status-{{ manuscript.status|slugify }}">
        {{ manuscript.get_status_display }}
    </span>
    
    <div class="pas-progress-bar flex-1">
        <div class="pas-progress-fill" 
             style="width: {{ manuscript.progress_percentage }}%"></div>
    </div>
    
    <span class="text-sm text-gray-500">
        {{ manuscript.progress_percentage }}% Complete
    </span>
</div>
```

This comprehensive technology stack and design system specification ensures that all Claude Code sessions maintain consistency in both implementation and user interface design throughout the PAS project development.

---

## Quick Start Commands for Claude Code

### Initial Setup
```bash
# Create project structure
create Django project with apps: users, manuscripts, workflow, notifications, dashboard, reviews, common, api
setup Docker development environment with PostgreSQL and Redis
configure Google Cloud integration for Storage, Tasks, and SQL
implement Postmark email service integration
setup Redis caching with multi-layer strategy
```

### Core Models Implementation
```bash
# User system
implement custom User model with roles: author, reviewer, journal_editor, section_editor, editor_in_chief, administrator
create role-based permissions and authentication system
add user profile with expertise keywords and availability

# Manuscript system  
implement Manuscript model with tracking_id, title, abstract, keywords, research_areas, status
create ManuscriptAuthor through model for multi-author support
add ManuscriptFile model for secure file storage with Google Cloud Storage

# Workflow system
implement WorkflowStep model with step_type, assigned_to, status, deadline
create workflow state machine for manuscript progression
add deadline tracking and automated reminders
```

### Business Logic Services
```bash
# Service layer implementation
create ManuscriptService for submission and management
implement WorkflowService for state transitions and assignments  
create NotificationService for email and system notifications
add FileService for secure upload and access with signed URLs
implement CacheService for performance optimization
```

---

## System Architecture Guide

### Django Project Structure
```
pas-workflow/
├── core/                          # Project configuration
│   └── settings/                  # Environment-specific settings
├── apps/                          # Django applications
│   ├── users/                     # User management & authentication
│   ├── manuscripts/               # Manuscript submission & management
│   ├── workflow/                  # Workflow engine & state management
│   ├── notifications/             # Email & notification system
│   ├── dashboard/                 # User interface & HTMX views
│   ├── reviews/                   # Review process & AI matching
│   ├── common/                    # Shared utilities & base classes
│   └── api/                       # REST API endpoints
├── templates/                     # Django templates with HTMX
├── static/                        # CSS, JavaScript, images
└── tests/                         # Integration tests
```

### Key Models and Relationships

#### User System
```python
# Core user model with role-based permissions
class User(AbstractUser):
    ROLE_CHOICES = [
        ('author', 'Author'),
        ('reviewer', 'External Reviewer'), 
        ('journal_editor', 'Journal Editor'),
        ('section_editor', 'Section Editor'),
        ('editor_in_chief', 'Editor-in-Chief'),
        ('administrator', 'Administrator'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    institution = models.CharField(max_length=255)
    expertise_keywords = models.TextField(blank=True)
    is_available = models.BooleanField(default=True)
```

#### Manuscript System
```python
# Main manuscript model with workflow status
class Manuscript(models.Model):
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
    tracking_id = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=500)
    abstract = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    primary_contact = models.ForeignKey(User, on_delete=models.CASCADE)
```

#### Workflow Engine
```python
# Workflow step tracking
class WorkflowStep(models.Model):
    manuscript = models.ForeignKey(Manuscript, on_delete=models.CASCADE)
    step_type = models.CharField(max_length=30)
    assigned_to = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    status = models.CharField(max_length=20, default='pending')
    deadline = models.DateTimeField()
    started_at = models.DateTimeField(null=True)
    completed_at = models.DateTimeField(null=True)
```

---

## Implementation Patterns & Best Practices

### Service Layer Pattern
Always implement business logic in dedicated service classes:

```python
class ManuscriptService:
    """Business logic for manuscript operations."""
    
    @staticmethod
    @transaction.atomic
    def create_manuscript(user, manuscript_data, authors_data, files):
        """Create manuscript with authors, files, and workflow initiation."""
        manuscript = Manuscript.objects.create(
            primary_contact=user,
            tracking_id=generate_tracking_id(),
            **manuscript_data
        )
        
        # Create author relationships
        for order, author_data in enumerate(authors_data, 1):
            ManuscriptAuthor.objects.create(
                manuscript=manuscript, order=order, **author_data
            )
        
        # Process file uploads
        for file in files:
            FileService.store_manuscript_file(manuscript, file)
        
        # Initialize workflow
        WorkflowService.initiate_workflow(manuscript)
        
        # Send notifications
        NotificationService.send_submission_confirmation(manuscript)
        
        return manuscript
```

### Workflow State Management
Implement state machine pattern for manuscript progression:

```python
class WorkflowService:
    """Manage manuscript workflow progression."""
    
    STEP_DEADLINES = {
        'je_assessment': 4,      # 4 days
        'se_evaluation': 14,     # 2 weeks  
        'external_review': 21,   # 3 weeks
        'final_decision': 5,     # 5 days
    }
    
    @classmethod
    def advance_workflow(cls, manuscript, outcome, user):
        """Progress manuscript to next workflow stage."""
        current_step = manuscript.get_current_workflow_step()
        next_step_type = cls.determine_next_step(current_step.step_type, outcome)
        
        # Complete current step
        current_step.completed_at = timezone.now()
        current_step.status = 'completed'
        current_step.save()
        
        # Create next step
        if next_step_type:
            cls.create_workflow_step(manuscript, next_step_type)
```

### File Security Implementation
Handle file uploads with proper security and Google Cloud Storage:

```python
class FileService:
    """Secure file handling with Google Cloud Storage."""
    
    @staticmethod
    def store_manuscript_file(manuscript, file, file_type='manuscript'):
        """Store file securely with validation and virus scanning."""
        # Validate file
        if not FileService.validate_file(file, file_type):
            raise FileUploadError("Invalid file")
        
        # Generate secure path
        file_path = f"manuscripts/{manuscript.tracking_id}/{file_type}/{file.name}"
        
        # Store in Google Cloud Storage
        stored_path = default_storage.save(file_path, file)
        
        # Create database record
        return ManuscriptFile.objects.create(
            manuscript=manuscript,
            file_type=file_type,
            stored_path=stored_path,
            file_size=file.size
        )
    
    @staticmethod
    def get_secure_download_url(manuscript_file, user):
        """Generate time-limited signed URL for file access."""
        if not manuscript_file.manuscript.can_access_file(user):
            raise PermissionError("Access denied")
        
        blob = default_storage.bucket.blob(manuscript_file.stored_path)
        return blob.generate_signed_url(expiration=timedelta(hours=1))
```

### Email Service Integration
Use Postmark for transactional emails with template management:

```python
class NotificationService:
    """Email notifications using Postmark service."""
    
    @staticmethod
    def send_submission_confirmation(manuscript):
        """Send submission confirmation to all authors."""
        template_data = {
            'manuscript_title': manuscript.title,
            'tracking_id': manuscript.tracking_id,
            'submission_date': manuscript.submission_date,
            'primary_contact': manuscript.primary_contact.get_full_name()
        }
        
        for author in manuscript.authors.all():
            send_templated_email(
                template='submission_confirmation',
                recipient=author.email,
                data=template_data
            )
```

### Caching Strategy
Implement multi-layer caching for performance:

```python
class CacheService:
    """Multi-layer caching for performance optimization."""
    
    @classmethod
    def get_user_manuscripts(cls, user, force_refresh=False):
        """Get user manuscripts with caching."""
        cache_key = f'user_manuscripts:{user.pk}'
        
        if not force_refresh:
            manuscripts = cache.get(cache_key)
            if manuscripts is not None:
                return manuscripts
        
        # Query database with optimizations
        manuscripts = Manuscript.objects.filter(
            authors=user
        ).select_related('primary_contact').prefetch_related('authors')
        
        cache.set(cache_key, manuscripts, timeout=1800)  # 30 minutes
        return manuscripts
```

---

## User Interface Implementation Guide

### Role-Based Dashboard Structure
Each user role has specific dashboard requirements:

#### Author Dashboard Components
```python
# Dashboard view for authors
def author_dashboard(request):
    """Author dashboard with submission tracking."""
    manuscripts = CacheService.get_user_manuscripts(request.user)
    
    stats = {
        'active_submissions': manuscripts.filter(status__in=['submitted', 'je_assessment', 'external_review']).count(),
        'under_review': manuscripts.filter(status='external_review').count(),
        'published': manuscripts.filter(status='published').count()
    }
    
    return render(request, 'dashboard/author.html', {
        'manuscripts': manuscripts,
        'stats': stats
    })
```

#### Section Editor Dashboard with AI Integration
```python
# AI-assisted reviewer matching for Section Editors  
def reviewer_recommendations_htmx(request, manuscript_id):
    """HTMX endpoint for AI reviewer recommendations."""
    manuscript = get_object_or_404(Manuscript, id=manuscript_id)
    
    # Get AI recommendations
    recommendations = AIMatchingService.get_reviewer_recommendations(
        manuscript, limit=10
    )
    
    return render(request, 'dashboard/partials/reviewer_recommendations.html', {
        'manuscript': manuscript,
        'recommendations': recommendations
    })
```

### HTMX Integration Patterns
Use HTMX for dynamic user interactions without complex JavaScript:

```html
<!-- Real-time status updates -->
<div class="manuscript-status" 
     hx-get="{% url 'manuscripts:status_update' manuscript.pk %}"
     hx-trigger="every 30s, status-changed from:body"
     hx-swap="outerHTML">
    <span class="status-badge">{{ manuscript.get_status_display }}</span>
</div>

<!-- Dynamic form interactions -->
<form hx-post="{% url 'manuscripts:quick_edit' manuscript.pk %}"
      hx-target="#manuscript-card-{{ manuscript.pk }}"
      hx-swap="outerHTML">
    <!-- form fields -->
    <button type="submit" class="btn-primary">Update</button>
</form>

<!-- AI reviewer selection interface -->
<div class="reviewer-recommendations"
     hx-get="{% url 'reviews:ai_recommendations' manuscript.pk %}"
     hx-trigger="load"
     hx-swap="innerHTML">
    <div class="loading">Loading AI recommendations...</div>
</div>
```

---

## AI Reviewer Matching Implementation

### Algorithm Implementation
```python
class AIMatchingService:
    """AI-powered reviewer matching system."""
    
    @classmethod
    def get_reviewer_recommendations(cls, manuscript, limit=10):
        """Get ranked reviewer recommendations."""
        # Extract manuscript features
        manuscript_keywords = cls.extract_keywords(manuscript.abstract)
        manuscript_areas = manuscript.research_areas
        
        # Score all available reviewers
        reviewers = User.objects.filter(
            role='reviewer', 
            is_available=True
        ).exclude(
            institution=manuscript.primary_contact.institution  # Avoid conflicts
        )
        
        recommendations = []
        for reviewer in reviewers:
            score = cls.calculate_match_score(manuscript, reviewer)
            recommendations.append({
                'reviewer': reviewer,
                'score': score,
                'reasoning': cls.generate_match_reasoning(manuscript, reviewer)
            })
        
        # Sort by score and return top recommendations
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:limit]
    
    @staticmethod
    def calculate_match_score(manuscript, reviewer):
        """Calculate compatibility score between manuscript and reviewer."""
        # Keyword similarity (40% weight)
        keyword_score = cosine_similarity(
            manuscript.keywords.split(','),
            reviewer.expertise_keywords.split(',')
        )
        
        # Research area overlap (30% weight)  
        area_overlap = len(set(manuscript.research_areas) & 
                          set(reviewer.get_research_areas())) / len(manuscript.research_areas)
        
        # Reviewer performance (20% weight)
        performance_score = reviewer.get_performance_rating()
        
        # Availability factor (10% weight)
        availability_score = 1.0 - (reviewer.current_workload() / 5.0)  # Max 5 concurrent reviews
        
        total_score = (
            keyword_score * 0.4 +
            area_overlap * 0.3 +
            performance_score * 0.2 +
            availability_score * 0.1
        )
        
        return min(100, total_score * 100)
```

### Feedback Loop for AI Improvement
```python
class AIFeedbackService:
    """Collect and process feedback to improve AI recommendations."""
    
    @staticmethod
    def record_selection_feedback(manuscript, selected_reviewers, rejected_suggestions):
        """Record Section Editor's choices for algorithm improvement."""
        for reviewer in selected_reviewers:
            AIFeedback.objects.create(
                manuscript=manuscript,
                reviewer=reviewer,
                was_selected=True,
                selection_score=reviewer.match_score
            )
        
        for suggestion in rejected_suggestions:
            AIFeedback.objects.create(
                manuscript=manuscript,
                reviewer=suggestion.reviewer,
                was_selected=False,
                selection_score=suggestion.score,
                rejection_reason=suggestion.get('reason', '')
            )
```

---

## Testing Strategy & Implementation

### Comprehensive Test Coverage
Always write tests for new functionality:

```python
# Model tests
class ManuscriptModelTest(TestCase):
    def test_manuscript_creation_generates_tracking_id(self):
        """Test that manuscripts get unique tracking IDs."""
        user = UserFactory(role='author')
        manuscript = ManuscriptFactory(primary_contact=user)
        
        self.assertIsNotNone(manuscript.tracking_id)
        self.assertEqual(len(manuscript.tracking_id), 20)

# Service tests  
class WorkflowServiceTest(TestCase):
    def test_workflow_initiation_creates_je_assessment_step(self):
        """Test workflow starts with Journal Editor assessment."""
        manuscript = ManuscriptFactory()
        
        WorkflowService.initiate_workflow(manuscript)
        
        step = manuscript.workflow_steps.first()
        self.assertEqual(step.step_type, 'je_assessment')
        self.assertEqual(step.status, 'pending')

# Integration tests
class ManuscriptSubmissionIntegrationTest(TestCase):
    def test_complete_submission_workflow(self):
        """Test complete submission process."""
        user = UserFactory(role='author')
        
        # Submit manuscript
        response = self.client.post('/manuscripts/submit/', {
            'title': 'Test Manuscript',
            'abstract': 'Test abstract',
            'keywords': 'test, agriculture'
        })
        
        self.assertEqual(response.status_code, 302)
        
        manuscript = Manuscript.objects.get(title='Test Manuscript')
        self.assertEqual(manuscript.status, 'submitted')
        self.assertTrue(manuscript.workflow_steps.exists())
```

### Factory Pattern for Test Data
```python
# Use factory_boy for consistent test data
class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
    
    email = factory.Sequence(lambda n: f'user{n}@test.com')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    role = 'author'
    institution = factory.Faker('company')

class ManuscriptFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Manuscript
    
    title = factory.Faker('sentence', nb_words=6)
    abstract = factory.Faker('text', max_nb_chars=500)
    keywords = 'agriculture, research, sustainability'
    research_areas = ['crop_production', 'soil_science']
    primary_contact = factory.SubFactory(UserFactory, role='author')
```

---

## Security Implementation Guidelines

### Role-Based Access Control
Implement comprehensive permission checking:

```python
# Permission mixins for views
class RoleRequiredMixin:
    """Require specific user role for view access."""
    required_role = None
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        if self.required_role and request.user.role != self.required_role:
            raise PermissionDenied(f"{self.required_role} role required")
        
        return super().dispatch(request, *args, **kwargs)

# Model-level permissions
class Manuscript(models.Model):
    def can_edit(self, user):
        """Check if user can edit this manuscript."""
        return (
            user == self.primary_contact or
            user in self.authors.all() or
            user.role in ['administrator', 'editor_in_chief']
        )
    
    def can_view(self, user):
        """Check if user can view this manuscript."""
        return (
            self.can_edit(user) or
            user.role in ['journal_editor', 'section_editor'] or
            self.review_assignments.filter(reviewer=user).exists()
        )
```

### Secure File Handling
Implement proper file access control:

```python
def secure_file_download(request, file_id):
    """Secure file download with access control."""
    manuscript_file = get_object_or_404(ManuscriptFile, id=file_id)
    
    # Check permissions
    if not manuscript_file.manuscript.can_view(request.user):
        raise PermissionDenied("Access denied")
    
    # Generate signed URL
    download_url = FileService.get_secure_download_url(manuscript_file, request.user)
    
    # Log access
    FileAccessLog.objects.create(
        file=manuscript_file,
        user=request.user,
        ip_address=get_client_ip(request)
    )
    
    return redirect(download_url)
```

### Audit Logging
Log all important user actions:

```python
class AuditLogMixin:
    """Mixin to automatically log model changes."""
    
    def save(self, *args, **kwargs):
        if hasattr(self, '_current_user'):
            action = 'create' if self._state.adding else 'update'
            AuditLog.objects.create(
                user=self._current_user,
                model_name=self.__class__.__name__,
                object_id=self.pk,
                action=action,
                changes=self.get_changed_fields()
            )
        super().save(*args, **kwargs)
```

---

## Performance Optimization Guidelines

### Database Query Optimization
Always optimize database queries:

```python
# Use select_related and prefetch_related
def get_manuscripts_for_dashboard(user):
    """Optimized query for dashboard manuscript list."""
    return Manuscript.objects.filter(
        authors=user
    ).select_related(
        'primary_contact'
    ).prefetch_related(
        'authors',
        'workflow_steps__assigned_to',
        'review_assignments__reviewer'
    ).annotate(
        review_count=Count('review_assignments'),
        latest_activity=Max('workflow_steps__completed_at')
    ).order_by('-submission_date')

# Use bulk operations for efficiency
def bulk_assign_reviewers(manuscript_reviewer_pairs):
    """Bulk create reviewer assignments."""
    assignments = [
        ReviewAssignment(
            manuscript=manuscript,
            reviewer=reviewer,
            assigned_by=current_user,
            due_date=calculate_review_deadline()
        )
        for manuscript, reviewer in manuscript_reviewer_pairs
    ]
    ReviewAssignment.objects.bulk_create(assignments)
```

### Caching Implementation
Cache expensive operations:

```python
# Cache expensive computations
@cache_result(timeout=3600)  # 1 hour
def get_journal_analytics():
    """Generate journal performance analytics."""
    return {
        'avg_processing_time': calculate_avg_processing_time(),
        'acceptance_rate': calculate_acceptance_rate(),
        'reviewer_performance': get_reviewer_performance_stats()
    }

# Cache database queries
def get_available_reviewers(research_area, force_refresh=False):
    """Get available reviewers with caching."""
    cache_key = f'available_reviewers:{research_area}'
    
    if not force_refresh:
        reviewers = cache.get(cache_key)
        if reviewers is not None:
            return reviewers
    
    reviewers = User.objects.filter(
        role='reviewer',
        is_available=True,
        expertise_areas__contains=research_area
    ).select_related('profile')
    
    cache.set(cache_key, list(reviewers), timeout=1800)
    return reviewers
```

---

## Error Handling & Logging

### Comprehensive Error Management
Handle errors gracefully with proper logging:

```python
import logging
logger = logging.getLogger('pas')

def manuscript_submission_view(request):
    """Example view with comprehensive error handling."""
    try:
        manuscript = ManuscriptService.create_manuscript(
            user=request.user,
            manuscript_data=form.cleaned_data,
            files=request.FILES.getlist('files')
        )
        
        logger.info(
            f"Manuscript submitted successfully: {manuscript.tracking_id}",
            extra={
                'user_id': request.user.pk,
                'manuscript_id': manuscript.pk,
                'file_count': len(request.FILES.getlist('files'))
            }
        )
        
        messages.success(request, f"Manuscript {manuscript.tracking_id} submitted successfully!")
        return redirect('manuscripts:detail', pk=manuscript.pk)
        
    except ValidationError as e:
        logger.warning(f"Manuscript validation failed", extra={
            'user_id': request.user.pk,
            'errors': str(e)
        })
        messages.error(request, f"Validation failed: {e}")
        
    except FileUploadError as e:
        logger.error(f"File upload failed", extra={
            'user_id': request.user.pk,
            'error': str(e)
        })
        messages.error(request, "File upload failed. Please try again.")
        
    except Exception as e:
        logger.error(f"Unexpected error in manuscript submission", extra={
            'user_id': request.user.pk,
            'error': str(e)
        }, exc_info=True)
        messages.error(request, "An unexpected error occurred. Please contact support.")
    
    return render(request, 'manuscripts/submit.html', {'form': form})
```

---

## Development Commands for Claude Code

### Common Implementation Tasks

#### Create New Feature
```bash
# Create new app/feature
implement [feature_name] app with models, views, services, and tests
create [ModelName] model with fields [field1, field2, field3]
add [feature_name] service class with methods [method1, method2]
implement [feature_name] views with proper permissions and error handling
create [feature_name] templates with HTMX interactions
write comprehensive tests for [feature_name] functionality
```

#### Add Business Logic
```bash
# Service implementation
create [ServiceName] service class for [business_logic_description]
implement [method_name] method in [ServiceName] with [functionality_description]
add error handling and logging to [service_method]
write tests for [ServiceName] service methods
```

#### Database Operations
```bash
# Model and migration tasks
create [ModelName] model with relationships to [RelatedModel1, RelatedModel2]
add [field_name] field to [ModelName] model with [field_type] and [constraints]
create database migration for [ModelName] changes
implement [ModelName] manager with custom queryset methods
add model validation for [field_name] with [validation_rules]
```

#### User Interface Implementation
```bash
# UI and template tasks
create [view_name] view with [template_name] template for [user_role] role
implement HTMX endpoint for [dynamic_functionality]
add [form_name] form with validation for [model_name]
create dashboard widget for [metric_name] with real-time updates
implement responsive design for [template_name] template
```

#### Testing and Quality Assurance
```bash
# Testing tasks
write unit tests for [model/service/view] with [test_scenarios]
create integration tests for [workflow/process] functionality
implement factory classes for [model_name] test data
add performance tests for [expensive_operation]
write security tests for [authentication/authorization] functionality
```

---

## Quick Reference for Key Implementations

### User Authentication Flow
1. Custom User model with role field
2. Role-based middleware for request context
3. Permission mixins for view protection
4. Template context processors for role-aware UI

### Manuscript Submission Flow
1. Multi-step form with session storage
2. File validation and Google Cloud Storage upload
3. Author relationship creation
4. Workflow initiation with Journal Editor assignment
5. Email notification to all parties

### Workflow Management Flow
1. State machine pattern for status transitions
2. Deadline calculation and tracking
3. Automated reminder system with escalation
4. Role-based task assignment

### AI Reviewer Matching Flow
1. Manuscript feature extraction (keywords, research areas)
2. Reviewer profile analysis and scoring
3. Availability and workload consideration
4. Ranked recommendation generation
5. Feedback collection for algorithm improvement

### Email Notification System
1. Postmark integration with template management
2. Background task queue for reliable delivery
3. Event-driven notifications on status changes
4. Delivery tracking and bounce handling

### File Security Implementation
1. Role-based access control for file operations
2. Signed URLs for temporary access
3. Virus scanning and content validation
4. Audit logging for all file access

This guide provides comprehensive direction for all Claude Code sessions working on the PAS Manuscript Workflow System, ensuring consistency, quality, and adherence to project requirements.