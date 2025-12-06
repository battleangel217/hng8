# HNG Task 8: Google Sign-In & Paystack Payment Integration

A Django backend implementation of Google OAuth 2.0 authentication and Paystack payment processing with secure API endpoints.

## Features

- ✅ Google OAuth 2.0 Server-Side Flow
- ✅ User authentication and profile storage
- ✅ Paystack payment initialization and tracking
- ✅ Transaction status verification
- ✅ Webhook signature verification for security
- ✅ Idempotency for payment initiation
- ✅ Django REST Framework API endpoints
- ✅ Custom User model with OAuth integration

## Technology Stack

- Django 6.0
- Django REST Framework 3.14.0
- Python 3.8+
- SQLite (default) or PostgreSQL

## Installation

### 1. Clone the repository
```bash
cd /home/battleangel/Documents/HNGTASKS/HNG_TASK8
```

### 2. Create and activate virtual environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up environment variables
```bash
cp .env.example .env
```

Edit `.env` and add your credentials:
```
GOOGLE_OAUTH_CLIENT_ID=your_client_id
GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret
PAYSTACK_SECRET_KEY=your_secret_key
PAYSTACK_PUBLIC_KEY=your_public_key
```

### 5. Run migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create a superuser (optional for admin access)
```bash
python manage.py createsuperuser
```

### 7. Start the development server
```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000`

## Getting Google OAuth Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable the Google+ API
4. Go to "Credentials" and create an OAuth 2.0 Client ID
5. Add authorized redirect URIs:
   - `http://localhost:8000/auth/google/callback/` (development)
   - Your production URL
6. Copy your Client ID and Client Secret to `.env`

## Getting Paystack Credentials

1. Sign up at [Paystack](https://paystack.com/)
2. Go to Settings → API Keys & Webhooks
3. Copy your Secret Key and Public Key
4. Add these to `.env`

## API Endpoints

### 1. Google Authentication

#### Initiate Google Sign-In
```http
GET /auth/google/
```
**Response (200):**
```json
{
  "google_auth_url": "https://accounts.google.com/o/oauth2/v2/auth?..."
}
```

#### Google OAuth Callback
```http
GET /auth/google/callback/?code=authorization_code
```
**Response (200):**
```json
{
  "id": 1,
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "picture": "https://example.com/picture.jpg",
  "google_id": "1234567890"
}
```

**Error Responses:**
- `400 Bad Request` - Missing authorization code
- `401 Unauthorized` - Invalid or expired code
- `500 Internal Server Error` - Server-side error

### 2. Payment Initiation

#### Initiate Paystack Payment
```http
POST /payments/paystack/initiate/
Content-Type: application/json
Authorization: Bearer <session_token>

{
  "amount": 5000
}
```

**Parameters:**
- `amount` (required, integer): Amount in kobo (1 Naira = 100 kobo)

**Response (201):**
```json
{
  "reference": "tnx_1a2b3c4d5e6f",
  "authorization_url": "https://checkout.paystack.com/0iaufh75282...",
  "amount": 5000
}
```

**Error Responses:**
- `400 Bad Request` - Invalid amount
- `401 Unauthorized` - User not authenticated
- `402 Payment Required` - Paystack API error
- `500 Internal Server Error` - Server error

### 3. Payment Status

#### Get Transaction Status
```http
GET /payments/{reference}/status/
Authorization: Bearer <session_token>
```

**Query Parameters:**
- `refresh` (optional): Set to `true` to force refresh from Paystack

**Response (200):**
```json
{
  "reference": "tnx_1a2b3c4d5e6f",
  "status": "success|failed|pending|cancelled",
  "amount": 5000,
  "paid_at": "2024-12-06T10:30:00Z"
}
```

**Error Responses:**
- `403 Forbidden` - Not authorized to view this transaction
- `404 Not Found` - Transaction not found
- `500 Internal Server Error` - Server error

### 4. Paystack Webhook

#### Receive Payment Updates
```http
POST /payments/paystack/webhook/
Content-Type: application/json
X-Paystack-Signature: signature_hash

{
  "event": "charge.success",
  "data": {
    "reference": "tnx_1a2b3c4d5e6f",
    "status": "success",
    "amount": 5000,
    ...
  }
}
```

**Response (200):**
```json
{
  "status": true
}
```

**Configuration:**
1. Go to Paystack Dashboard → Settings → API Keys & Webhooks
2. Set webhook URL to: `https://yourdomain.com/payments/paystack/webhook/`
3. The webhook handler validates signatures using `PAYSTACK_SECRET_KEY`

## Database Models

### User Model
Extends Django's AbstractUser with OAuth fields:
- `google_id`: Unique Google identifier
- `picture`: Profile picture URL from Google

### Transaction Model
Stores payment transaction data:
- `reference`: Unique Paystack transaction reference
- `amount`: Amount in kobo
- `status`: Payment status (pending, success, failed, cancelled)
- `authorization_url`: Paystack checkout URL
- `paid_at`: Timestamp when payment completed
- `created_at`, `updated_at`: Automatic timestamps

## Security Considerations

### Implemented
1. ✅ HTTPS-only redirect URIs for OAuth
2. ✅ CSRF protection on all state-changing operations
3. ✅ Webhook signature verification using HMAC-SHA512
4. ✅ User authorization checks on payment endpoints
5. ✅ Secure credential storage in environment variables
6. ✅ Idempotency for payment initialization

### Best Practices
1. Never commit credentials to git - use `.env` file
2. Rotate API keys regularly
3. Monitor webhook logs for failed signatures
4. Use HTTPS in production
5. Implement rate limiting for API endpoints
6. Add IP whitelisting for webhooks if possible

## Error Handling

All endpoints return proper HTTP status codes:

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request (invalid input) |
| 401 | Unauthorized (invalid credentials) |
| 402 | Payment Required (payment provider error) |
| 403 | Forbidden (user not authorized) |
| 404 | Not Found |
| 500 | Internal Server Error |

## Idempotency

The payment initiation endpoint implements idempotency:
- If you submit the same request twice, you get the same reference
- Existing transactions are returned only to their original creator
- Uses Paystack's reference as the idempotency key

## Testing

### Test Google OAuth Flow
```bash
curl http://localhost:8000/auth/google/
```

### Test Payment Initiation
```bash
# First, authenticate to get a session
# Then initiate payment
curl -X POST http://localhost:8000/payments/paystack/initiate/ \
  -H "Content-Type: application/json" \
  -d '{"amount": 5000}'
```

### Test Payment Status
```bash
curl http://localhost:8000/payments/{reference}/status/
```

## Admin Interface

Access Django admin at `http://localhost:8000/admin/`

- View and manage users
- Monitor transactions
- Check payment statuses
- Handle refunds or manual status updates

## Environment Variables Reference

```
GOOGLE_OAUTH_CLIENT_ID          Your Google OAuth Client ID
GOOGLE_OAUTH_CLIENT_SECRET      Your Google OAuth Client Secret
GOOGLE_OAUTH_REDIRECT_URI       Callback URL (default: http://localhost:8000/auth/google/callback/)
PAYSTACK_SECRET_KEY             Your Paystack Secret Key
PAYSTACK_PUBLIC_KEY             Your Paystack Public Key
```

## Production Deployment

### Important Changes for Production:
1. Set `DEBUG = False` in settings
2. Use a proper database (PostgreSQL recommended)
3. Generate a new `SECRET_KEY`
4. Set `ALLOWED_HOSTS` to your domain
5. Use HTTPS for all OAuth redirects
6. Set up environment variables on your server
7. Use gunicorn or similar WSGI server
8. Configure CORS if frontend is separate
9. Set up proper logging and monitoring
10. Enable database backups

## Troubleshooting

### "Invalid authorization code" error
- Ensure redirect URI matches exactly in Google Console and settings
- Check that authorization code hasn't expired (usually 10 minutes)

### "Failed to initialize payment" error
- Verify Paystack secret key is correct
- Check Paystack API status
- Ensure amount is in kobo (not naira)

### Webhook not receiving updates
- Verify webhook URL is publicly accessible
- Check X-Paystack-Signature header is present
- Ensure signature verification passes
- Check server logs for errors

## File Structure

```
HNG_TASK8/
├── manage.py
├── requirements.txt
├── .env.example
├── README.md
├── hng_task8/                 # Project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
└── api/                       # App with all features
    ├── models.py              # User and Transaction models
    ├── views.py               # All API endpoints
    ├── serializers.py         # DRF serializers
    ├── urls.py                # API routes
    ├── admin.py               # Django admin config
    └── apps.py                # App config
```

## License

This project is part of the HNG Internship Program.

## Support

For issues or questions, refer to:
- Django Documentation: https://docs.djangoproject.com/
- Django REST Framework: https://www.django-rest-framework.org/
- Google OAuth: https://developers.google.com/identity/protocols/oauth2
- Paystack Documentation: https://paystack.com/docs/
# hng8
