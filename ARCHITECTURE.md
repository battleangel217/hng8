# Architecture & Design Decisions

This document explains the architectural choices and design patterns used in the HNG Task 8 implementation.

## Project Architecture

```
┌─────────────────────────────────────────────────────┐
│           Django REST Framework API                  │
│                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────┐│
│  │ Google OAuth │  │   Paystack   │  │  Webhooks  ││
│  │  Endpoints   │  │  Endpoints   │  │  Endpoint  ││
│  └──────────────┘  └──────────────┘  └────────────┘│
│         ▲                ▲                   ▲      │
│         │                │                   │      │
│  ┌──────┴────────┬───────┴──────┬───────────┴─────┐│
│  │                                                  ││
│  │  API Serializers & Validators                   ││
│  │                                                  ││
│  └─────────┬──────────────────────────────┬────────┘│
│            │                              │         │
│  ┌─────────┴─────────┐  ┌────────────────┴──────┐  │
│  │   User Model      │  │   Transaction Model   │  │
│  │   (Custom Auth)   │  │   (Payment Tracking)  │  │
│  └───────────────────┘  └───────────────────────┘  │
│            │                       │                │
└────────────┼───────────────────────┼────────────────┘
             │                       │
      ┌──────▼────────────┐  ┌──────▼──────────┐
      │  SQLite/PostgreSQL│  │   External APIs │
      │   Database        │  │  ┌────────────┐ │
      │                   │  │  │Google OAuth│ │
      │ ┌──────────────┐  │  │  └────────────┘ │
      │ │ Users Table  │  │  │  ┌────────────┐ │
      │ ├──────────────┤  │  │  │  Paystack  │ │
      │ │ Transactions │  │  │  └────────────┘ │
      │ │ Table        │  │  │                  │
      │ └──────────────┘  │  │                  │
      └───────────────────┘  └──────────────────┘
```

## Core Components

### 1. Models Layer (`api/models.py`)

#### User Model
- **Extends**: Django's `AbstractUser`
- **Custom Fields**:
  - `google_id`: Stores Google's unique identifier
  - `picture`: Profile picture URL
- **Rationale**: Allows seamless integration with Django's authentication system while storing OAuth-specific data

#### Transaction Model
- **Fields**:
  - `reference`: Paystack's unique transaction ID (idempotency key)
  - `amount`: Stored in kobo for precision
  - `status`: Tracks payment lifecycle
  - `authorization_url`: Paystack checkout link
  - `paid_at`: Timestamp for successful payments
  - `user`: Foreign key to User model
- **Rationale**: Enables transaction history tracking and audit trails

### 2. Serializers Layer (`api/serializers.py`)

- **UserSerializer**: Handles user data representation
- **TransactionSerializer**: Exposes transaction details safely
- **PaymentInitiateSerializer**: Validates payment input
- **PaymentStatusSerializer**: Returns transaction status
- **Rationale**: DRF serializers provide automatic validation, transformation, and documentation

### 3. Views Layer (`api/views.py`)

#### Google OAuth Views
- `google_auth_start()`: Generates authorization URL
- `google_auth_callback()`: Handles OAuth callback and token exchange
- **Flow**:
  1. Generate Google auth URL
  2. User logs in at Google
  3. Google redirects with code
  4. Backend exchanges code for tokens
  5. Backend fetches user info
  6. User created/updated in database

#### Payment Views
- `initiate_payment()`: Creates Paystack transaction
- `payment_status()`: Checks payment status with optional refresh
- `paystack_webhook()`: Receives and processes Paystack updates
- **Flow**:
  1. User requests payment
  2. Backend calls Paystack API
  3. Paystack returns checkout URL
  4. User completes payment
  5. Paystack sends webhook
  6. Database updated with status

### 4. URL Routing (`api/urls.py`)

RESTful URL design:
```
GET    /auth/google/                      - Get OAuth URL
GET    /auth/google/callback/             - OAuth callback
POST   /payments/paystack/initiate/       - Start payment
GET    /payments/{reference}/status/      - Check status
POST   /payments/paystack/webhook/        - Webhook handler
```

## Design Patterns Used

### 1. Idempotency Pattern

**Problem**: Duplicate payment requests could create multiple transactions.

**Solution**:
```python
# Check if transaction already exists
existing_transaction = Transaction.objects.filter(reference=reference).first()
if existing_transaction:
    if existing_transaction.user != user:
        # Prevent unauthorized access
        return Response({'error': 'Unauthorized'}, status=403)
    return existing_transaction
```

**Benefits**:
- Safe retries
- Prevents accidental duplicate charges
- User-specific access control

### 2. Factory Pattern (OAuth Callback)

**Problem**: Need flexible user creation/update logic.

**Solution**:
```python
# Django's update_or_create handles both create and update
user, created = User.objects.update_or_create(
    google_id=google_id,
    defaults={...}  # Updated fields
)
```

**Benefits**:
- Single source of truth for user data
- Automatic synchronization with Google
- Clean code

### 3. Webhook Verification Pattern

**Problem**: Need to verify webhooks are from legitimate source.

**Solution**:
```python
# HMAC-SHA512 signature verification
expected_signature = hmac.new(
    secret_key.encode(),
    request_body,
    hashlib.sha512
).hexdigest()

if not hmac.compare_digest(signature, expected_signature):
    return Response({'error': 'Invalid signature'}, status=400)
```

**Benefits**:
- Prevents webhook spoofing
- Uses cryptographic verification
- Industry standard (used by Stripe, Webhook.site, etc.)

### 4. Status Refresh Pattern

**Problem**: Transaction status can be stale if not updated via webhook.

**Solution**:
```python
# Optional refresh parameter forces API call to Paystack
if refresh or transaction.status == 'pending':
    # Call Paystack verify endpoint
    # Update status from latest data
    pass
```

**Benefits**:
- Efficient (no API call unless needed)
- Flexible (user can force refresh)
- Automatic refresh for pending transactions

### 5. Error Handling Pattern

**Problem**: Multiple error types (validation, auth, provider).

**Solution**:
```python
# Specific HTTP status codes for different errors
400  # Bad Request (validation)
401  # Unauthorized (invalid credentials)
402  # Payment Required (payment provider error)
403  # Forbidden (unauthorized access)
404  # Not Found (transaction not found)
500  # Internal Server Error (server-side issues)
```

**Benefits**:
- Clear error semantics
- Enables client-side error handling
- Follows REST best practices

## Security Considerations

### 1. OAuth Security

- **HTTPS-only**: All OAuth flows use HTTPS
- **CSRF Protection**: Django middleware handles CSRF tokens
- **State Parameter**: Google handles state validation (future enhancement)
- **Secret Storage**: Credentials in environment variables (never in code)

### 2. API Security

- **Authentication**: Session-based for payments
- **Authorization**: User-specific transaction access
- **HTTPS**: Required in production
- **Rate Limiting**: Can be added via middleware

### 3. Webhook Security

- **Signature Verification**: HMAC-SHA512 validation
- **Timestamp Validation**: Can be added for replay attack prevention
- **IP Whitelisting**: Can be configured at infrastructure level

### 4. Data Security

- **Secrets in Environment**: Never committed to git
- **Database**: SQLite for development, PostgreSQL for production
- **Backups**: Regular backups recommended
- **Encryption**: Can add field-level encryption for sensitive data

## Performance Considerations

### 1. Database Indexing

- `reference` field indexed for fast lookup
- Queries optimized for common patterns

### 2. Request Optimization

- Minimal API calls (only when necessary)
- Webhook updates reduce polling
- Transaction refresh on-demand only

### 3. Caching Opportunities

```python
# Future enhancement: Cache Google public keys
# Future enhancement: Cache Paystack merchant rates
# Future enhancement: Cache user profiles
```

### 4. Async Tasks

```python
# Future enhancement: Use Celery for:
# - Webhook retries
# - Email notifications
# - Payment reconciliation
```

## Testing Strategy

### Test Coverage

```
Models (Unit Tests)
├── User model creation and validation
├── Transaction model lifecycle
└── Model constraints and relationships

Views (Integration Tests)
├── OAuth endpoint behavior
├── Payment initiation flows
├── Webhook signature verification
└── Error handling

End-to-End Tests
├── Complete user journey
├── Payment workflow
└── Status checking
```

### Test Data

- Fixtures for consistent test data
- Factory pattern for dynamic test objects
- Mock external API calls

## Deployment Strategy

### Development
- SQLite database
- Debug mode enabled
- Local OAuth callbacks

### Staging
- PostgreSQL database
- Debug mode disabled
- Paystack test API keys
- External OAuth callbacks

### Production
- PostgreSQL with replicas
- Debug mode disabled
- Paystack live keys
- HTTPS everywhere
- Proper logging and monitoring

## Future Enhancements

### Short-term
1. Add rate limiting to prevent abuse
2. Implement transaction pagination
3. Add email notifications
4. Enhance error messages

### Medium-term
1. Add support for other payment providers
2. Implement payment refunds
3. Add transaction analytics
4. Add API documentation (Swagger/OpenAPI)

### Long-term
1. Microservices architecture for payments
2. Real-time transaction updates (WebSocket)
3. Advanced fraud detection
4. Machine learning for payment optimization

## Compliance Considerations

### PCI DSS
- Never store credit card data directly
- Rely on Paystack for payment processing
- Implement proper access controls

### GDPR
- User consent for data collection
- Right to be forgotten (cascade delete)
- Data retention policies
- Privacy policy required

### Security Headers
```
Strict-Transport-Security: max-age=31536000
Content-Security-Policy: default-src 'self'
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
```

## Technology Choices

### Django
✅ Batteries included (auth, ORM, admin)
✅ Large ecosystem
✅ Strong security features
❌ Heavier than microframeworks

### Django REST Framework
✅ Automatic serialization
✅ Built-in authentication
✅ Browsable API
✅ Comprehensive permissions

### SQLite (Development)
✅ No setup required
✅ Perfect for local development
❌ Not suitable for production

### PostgreSQL (Production)
✅ ACID compliant
✅ Advanced features (JSONB, Arrays)
✅ Better performance than SQLite
✅ Excellent for transactions

### Requests Library
✅ Simple, intuitive API
✅ Built-in session handling
✅ Timeout support
✅ SSL verification by default

## Conclusion

This architecture provides:
- **Security**: Multiple layers of verification and authentication
- **Reliability**: Idempotent operations and error handling
- **Scalability**: Database indexing and caching opportunities
- **Maintainability**: Clean separation of concerns
- **Testability**: Comprehensive test coverage
- **Documentation**: Well-documented code and external guides

The design decisions prioritize security and reliability while maintaining simplicity and readability.
