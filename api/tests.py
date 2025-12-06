import json
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from .models import Transaction

User = get_user_model()


class GoogleOAuthTestCase(APITestCase):
    """Test Google OAuth endpoints"""
    
    def setUp(self):
        self.client = APIClient()
    
    def test_get_google_auth_url(self):
        """Test getting Google authorization URL"""
        response = self.client.get('/auth/google/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('google_auth_url', response.data)
        self.assertIn('accounts.google.com', response.data['google_auth_url'])
    
    def test_google_callback_missing_code(self):
        """Test Google callback without authorization code"""
        response = self.client.get('/auth/google/callback/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)


class PaymentInitiationTestCase(APITestCase):
    """Test Paystack payment endpoints"""
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_initiate_payment_unauthenticated(self):
        """Test payment initiation without authentication"""
        response = self.client.post(
            '/payments/paystack/initiate/',
            {'amount': 5000},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_initiate_payment_invalid_amount(self):
        """Test payment initiation with invalid amount"""
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            '/payments/paystack/initiate/',
            {'amount': -100},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_initiate_payment_missing_amount(self):
        """Test payment initiation without amount"""
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            '/payments/paystack/initiate/',
            {},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_payment_status_unauthenticated(self):
        """Test checking payment status without authentication"""
        response = self.client.get('/payments/test_ref/status/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_payment_status_not_found(self):
        """Test checking status of non-existent transaction"""
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/payments/nonexistent_ref/status/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class WebhookTestCase(APITestCase):
    """Test Paystack webhook handling"""
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        # Create a test transaction
        self.transaction = Transaction.objects.create(
            user=self.user,
            reference='test_ref_123',
            amount=5000,
            status='pending'
        )
    
    def test_webhook_missing_signature(self):
        """Test webhook without signature header"""
        payload = {
            'event': 'charge.success',
            'data': {'reference': 'test_ref_123', 'status': 'success'}
        }
        response = self.client.post(
            '/payments/paystack/webhook/',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_webhook_invalid_json(self):
        """Test webhook with invalid JSON"""
        response = self.client.post(
            '/payments/paystack/webhook/',
            data='invalid json',
            content_type='application/json',
            HTTP_X_PAYSTACK_SIGNATURE='invalid_sig'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class UserModelTestCase(TestCase):
    """Test User model"""
    
    def test_create_user(self):
        """Test creating a user"""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            google_id='123456789',
            picture='https://example.com/pic.jpg'
        )
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.google_id, '123456789')
        self.assertEqual(user.picture, 'https://example.com/pic.jpg')
    
    def test_user_str_representation(self):
        """Test user string representation"""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.assertEqual(str(user), 'test@example.com')


class TransactionModelTestCase(TestCase):
    """Test Transaction model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_create_transaction(self):
        """Test creating a transaction"""
        transaction = Transaction.objects.create(
            user=self.user,
            reference='tnx_123456',
            amount=5000,
            status='pending'
        )
        self.assertEqual(transaction.reference, 'tnx_123456')
        self.assertEqual(transaction.amount, 5000)
        self.assertEqual(transaction.status, 'pending')
        self.assertEqual(transaction.user, self.user)
    
    def test_transaction_status_choices(self):
        """Test that transaction status is limited to allowed choices"""
        with self.assertRaises(ValueError):
            transaction = Transaction(
                user=self.user,
                reference='tnx_123456',
                amount=5000,
                status='invalid_status'
            )
            transaction.full_clean()
    
    def test_transaction_unique_reference(self):
        """Test that transaction reference must be unique"""
        Transaction.objects.create(
            user=self.user,
            reference='tnx_123456',
            amount=5000,
            status='pending'
        )
        with self.assertRaises(Exception):  # IntegrityError
            Transaction.objects.create(
                user=self.user,
                reference='tnx_123456',
                amount=5000,
                status='pending'
            )
    
    def test_transaction_ordering(self):
        """Test that transactions are ordered by created_at descending"""
        t1 = Transaction.objects.create(
            user=self.user,
            reference='tnx_001',
            amount=5000,
            status='pending'
        )
        t2 = Transaction.objects.create(
            user=self.user,
            reference='tnx_002',
            amount=6000,
            status='pending'
        )
        transactions = list(Transaction.objects.all())
        self.assertEqual(transactions[0].reference, 'tnx_002')
        self.assertEqual(transactions[1].reference, 'tnx_001')


class EndToEndTestCase(APITestCase):
    """End-to-end integration tests"""
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_get_auth_url_flow(self):
        """Test complete Google auth URL retrieval"""
        response = self.client.get('/auth/google/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        
        self.assertIn('google_auth_url', data)
        self.assertIn('client_id=', data['google_auth_url'])
        self.assertIn('redirect_uri=', data['google_auth_url'])
        self.assertIn('response_type=code', data['google_auth_url'])
        self.assertIn('scope=', data['google_auth_url'])
