# PAS (Philippine Agricultural Sciences) Manuscript Workflow System

A comprehensive, AI-enhanced manuscript review management system built with Django 5.0+, designed to transform academic publishing from manual processes to an efficient, transparent, and automated digital workflow.

## 🎯 Project Overview

**Vision**: Create the gold standard for scholarly journal management in agricultural sciences  
**Mission**: Accelerate scientific knowledge dissemination through seamless, role-based automation  
**Goal**: Reduce manuscript processing time by 40% while maintaining rigorous peer review standards

## 🏗️ Architecture

- **Backend**: Django 5.0+ with REST Framework
- **Frontend**: HTMX + Tailwind CSS + Minimal JavaScript
- **Database**: PostgreSQL 15+ with Redis caching
- **Cloud**: Google Cloud Platform (Cloud Run, Cloud SQL, Cloud Storage)
- **AI/ML**: Google Cloud AI Platform for reviewer matching
- **Email**: Postmark for transactional emails

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7.0+
- Docker (optional)
- Google Cloud SDK
- Node.js 18+ (for Tailwind CSS)

### Local Development Setup

1. **Clone and Setup Environment**
```bash
git clone <repository-url>
cd pas-workflow-system
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install Dependencies**
```bash
pip install -r requirements/development.txt
npm install
```

3. **Database Setup**
```bash
createdb pas_development
python manage.py migrate
python manage.py createsuperuser
```

4. **Environment Configuration**
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. **Start Development Server**
```bash
python manage.py runserver
# Access at http://localhost:8000
```

### Docker Development (Alternative)

```bash
docker-compose -f docker-compose.dev.yml up
```

## 👥 User Roles

- **Author**: Manuscript submission and tracking
- **External Reviewer**: Anonymous peer review process
- **Journal Editor**: Initial assessment and scope validation
- **Section Editor**: Review management and AI-assisted reviewer assignment
- **Editor-in-Chief**: Final publication decisions
- **Administrator**: System oversight and user management

## 🤖 AI Features

- **Smart Reviewer Matching**: NLP-powered algorithm matches manuscripts to optimal reviewers
- **Performance Analytics**: Track reviewer performance and improve matching accuracy
- **Workload Balancing**: Ensure fair distribution of review assignments
- **Conflict Detection**: Automatic identification of potential conflicts of interest

## 🔧 Development

### Project Structure
```
pas-workflow/
├── core/                    # Django settings and configuration
├── apps/                    # Django applications
│   ├── users/              # User management & authentication
│   ├── manuscripts/        # Manuscript submission & management
│   ├── workflow/           # Workflow engine & state management
│   ├── notifications/      # Email & notification system
│   ├── dashboard/          # User interfaces & HTMX views
│   ├── reviews/            # Review process & AI matching
│   ├── common/             # Shared utilities & base classes
│   └── api/                # REST API endpoints
├── templates/              # Django templates
├── static/                 # CSS, JavaScript, images
└── tests/                  # Comprehensive test suite
```

### Key Commands

```bash
# Database operations
python manage.py makemigrations
python manage.py migrate
python manage.py dbshell

# Testing
pytest
python manage.py test

# Code quality
black .
flake8
isort .

# Frontend build
npm run build-css
npm run watch-css
```

## 📊 Monitoring & Analytics

- **System Health**: Real-time monitoring with Google Cloud Monitoring
- **Performance**: Application performance metrics and optimization
- **User Analytics**: Dashboard usage and workflow efficiency tracking
- **AI Performance**: Reviewer matching accuracy and improvement analytics

## 🔒 Security

- **Authentication**: Role-based access control with Django permissions
- **File Security**: Secure file upload and access with Google Cloud Storage
- **Data Encryption**: In-transit and at-rest encryption
- **Audit Logging**: Comprehensive activity tracking and compliance

## 🌟 Key Features

### Current Features
- Multi-role authentication system
- Manuscript submission with file management
- Workflow state machine for process tracking
- Email notifications with Postmark integration
- Role-based dashboards with HTMX interactions

### Upcoming Features
- AI-powered reviewer matching system
- Real-time updates with Firestore
- Advanced analytics and reporting
- Mobile-responsive design improvements
- Multi-journal support

## 🚀 Deployment

### Production Deployment (Google Cloud)
```bash
# Build and deploy
gcloud builds submit --tag gcr.io/PROJECT-ID/pas-workflow
gcloud run deploy --image gcr.io/PROJECT-ID/pas-workflow --platform managed
```

### Environment Variables
See `.env.example` for required configuration variables.

## 📖 Documentation

- [Development Guide](CLAUDE.md) - Comprehensive developer instructions
- [Planning Document](PLANNING.md) - Architecture and business requirements
- [Task Tracking](TASKS.md) - Development milestones and progress
- [API Documentation](docs/api.md) - REST API endpoints
- [User Guides](docs/users/) - Role-specific user instructions

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

- **Issues**: GitHub Issues for bug reports and feature requests
- **Documentation**: Check the docs/ directory for detailed guides
- **Email**: [Contact information for support]

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Philippine Agricultural Sciences Journal for requirements and testing
- Google Cloud Platform for infrastructure services
- Django and Python communities for excellent frameworks and libraries

---

**Status**: 🚧 In Development  
**Version**: 0.1.0  
**Last Updated**: 2024-12-31