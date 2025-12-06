# API Usage Guide

Complete examples for testing and integrating with the API endpoints.

## Authentication

This API uses Django session-based authentication for protected endpoints. Users must be authenticated via Google OAuth to access payment endpoints.

## Testing Tools

- **cURL**: Command-line HTTP client
- **Postman**: API testing GUI
- **HTTPie**: User-friendly alternative to cURL
- **Python requests**: For programmatic access

## Endpoint Examples

### 1. Google OAuth Endpoints

#### 1.1 Get Google Authorization URL

**Request:**
```bash
curl -X GET http://localhost:8000/auth/google/
```

**Response (200 OK):**
```json
{
  "google_auth_url": "https://accounts.google.com/o/oauth2/v2/auth?client_id=xxx&redirect_uri=http%3A%2F%2Flocalhost%3A8000%2Fauth%2Fgoogle%2Fcallback%2F&response_type=code&scope=openid+email+profile&access_type=offline"
}
```

**Steps to complete Google login:**
1. Copy the URL from response
2. Visit it in your browser
3. Log in with Google account
4. Approve permissions
5. You'll be redirected back to callback endpoint

#### 1.2 Google OAuth Callback (Automatic)

When Google redirects back with the authorization code, the following happens automatically:

**Request:**
```
http://localhost:8000/auth/google/callback/?code=4/0AY0e-g7dH2c4d5e...
```

**Response (200 OK):**
```json
{
  "id": 1,
  "email": "user@gmail.com",
  "first_name": "John",
  "last_name": "Doe",
  "picture": "https://lh3.googleusercontent.com/a/default-user=s96-c",
  "google_id": "1234567890"
}
```

**Error Responses:**

Missing code:
```json
{
  "error": "Authorization code is missing"
}
```

Invalid code:
```json
{
  "error": "Failed to exchange code for token"
}
```

---

### 2. Payment Endpoints

#### 2.1 Initiate Paystack Payment

**Request:**
```bash
curl -X POST http://localhost:8000/payments/paystack/initiate/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=your_session_id" \
  -d '{
    "amount": 5000
  }'
```

**Using Postman:**
1. Method: POST
2. URL: `http://localhost:8000/payments/paystack/initiate/`
3. Headers: `Content-Type: application/json`
4. Body (raw JSON):
```json
{
  "amount": 5000
}
```

**Response (201 Created):**
```json
{
  "reference": "tnx_1a2b3c4d5e6f",
  "authorization_url": "https://checkout.paystack.com/0iaufh75282...",
  "amount": 5000
}
```

**Next Steps:**
1. Redirect user to `authorization_url`
2. User completes payment on Paystack
3. Receive webhook or check status

**Error Responses:**

Invalid amount:
```json
{
  "amount": ["Ensure this value is greater than or equal to 1."]
}
```

Paystack API error:
```json
{
  "error": "Failed to initialize payment with Paystack"
}
```

User not authenticated:
```json
{
  "detail": "Authentication credentials were not provided."
}
```

---

#### 2.2 Check Payment Status

**Request:**
```bash
curl -X GET "http://localhost:8000/payments/tnx_1a2b3c4d5e6f/status/" \
  -H "Cookie: sessionid=your_session_id"
```

**With refresh parameter:**
```bash
curl -X GET "http://localhost:8000/payments/tnx_1a2b3c4d5e6f/status/?refresh=true" \
  -H "Cookie: sessionid=your_session_id"
```

**Response (200 OK):**
```json
{
  "reference": "tnx_1a2b3c4d5e6f",
  "status": "success",
  "amount": 5000,
  "paid_at": "2024-12-06T10:30:00Z"
}
```

**Possible status values:**
- `pending`: Payment initiated, awaiting completion
- `success`: Payment completed successfully
- `failed`: Payment failed
- `cancelled`: Payment was cancelled

**Error Responses:**

Transaction not found:
```json
{
  "error": "Transaction not found"
}
```

Unauthorized access:
```json
{
  "error": "Unauthorized access to transaction"
}
```

---

#### 2.3 Paystack Webhook (Server-to-Server)

The webhook is called by Paystack directly and does not require manual testing in most cases.

**How it works:**
1. Customer completes payment on Paystack
2. Paystack sends webhook POST to your endpoint
3. Your server verifies the signature
4. Transaction status is updated in database

**Webhook Event:**
```json
{
  "event": "charge.success",
  "data": {
    "id": 123456789,
    "reference": "tnx_1a2b3c4d5e6f",
    "amount": 5000,
    "customer": {
      "id": 12345,
      "email": "user@gmail.com"
    },
    "status": "success",
    "authorization": {
      "payment_type": "card",
      "card_type": "visa"
    }
  }
}
```

**Manual Testing with cURL:**

Generate signature:
```bash
# Using bash
SECRET_KEY="sk_test_xxx"
BODY='{"event":"charge.success","data":{"reference":"tnx_test123","status":"success"}}'

SIGNATURE=$(echo -n "$BODY" | openssl dgst -sha512 -hmac "$SECRET_KEY" -hex | cut -d' ' -f2)
```

Send webhook:
```bash
curl -X POST http://localhost:8000/payments/paystack/webhook/ \
  -H "Content-Type: application/json" \
  -H "X-Paystack-Signature: $SIGNATURE" \
  -d "$BODY"
```

**Response (200 OK):**
```json
{
  "status": true
}
```

---

## Python Integration Examples

### Complete OAuth + Payment Flow

```python
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"
SESSION = requests.Session()

class PaymentClient:
    def __init__(self, base_url=BASE_URL):
        self.base_url = base_url
        self.session = requests.Session()
    
    # ============ Google OAuth ============
    
    def get_google_auth_url(self):
        """Get Google authorization URL"""
        response = self.session.get(f"{self.base_url}/auth/google/")
        return response.json()['google_auth_url']
    
    def complete_google_auth(self, code):
        """Complete Google OAuth with authorization code"""
        response = self.session.get(
            f"{self.base_url}/auth/google/callback/",
            params={'code': code}
        )
        return response.json()
    
    # ============ Payments ============
    
    def initiate_payment(self, amount):
        """
        Initiate a payment
        
        Args:
            amount: Amount in kobo (e.g., 5000 for 50 Naira)
        """
        response = self.session.post(
            f"{self.base_url}/payments/paystack/initiate/",
            json={'amount': amount}
        )
        return response.json()
    
    def check_payment_status(self, reference, refresh=False):
        """
        Check payment status
        
        Args:
            reference: Transaction reference
            refresh: Force refresh from Paystack
        """
        params = {}
        if refresh:
            params['refresh'] = 'true'
        
        response = self.session.get(
            f"{self.base_url}/payments/{reference}/status/",
            params=params
        )
        return response.json()

# ============ Example Usage ============

if __name__ == "__main__":
    client = PaymentClient()
    
    # Step 1: Get Google auth URL
    auth_url = client.get_google_auth_url()
    print(f"Visit this URL: {auth_url}")
    
    # Step 2: After login, use the code provided
    # code = input("Enter authorization code from redirect: ")
    # user = client.complete_google_auth(code)
    # print(f"Logged in as: {user['email']}")
    
    # Step 3: Initiate payment (requires authentication)
    # payment = client.initiate_payment(5000)  # 50 Naira
    # print(f"Payment reference: {payment['reference']}")
    # print(f"Pay here: {payment['authorization_url']}")
    
    # Step 4: Check status
    # status = client.check_payment_status(payment['reference'])
    # print(f"Status: {status['status']}")
```

### Webhook Verification Example

```python
import hmac
import hashlib
import json

def verify_paystack_signature(request_body, signature, secret_key):
    """
    Verify Paystack webhook signature
    
    Args:
        request_body: Raw request body (bytes)
        signature: X-Paystack-Signature header value
        secret_key: PAYSTACK_SECRET_KEY
    
    Returns:
        True if signature is valid, False otherwise
    """
    expected_signature = hmac.new(
        secret_key.encode(),
        request_body,
        hashlib.sha512
    ).hexdigest()
    
    return hmac.compare_digest(signature, expected_signature)

# Example usage
webhook_payload = b'{"event":"charge.success","data":{"reference":"tnx_123"}}'
signature = request.headers.get('X-Paystack-Signature')
secret_key = "your_paystack_secret_key"

if verify_paystack_signature(webhook_payload, signature, secret_key):
    data = json.loads(webhook_payload)
    print("Webhook verified!")
else:
    print("Invalid signature!")
```

---

## Common Use Cases

### Use Case 1: Simple Login & Payment

```bash
# 1. Get auth URL
curl http://localhost:8000/auth/google/

# 2. Manually visit the URL, log in, get redirected (creates session)

# 3. Initiate payment
curl -X POST http://localhost:8000/payments/paystack/initiate/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=xxx" \
  -d '{"amount": 100000}'  # 1000 Naira

# 4. User completes payment on Paystack

# 5. Check status
curl http://localhost:8000/payments/tnx_abc123/status/ \
  -H "Cookie: sessionid=xxx"
```

### Use Case 2: Multiple Transactions

```python
client = PaymentClient()

# Same user, multiple transactions
amounts = [5000, 10000, 25000]  # Different amounts in kobo
references = []

for amount in amounts:
    payment = client.initiate_payment(amount)
    references.append(payment['reference'])
    print(f"Pay {amount/100} Naira: {payment['authorization_url']}")

# Check all statuses
for ref in references:
    status = client.check_payment_status(ref)
    print(f"{ref}: {status['status']}")
```

### Use Case 3: Retry Failed Payments

```python
client = PaymentClient()

def retry_payment(reference, max_retries=3):
    """Retry a failed payment"""
    for attempt in range(max_retries):
        status = client.check_payment_status(reference, refresh=True)
        
        if status['status'] == 'success':
            return True
        
        if status['status'] == 'failed':
            # Initiate new payment
            amount = status['amount']
            new_payment = client.initiate_payment(amount)
            print(f"Retry initiated: {new_payment['reference']}")
            return False
    
    return False
```

---

## Testing Checklist

- [ ] Google OAuth flow completes successfully
- [ ] User is created/updated in database
- [ ] User profile picture is saved
- [ ] Payment initiation returns valid reference
- [ ] Paystack checkout URL works
- [ ] Payment status updates after webhook
- [ ] Duplicate payment attempts return existing reference
- [ ] Unauthorized users cannot see other users' transactions
- [ ] All error responses have correct status codes
- [ ] Webhook signature validation works
- [ ] Database transactions persist correctly

## Debugging Tips

### Enable logging
```python
# In settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'DEBUG',
    },
}
```

### Print request/response details
```python
import logging
logging.basicConfig(level=logging.DEBUG)
requests.packages.urllib3.add_stderr_logger()
```

### Check database
```bash
python manage.py shell

# Query users
from api.models import User
User.objects.all().values('email', 'google_id')

# Query transactions
from api.models import Transaction
Transaction.objects.all().values('reference', 'status', 'amount')
```

---

## Rate Limiting Recommendations

For production, add rate limiting to prevent abuse:

```python
# In settings.py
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
