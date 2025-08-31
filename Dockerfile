# Use Python 3.11 slim image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        postgresql-client \
        build-essential \
        libpq-dev \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Install Node.js for Tailwind CSS
RUN curl -fsSL https://deb.nodesource.com/setup_18.x | bash - \
    && apt-get install -y nodejs

# Install Python dependencies
COPY requirements/base.txt requirements/development.txt /app/requirements/
RUN pip install --no-cache-dir -r requirements/development.txt

# Install Node.js dependencies
COPY package.json /app/
RUN npm install

# Copy project
COPY . /app/

# Build CSS
RUN npm run build-css-prod

# Collect static files
RUN python manage.py collectstatic --noinput || echo "No manage.py found, skipping collectstatic"

# Expose port
EXPOSE 8000

# Run development server
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]