# PAS Workflow System - Local Development Setup Guide

## Prerequisites Installation

### 1. PostgreSQL Installation (Windows)

#### Option A: Download from Official Website
1. Visit https://www.postgresql.org/download/windows/
2. Download PostgreSQL 15.x installer
3. Run the installer with these settings:
   - Port: 5432 (default)
   - Username: postgres
   - Password: password (or remember your choice)
   - Locale: Default locale

#### Option B: Using Chocolatey
```powershell
# Install Chocolatey first if not installed
choco install postgresql15
```

#### Option C: Using Scoop
```powershell
# Install Scoop first if not installed
scoop install postgresql
```

#### Verify PostgreSQL Installation
```bash
# Check PostgreSQL version
psql --version

# Connect to PostgreSQL
psql -U postgres -h localhost

# Create development database
createdb -U postgres pas_development
```

### 2. Redis Installation (Windows)

#### Option A: Using WSL2 (Recommended)
```bash
# In WSL2 Ubuntu
sudo apt update
sudo apt install redis-server

# Start Redis
sudo service redis-server start

# Verify Redis is running
redis-cli ping
```

#### Option B: Using Docker (Easiest)
```bash
# Run Redis in Docker
docker run -d --name pas-redis -p 6379:6379 redis:7-alpine

# Verify Redis is running
docker exec -it pas-redis redis-cli ping
```

#### Option C: Redis for Windows (Unofficial)
1. Visit https://github.com/microsoftarchive/redis/releases
2. Download Redis-x64-x.x.x.msi
3. Install and start Redis service

### 3. Node.js Installation (for Tailwind CSS)

#### Option A: Download from Official Website
1. Visit https://nodejs.org/
2. Download LTS version (18.x or newer)
3. Run installer with default settings

#### Option B: Using Package Managers
```powershell
# Using Chocolatey
choco install nodejs

# Using Scoop
scoop install nodejs
```

#### Verify Node.js Installation
```bash
node --version
npm --version
```

## Project Setup Steps

### 1. Environment Setup
```bash
# Navigate to project directory
cd pas-workflow-system

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows Command Prompt:
venv\Scripts\activate
# Windows PowerShell:
venv\Scripts\Activate.ps1
# Git Bash:
source venv/Scripts/activate

# Upgrade pip
python -m pip install --upgrade pip
```

### 2. Install Dependencies
```bash
# Install Python dependencies
pip install -r requirements/development.txt

# Install Node.js dependencies
npm install

# Install pre-commit hooks
pre-commit install
```

### 3. Database Configuration
```bash
# Create .env file from template
cp .env.example .env

# Edit .env file with your database credentials
# Example configuration:
DATABASE_URL=postgres://postgres:password@localhost:5432/pas_development
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=pas_development
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password
REDIS_URL=redis://localhost:6379/0
```

### 4. Database Initialization
```bash
# Create database (if not already created)
createdb -U postgres pas_development

# Run database migrations (after Django project is created)
python manage.py migrate

# Create superuser account
python manage.py createsuperuser
```

### 5. Frontend Build
```bash
# Build Tailwind CSS
npm run build-css

# Or run in watch mode for development
npm run watch-css
```

### 6. Start Development Server
```bash
# Start Django development server
python manage.py runserver

# Access the application at:
# http://localhost:8000
```

## Alternative: Docker Development Setup

If you prefer to use Docker for all services:

```bash
# Start all services with Docker Compose
docker-compose -f docker-compose.dev.yml up

# Run database migrations (in a new terminal)
docker-compose -f docker-compose.dev.yml exec web python manage.py migrate

# Create superuser
docker-compose -f docker-compose.dev.yml exec web python manage.py createsuperuser

# Access the application at:
# http://localhost:8000

# Access MailHog (email testing) at:
# http://localhost:8025
```

## Troubleshooting

### PostgreSQL Issues

#### Connection Error
```bash
# Check if PostgreSQL is running
# Windows:
net start postgresql-x64-15

# Or restart PostgreSQL service in Services.msc
```

#### Authentication Error
```bash
# Edit pg_hba.conf file (usually in PostgreSQL data directory)
# Change 'md5' to 'trust' for local connections temporarily
# Restart PostgreSQL service
```

### Redis Issues

#### Connection Error
```bash
# Check if Redis is running
# Docker:
docker ps | grep redis

# WSL2:
sudo service redis-server status
```

### Python Environment Issues

#### Module Not Found
```bash
# Make sure virtual environment is activated
# Check if correct Python interpreter is being used
which python
pip list
```

#### Permission Issues
```bash
# Run terminal as administrator if needed
# Or use --user flag with pip install
pip install --user package_name
```

## Next Steps

After completing the local setup:

1. Verify all services are running:
   - PostgreSQL on port 5432
   - Redis on port 6379
   - Django development server on port 8000

2. Run tests to ensure everything works:
   ```bash
   pytest
   ```

3. Check code quality:
   ```bash
   black .
   flake8
   isort .
   ```

4. Start developing following the task list in TASKS.md

## Development Workflow

### Daily Development
1. Activate virtual environment
2. Start Redis (if not using Docker)
3. Start PostgreSQL (if not already running)
4. Start Django development server
5. Start Tailwind CSS watch mode (in separate terminal)

### Before Committing
1. Run tests: `pytest`
2. Check code quality: `black . && flake8 && isort .`
3. Run pre-commit hooks: `pre-commit run --all-files`

### Useful Commands
```bash
# Django commands
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic
python manage.py shell

# Database commands
python manage.py dbshell
python manage.py dumpdata > backup.json
python manage.py loaddata backup.json

# Testing commands
pytest --cov=apps
python manage.py test

# CSS build commands
npm run build-css
npm run watch-css
```