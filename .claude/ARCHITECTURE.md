# PAS Manuscript Workflow System - Architecture Diagram

```
pas-workflow-system/
├── 🏗️ PROJECT CORE
│   ├── core/                           # Django Configuration Hub
│   │   ├── settings/                   # Multi-environment config (dev/stage/prod)
│   │   ├── urls.py                     # Main URL routing dispatcher
│   │   └── wsgi.py/asgi.py            # Web server gateway interface
│   │
│   ├── manage.py                       # Django CLI management commands
│   └── requirements/                   # Dependency management (base/dev/prod)
│
├── 📱 DJANGO APPLICATIONS
│   ├── users/                          # 🔐 Authentication & User Management
│   │   ├── models.py (User)           # Role-based user model (6 roles)
│   │   ├── views.py                   # Registration, login, profiles
│   │   ├── services.py                # Business logic layer
│   │   └── migrations/                # Database schema changes
│   │
│   ├── manuscripts/                    # 📄 Document Management
│   │   └── [models, views, services]  # Submission, tracking, metadata
│   │
│   ├── workflow/                       # ⚙️ State Machine Engine
│   │   └── [models, views, services]  # Review process automation
│   │
│   ├── reviews/                        # 👥 Peer Review System
│   │   └── [models, views, services]  # AI matching, assignments
│   │
│   ├── notifications/                  # 📧 Email & Alerts
│   │   └── [models, views, services]  # Templates, delivery
│   │
│   ├── dashboard/                      # 🏠 Role-based UI
│   │   └── [views, services]          # Author/Editor/Admin dashboards
│   │
│   ├── api/                           # 🔌 REST API Layer
│   │   └── [views, serializers]       # External integrations
│   │
│   └── common/                        # 🛠️ Shared Utilities
│       └── [mixins, base classes]     # Reusable components
│
├── 🎨 FRONTEND LAYER
│   ├── templates/                      # Django Templates + HTMX
│   │   ├── base/                      # Layout system
│   │   ├── auth/                      # Authentication UI
│   │   ├── users/                     # Profile management
│   │   └── dashboard/                 # Role-specific interfaces
│   │
│   ├── static/                        # Asset Pipeline
│   │   ├── css/                       # Tailwind + PAS Design System
│   │   ├── js/                        # HTMX + Alpine.js interactions
│   │   └── images/                    # Logos, icons
│   │
│   └── staticfiles/                   # Production-ready assets
│
├── 🧪 TESTING & QUALITY
│   ├── tests/                         # Integration test suites
│   ├── apps/*/tests/                  # Unit tests per app
│   └── .pre-commit-config.yaml        # Code quality automation
│
├── 📊 DATA & STORAGE
│   ├── db.sqlite3                     # Development database
│   ├── logs/                          # Application logs
│   └── venv/                          # Python virtual environment
│
├── ⚡ DEVELOPMENT TOOLS
│   ├── .vscode/                       # IDE configuration
│   ├── .claude/                       # AI assistant agents
│   ├── docker-compose.dev.yml         # Containerization
│   ├── package.json                   # Node.js dependencies
│   └── tailwind.config.js             # CSS framework config
│
└── 📋 PROJECT DOCUMENTATION
    ├── CLAUDE.md                      # Development instructions
    ├── README.md                      # Project overview
    ├── PRD.md                         # Product requirements
    ├── PLANNING.md                    # Implementation roadmap
    └── docs/                          # API & deployment guides
```

## 🔄 Connection Flow

**Request Flow:**
1. **URL Dispatch** → core/urls.py routes to app URLs
2. **Authentication** → users/ handles login/permissions  
3. **Business Logic** → services/ process requests
4. **Data Layer** → models/ interact with database
5. **Templates** → HTMX renders dynamic UI
6. **Static Assets** → Tailwind CSS styling

**Key Integrations:**
- **Django Apps** communicate via services layer
- **Frontend** uses HTMX for dynamic interactions
- **Database** managed through Django ORM migrations
- **Authentication** role-based access control throughout
- **Testing** comprehensive coverage across all layers

**Current Status:** ✅ Authentication system complete, ready for manuscript workflow implementation.