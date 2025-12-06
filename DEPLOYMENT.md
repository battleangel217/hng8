# Deployment Guide

This guide covers deploying the HNG Task 8 application to production.

## Pre-Deployment Checklist

### Security
- [ ] Change `SECRET_KEY` to a new secure value
- [ ] Set `DEBUG = False`
- [ ] Configure `ALLOWED_HOSTS` with your domain
- [ ] Enable HTTPS only
- [ ] Set up proper CORS headers
- [ ] Rotate all API keys
- [ ] Review security middleware settings
- [ ] Enable security headers (HSTS, CSP, etc.)

### Environment Setup
- [ ] Create `.env` file on production server
- [ ] Use strong, random credentials
- [ ] Never commit `.env` to version control
- [ ] Set up separate staging and production environments

### Database
- [ ] Use PostgreSQL instead of SQLite
- [ ] Set up regular backups
- [ ] Test database migration script
- [ ] Configure database credentials in `.env`

### Testing
- [ ] Run all tests: `python manage.py test`
- [ ] Test payment flows with Paystack test keys
- [ ] Verify webhook signature validation
- [ ] Test with production API keys

## Deployment Options

### Option 1: Heroku (Easiest)

#### 1.1 Prerequisites
- Heroku account
- Heroku CLI installed
- Git repository

#### 1.2 Create Heroku App
```bash
heroku create your-app-name
```

#### 1.3 Add PostgreSQL
```bash
heroku addons:create heroku-postgresql:hobby-dev
```

#### 1.4 Create Procfile
```bash
cat > Procfile << EOF
web: gunicorn hng_task8.wsgi
release: python manage.py migrate
EOF
```

#### 1.5 Create runtime.txt
```bash
echo "python-3.11.5" > runtime.txt
```

#### 1.6 Update settings.py for Heroku
```python
# In settings.py
import dj_database_url
import os

DATABASES = {
    'default': dj_database_url.config(
        default='sqlite:///db.sqlite3',
        conn_max_age=600,
        conn_health_checks=True,
    )
}

# Security settings
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
```

#### 1.7 Set Environment Variables
```bash
heroku config:set GOOGLE_OAUTH_CLIENT_ID=your_value
heroku config:set GOOGLE_OAUTH_CLIENT_SECRET=your_value
heroku config:set GOOGLE_OAUTH_REDIRECT_URI=https://your-app.herokuapp.com/auth/google/callback/
heroku config:set PAYSTACK_SECRET_KEY=your_value
heroku config:set PAYSTACK_PUBLIC_KEY=your_value
```

#### 1.8 Deploy
```bash
git push heroku main
```

#### 1.9 Create superuser
```bash
heroku run python manage.py createsuperuser
```

### Option 2: AWS (EC2 + RDS)

#### 2.1 Launch EC2 Instance
1. Launch Ubuntu 20.04 LTS instance (t3.micro eligible for free tier)
2. Configure security group:
   - SSH: Port 22 (from your IP)
   - HTTP: Port 80
   - HTTPS: Port 443

#### 2.2 Connect and Install Dependencies
```bash
ssh -i your-key.pem ubuntu@your-instance-ip

# Update system
sudo apt update
sudo apt upgrade -y

# Install required packages
sudo apt install -y python3.11 python3.11-venv python3-pip
sudo apt install -y postgresql postgresql-contrib nginx

# Create app directory
sudo mkdir -p /var/www/hng_task8
cd /var/www/hng_task8
```

#### 2.3 Set Up Virtual Environment
```bash
python3.11 -m venv venv
source venv/bin/activate
```

#### 2.4 Install Python Dependencies
```bash
pip install -r requirements.txt
pip install gunicorn
pip install psycopg2-binary
```

#### 2.5 Configure Environment
```bash
nano .env  # Add your configuration
```

#### 2.6 Run Migrations
```bash
python manage.py migrate
python manage.py collectstatic --noinput
```

#### 2.7 Configure Gunicorn
```bash
# Create systemd service file
sudo nano /etc/systemd/system/hng_task8.service
```

Add:
```ini
[Unit]
Description=HNG Task 8 Django Application
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/var/www/hng_task8
ExecStart=/var/www/hng_task8/venv/bin/gunicorn --workers 3 --bind unix:/var/www/hng_task8/hng_task8.sock hng_task8.wsgi:application

[Install]
WantedBy=multi-user.target
```

Start Gunicorn:
```bash
sudo systemctl start hng_task8
sudo systemctl enable hng_task8
```

#### 2.8 Configure Nginx
```bash
sudo nano /etc/nginx/sites-available/hng_task8
```

Add:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://unix:/var/www/hng_task8/hng_task8.sock;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /var/www/hng_task8/static/;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/hng_task8 /etc/nginx/sites-enabled/
sudo systemctl restart nginx
```

#### 2.9 Set Up SSL with Let's Encrypt
```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

### Option 3: Google Cloud Run

#### 3.1 Create Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

CMD exec gunicorn --bind :$PORT hng_task8.wsgi:application
```

#### 3.2 Deploy
```bash
# Build and push to Cloud Run
gcloud run deploy hng-task8 \
  --source . \
  --platform managed \
  --region us-central1 \
  --set-env-vars GOOGLE_OAUTH_CLIENT_ID=xxx,PAYSTACK_SECRET_KEY=xxx
```

## Post-Deployment

### 1. Set Up Monitoring
```bash
# Install monitoring tools
pip install django-debug-toolbar  # Development only
pip install sentry-sdk  # Error tracking
```

### 2. Configure Logging
```python
# In settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': '/var/log/django/error.log',
        },
    },
    'root': {
        'handlers': ['file'],
        'level': 'ERROR',
    },
}
```

### 3. Set Up Backups
```bash
# PostgreSQL backup script
#!/bin/bash
pg_dump database_name > /backups/db_$(date +%Y%m%d_%H%M%S).sql
```

### 4. Update Webhook URLs
1. Go to Paystack Dashboard
2. Update webhook URL to production URL
3. Test webhook delivery

### 5. Update OAuth Redirect URIs
1. Go to Google Cloud Console
2. Add production URL to authorized redirect URIs
3. Test login flow

### 6. SSL Certificate Setup
For production, always use HTTPS:
- Use Let's Encrypt (free)
- Or AWS Certificate Manager (free for AWS resources)
- Or purchase from a certificate authority

### 7. Monitoring and Alerts
Set up monitoring for:
- Application uptime
- Database performance
- API response times
- Error rates
- Payment transaction failures

## Production Settings

Update `settings.py` for production:

```python
# Production Security Settings
DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_SECURITY_POLICY = {
    "default-src": ("'self'",),
}

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT', '5432'),
    }
}

# Static/Media Files
STATIC_URL = '/static/'
STATIC_ROOT = '/var/www/hng_task8/static/'

MEDIA_URL = '/media/'
MEDIA_ROOT = '/var/www/hng_task8/media/'

# Email Configuration (for notifications)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.getenv('EMAIL_HOST')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', 587))
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD')

# Rate Limiting
REST_FRAMEWORK = {
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle'
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour'
    }
}
```

## Troubleshooting

### Application won't start
```bash
# Check logs
heroku logs --tail  # Heroku

# AWS EC2
journalctl -u hng_task8 -n 100 --no-pager

# Check static files
python manage.py collectstatic --noinput
```

### Database migrations fail
```bash
# Rollback and check status
python manage.py showmigrations

# Run specific migration
python manage.py migrate api 0001
```

### SSL certificate issues
```bash
# Renew Let's Encrypt certificate
sudo certbot renew --dry-run
```

### Payment webhook not working
1. Check webhook URL is accessible
2. Verify IP whitelisting if applicable
3. Check signature validation in logs
4. Test manually with curl

## Performance Optimization

```python
# Database optimization
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'CONN_MAX_AGE': 600,
        'OPTIONS': {
            'connect_timeout': 10,
        }
    }
}

# Caching
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
    }
}

# Query optimization
from django.db import connection
from django.test.utils import override_settings
connection.queries  # Debug mode only
```

## Scaling

As traffic increases:
1. Enable database read replicas
2. Use CDN for static files (CloudFront, Cloudflare)
3. Implement caching layer (Redis)
4. Load balance with multiple app servers
5. Consider microservices architecture for payment processing
