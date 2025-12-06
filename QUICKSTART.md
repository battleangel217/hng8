# Quick Start Guide

Get up and running in 5 minutes!

## Prerequisites
- Python 3.8+
- pip
- Git

## Step 1: Clone and Setup (2 minutes)

```bash
cd /home/battleangel/Documents/HNGTASKS/HNG_TASK8

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Configure Credentials (2 minutes)

Create `.env` file:
```bash
cp .env.example .env
nano .env
```

Add your credentials (get them from Google Cloud and Paystack dashboards):
```
GOOGLE_OAUTH_CLIENT_ID=your_client_id
GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret
PAYSTACK_SECRET_KEY=sk_test_xxx
PAYSTACK_PUBLIC_KEY=pk_test_xxx
```

## Step 3: Initialize Database (1 minute)

```bash
python manage.py migrate
python manage.py createsuperuser
```

## Step 4: Run Server (1 minute)

```bash
python manage.py runserver
```

Visit `http://localhost:8000` in your browser.

## Test the API

### Test Google OAuth
```bash
curl http://localhost:8000/auth/google/
```

### Test Payment (requires authentication)
```bash
# First, authenticate or use Django admin
# Then test payment endpoint:
curl -X POST http://localhost:8000/payments/paystack/initiate/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=your_session_id" \
  -d '{"amount": 5000}'
```

## Access Admin Panel

1. Visit `http://localhost:8000/admin/`
2. Log in with superuser credentials created above
3. Manage users and transactions

## Next Steps

- Read [SETUP.md](SETUP.md) for detailed setup instructions
- Read [README.md](README.md) for complete documentation
- Read [API_GUIDE.md](API_GUIDE.md) for API usage examples
- Read [DEPLOYMENT.md](DEPLOYMENT.md) for production deployment

## Troubleshooting

### Port 8000 already in use?
```bash
python manage.py runserver 8001
```

### Missing dependencies?
```bash
pip install -r requirements.txt
```

### Database errors?
```bash
rm db.sqlite3
python manage.py migrate
python manage.py createsuperuser
```

### .env file issues?
```bash
# Install python-dotenv if not already installed
pip install python-dotenv
```

## Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/auth/google/` | GET | Get Google login URL |
| `/auth/google/callback/` | GET | Google callback (automatic) |
| `/payments/paystack/initiate/` | POST | Start a payment |
| `/payments/{ref}/status/` | GET | Check payment status |
| `/payments/paystack/webhook/` | POST | Paystack webhook (server-only) |
| `/admin/` | GET | Django admin panel |

## File Structure

```
api/
├── models.py          # User and Transaction models
├── views.py           # All API endpoints
├── serializers.py     # DRF serializers
├── urls.py            # URL routes
├── admin.py           # Admin configuration
└── tests.py           # Test cases
```

## Common Commands

```bash
# Run server
python manage.py runserver

# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Run tests
python manage.py test

# Create superuser
python manage.py createsuperuser

# Access Django shell
python manage.py shell

# Collect static files
python manage.py collectstatic

# Run specific test
python manage.py test api.tests.GoogleOAuthTestCase
```

## Documentation Files

- **README.md** - Full project documentation
- **SETUP.md** - Detailed setup instructions
- **API_GUIDE.md** - Complete API usage guide with examples
- **DEPLOYMENT.md** - Production deployment guide
- **QUICKSTART.md** - This file!

---

**All set!** You now have a fully functional Google OAuth + Paystack payment backend.

For questions, check the docs or refer to:
- Django: https://docs.djangoproject.com/
- DRF: https://www.django-rest-framework.org/
- Google OAuth: https://developers.google.com/identity/
- Paystack: https://paystack.com/docs/
