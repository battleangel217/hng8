# Setup Guide

This guide walks through the complete setup process for the HNG Task 8 project.

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Git
- A text editor or IDE (VS Code, PyCharm, etc.)

## Step 1: Initial Setup

### 1.1 Navigate to project directory
```bash
cd /home/battleangel/Documents/HNGTASKS/HNG_TASK8
```

### 1.2 Create virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 1.3 Install dependencies
```bash
pip install -r requirements.txt
```

## Step 2: Configure Environment Variables

### 2.1 Create .env file
```bash
cp .env.example .env
```

### 2.2 Get Google OAuth Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a Project" → "New Project"
3. Name it "HNG Task 8" and click Create
4. Enable the Google+ API:
   - Search for "Google+ API" in the search bar
   - Click Enable
5. Create OAuth 2.0 Credentials:
   - Go to Credentials (left sidebar)
   - Click "Create Credentials" → "OAuth Client ID"
   - Choose "Web application"
   - Under "Authorized redirect URIs", add:
     - `http://localhost:8000/auth/google/callback/`
   - Click Create
   - Copy the Client ID and Client Secret

### 2.3 Get Paystack Credentials

1. Sign up at [Paystack](https://paystack.com/)
2. Verify your email and complete account setup
3. Go to Settings → API Keys & Webhooks
4. Copy your Secret Key and Public Key
5. Set up webhook:
   - Webhook URL: `http://localhost:8000/payments/paystack/webhook/`
   - For local testing, you can use ngrok to expose your local server:
     ```bash
     ngrok http 8000
     # Then update webhook URL to ngrok URL
     ```

### 2.4 Update .env file
```
GOOGLE_OAUTH_CLIENT_ID=your_client_id_here
GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret_here
GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/auth/google/callback/
PAYSTACK_SECRET_KEY=your_secret_key_here
PAYSTACK_PUBLIC_KEY=your_public_key_here
```

## Step 3: Database Setup

### 3.1 Create migrations
```bash
python manage.py makemigrations
```

### 3.2 Apply migrations
```bash
python manage.py migrate
```

### 3.3 Create superuser (optional, for admin access)
```bash
python manage.py createsuperuser
```
- Username: admin
- Email: admin@example.com
- Password: (choose a password)

## Step 4: Run Development Server

```bash
python manage.py runserver
```

You should see output like:
```
Starting development server at http://127.0.0.1:8000/
Quit the server with CONTROL-C.
```

## Step 5: Test the Setup

### 5.1 Test Google OAuth endpoint
```bash
curl http://localhost:8000/auth/google/
```

Should return:
```json
{
  "google_auth_url": "https://accounts.google.com/o/oauth2/v2/auth?..."
}
```

### 5.2 Access Django Admin
1. Create a superuser (if not done above):
   ```bash
   python manage.py createsuperuser
   ```
2. Go to http://localhost:8000/admin/
3. Log in with your superuser credentials

### 5.3 Test with a Client Session
```bash
# Create a test script to test authentication flow
python manage.py shell
```

Then in the Python shell:
```python
from api.models import User
# Test user creation
user = User.objects.create_user(
    username='testuser',
    email='test@example.com',
    password='testpass123'
)
print(f"User created: {user}")
```

## Step 6: Complete Google OAuth Flow (Manual)

1. Visit: http://localhost:8000/auth/google/
2. Copy the `google_auth_url` from the response
3. Paste it in your browser
4. Log in with your Google account
5. Approve the permissions
6. You'll be redirected back to the callback endpoint with a code
7. The system will create/update your user record

## Step 7: Test Payment Flow

### 7.1 Get session/authentication
Using curl with cookies:
```bash
# Create a test user via admin first, or use the Google OAuth flow
# Then test payment endpoint:

curl -X POST http://localhost:8000/payments/paystack/initiate/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=your_session_id" \
  -d '{"amount": 5000}'
```

### 7.2 Check payment status
```bash
curl http://localhost:8000/payments/{reference}/status/ \
  -H "Cookie: sessionid=your_session_id"
```

## Step 8: Webhook Testing (Using ngrok)

### 8.1 Install ngrok
```bash
# Download from https://ngrok.com/
# Or using brew (macOS):
brew install ngrok

# Or using apt (Ubuntu):
sudo apt-get install ngrok-io
```

### 8.2 Expose local server
```bash
ngrok http 8000
```

You'll see:
```
ngrok by @inconshrevat (Ctrl+C to quit)

Forwarding                  -> http://localhost:8000
Forwarding                  -> http://localhost:8000

Your ngrok url: https://abc123def456.ngrok.io
```

### 8.3 Update Paystack webhook
1. Go to Paystack Dashboard → Settings → API Keys & Webhooks
2. Update Webhook URL to: `https://abc123def456.ngrok.io/payments/paystack/webhook/`

## Troubleshooting

### Port 8000 already in use
```bash
python manage.py runserver 8001  # Use a different port
```

### Database errors
```bash
# Reset database (WARNING: Deletes all data)
rm db.sqlite3
python manage.py migrate
python manage.py createsuperuser
```

### Google OAuth redirect URI mismatch
- Ensure the redirect URI in Google Console matches exactly:
  - Must include protocol: `http://` or `https://`
  - Must include port if not default: `:8000`
  - Must include trailing slash: `/`
  - Must match `GOOGLE_OAUTH_REDIRECT_URI` in `.env`

### Paystack API errors
- Verify secret key is correct (no extra spaces)
- Check Paystack API status at status.paystack.com
- Test with Paystack test keys first (prefixed with `sk_test_`)

### ImportError: No module named 'dotenv'
```bash
pip install python-dotenv
```

### ImportError: No module named 'requests'
```bash
pip install requests
```

## Next Steps

1. Review the API documentation in README.md
2. Implement frontend integration if needed
3. Set up additional middleware (CORS, Rate Limiting)
4. Configure production settings
5. Deploy to a hosting service (Heroku, AWS, Google Cloud, etc.)

## Additional Resources

- Django Tutorial: https://docs.djangoproject.com/en/6.0/intro/
- DRF Documentation: https://www.django-rest-framework.org/
- Google OAuth Guide: https://developers.google.com/identity/protocols/oauth2
- Paystack API Docs: https://paystack.com/docs/api/
