# Quick Reference Card

## Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with credentials
python manage.py migrate
python manage.py runserver
```

## API Endpoints Cheat Sheet

### Google OAuth
```
GET /auth/google/
Response: {"google_auth_url": "..."}

GET /auth/google/callback/?code=abc123
Response: {"id": 1, "email": "user@gmail.com", ...}
```

### Payments
```
POST /payments/paystack/initiate/
Body: {"amount": 5000}
Response: {"reference": "tnx_123", "authorization_url": "..."}

GET /payments/tnx_123/status/?refresh=true
Response: {"reference": "tnx_123", "status": "success", "amount": 5000}

POST /payments/paystack/webhook/
Headers: X-Paystack-Signature: sha512_signature
Body: {"event": "charge.success", "data": {...}}
Response: {"status": true}
```

## Environment Variables

```
GOOGLE_OAUTH_CLIENT_ID=
GOOGLE_OAUTH_CLIENT_SECRET=
GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/auth/google/callback/
PAYSTACK_SECRET_KEY=
PAYSTACK_PUBLIC_KEY=
```

## Common Django Commands

```bash
# Server
python manage.py runserver

# Database
python manage.py migrate
python manage.py makemigrations

# Testing
python manage.py test
python manage.py test api.tests.GoogleOAuthTestCase

# Admin
python manage.py createsuperuser

# Shell
python manage.py shell

# Static files
python manage.py collectstatic
```

## Database Models

### User
```python
id (auto)
username
email
first_name
last_name
google_id (OAuth ID)
picture (profile URL)
is_active, is_staff, is_superuser
date_joined
```

### Transaction
```python
id (auto)
user (FK to User)
reference (unique, indexed)
amount (in kobo)
status (pending|success|failed|cancelled)
authorization_url
paid_at (timestamp)
created_at, updated_at
```

## HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | OK |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 402 | Payment Required |
| 403 | Forbidden |
| 404 | Not Found |
| 500 | Server Error |

## Testing with cURL

```bash
# Get Google auth URL
curl http://localhost:8000/auth/google/

# Initiate payment (with session)
curl -X POST http://localhost:8000/payments/paystack/initiate/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=xxx" \
  -d '{"amount": 5000}'

# Check status
curl http://localhost:8000/payments/ref_123/status/ \
  -H "Cookie: sessionid=xxx"

# Test webhook (with valid signature)
curl -X POST http://localhost:8000/payments/paystack/webhook/ \
  -H "Content-Type: application/json" \
  -H "X-Paystack-Signature: signature_hash" \
  -d '{"event": "charge.success", "data": {...}}'
```

## File Locations

| File | Purpose |
|------|---------|
| `settings.py` | Django configuration |
| `urls.py` | URL routing |
| `api/models.py` | User & Transaction models |
| `api/views.py` | Endpoint implementations |
| `api/serializers.py` | Data validation |
| `api/tests.py` | Unit & integration tests |
| `api/admin.py` | Admin interface |

## Quick Troubleshooting

| Issue | Solution |
|-------|----------|
| Port 8000 in use | `python manage.py runserver 8001` |
| Missing module | `pip install -r requirements.txt` |
| Database error | `python manage.py migrate --run-syncdb` |
| .env not loading | Install `python-dotenv`: `pip install python-dotenv` |
| OAuth redirect mismatch | Check URL matches exactly in Google Console |
| Webhook not verifying | Check signature header and secret key |

## Key Concepts

### Idempotency
Payment requests with same data return same reference - safe to retry

### Webhook Signature
HMAC-SHA512 of request body using secret key - validates webhook authenticity

### Status Refresh
Optional `?refresh=true` parameter forces API call to Paystack for latest status

### User Authorization
Transactions are user-specific - can only access own transactions

## Documentation Files

| File | Content |
|------|---------|
| `README.md` | Complete feature overview |
| `SETUP.md` | Detailed setup instructions |
| `QUICKSTART.md` | 5-minute quick start |
| `API_GUIDE.md` | API usage with examples |
| `DEPLOYMENT.md` | Production deployment |
| `ARCHITECTURE.md` | Design decisions |
| `PROJECT_SUMMARY.md` | Project overview |

## Performance Tips

1. **Database**: Use PostgreSQL in production (not SQLite)
2. **Caching**: Add Redis for frequently accessed data
3. **Async**: Use Celery for webhook processing
4. **Monitoring**: Set up error tracking with Sentry
5. **Optimization**: Enable query caching with Django ORM

## Security Reminders

✅ Never commit `.env` to git
✅ Always use HTTPS in production
✅ Verify webhook signatures
✅ Check user authorization before returning data
✅ Validate all input data
✅ Use environment variables for secrets
✅ Rotate API keys regularly

## Getting Help

1. Check README.md for overview
2. Check SETUP.md for installation issues
3. Check API_GUIDE.md for API usage
4. Check DEPLOYMENT.md for production issues
5. Check ARCHITECTURE.md for design questions
6. Review api/tests.py for usage examples
7. Check Django docs: https://docs.djangoproject.com/
8. Check DRF docs: https://www.django-rest-framework.org/

---

**Quick Access**:
- Admin: http://localhost:8000/admin/
- API Root: http://localhost:8000/
- Google Auth: GET http://localhost:8000/auth/google/
- Payment: POST http://localhost:8000/payments/paystack/initiate/
