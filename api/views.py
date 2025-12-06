import os
import json
import hmac
import hashlib
import requests
from urllib.parse import urlencode
from datetime import datetime

from django.conf import settings
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError

from .models import User, Transaction
from .serializers import (
    UserSerializer, 
    TransactionSerializer,
    PaymentInitiateSerializer,
    PaymentStatusSerializer
)


# ==================== Google OAuth Views ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def google_auth_start(request):
    """
    Initiate Google OAuth flow.
    Returns the Google authorization URL.
    """
    try:
        client_id = settings.GOOGLE_OAUTH_CLIENT_ID
        redirect_uri = settings.GOOGLE_OAUTH_REDIRECT_URI
        scope = 'openid email profile'
        
        google_auth_url = (
            f"https://accounts.google.com/o/oauth2/v2/auth?"
            f"client_id={client_id}&"
            f"redirect_uri={redirect_uri}&"
            f"response_type=code&"
            f"scope={scope}&"
            f"access_type=offline"
        )
        
        return Response(
            {'google_auth_url': google_auth_url},
            status=status.HTTP_200_OK
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def google_auth_callback(request):
    """
    Handle Google OAuth callback.
    Exchange authorization code for user info and create/update user.
    """
    code = request.query_params.get('code')
    
    if not code:
        return Response(
            {'error': 'Authorization code is missing'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Exchange code for access token
        token_url = 'https://oauth2.googleapis.com/token'
        token_data = {
            'code': code,
            'client_id': settings.GOOGLE_OAUTH_CLIENT_ID,
            'client_secret': settings.GOOGLE_OAUTH_CLIENT_SECRET,
            'redirect_uri': settings.GOOGLE_OAUTH_REDIRECT_URI,
            'grant_type': 'authorization_code'
        }
        
        token_response = requests.post(token_url, data=token_data, timeout=10)
        
        if token_response.status_code != 200:
            return Response(
                {'error': 'Failed to exchange code for token'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        token_json = token_response.json()
        access_token = token_json.get('access_token')
        
        # Fetch user info from Google
        userinfo_url = 'https://openidconnect.googleapis.com/v1/userinfo'
        userinfo_response = requests.get(
            userinfo_url,
            headers={'Authorization': f'Bearer {access_token}'},
            timeout=10
        )
        
        if userinfo_response.status_code != 200:
            return Response(
                {'error': 'Failed to fetch user info from Google'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        userinfo = userinfo_response.json()
        
        # Extract user information
        google_id = userinfo.get('sub')
        email = userinfo.get('email')
        first_name = userinfo.get('given_name', '')
        last_name = userinfo.get('family_name', '')
        picture = userinfo.get('picture')
        
        # Create or update user
        user, created = User.objects.update_or_create(
            google_id=google_id,
            defaults={
                'email': email,
                'first_name': first_name,
                'last_name': last_name,
                'picture': picture,
                'username': email.split('@')[0] if email else f'user_{google_id}'
            }
        )
        
        serializer = UserSerializer(user)
        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )
    
    except requests.exceptions.RequestException as e:
        return Response(
            {'error': f'Request failed: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    except Exception as e:
        return Response(
            {'error': f'An error occurred: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ==================== Paystack Payment Views ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def initiate_payment(request):
    """
    Initiate a Paystack payment transaction.
    Requires: amount (in kobo)
    """
    serializer = PaymentInitiateSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    
    amount = serializer.validated_data['amount']
    user = request.user
    
    try:
        # Call Paystack Initialize Transaction API
        paystack_url = 'https://api.paystack.co/transaction/initialize'
        headers = {
            'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'email': user.email,
            'amount': amount,
            'metadata': {
                'user_id': user.id,
                'user_email': user.email
            }
        }
        
        response = requests.post(
            paystack_url,
            json=payload,
            headers=headers,
            timeout=10
        )
        
        if response.status_code != 200:
            return Response(
                {'error': 'Failed to initialize payment with Paystack'},
                status=status.HTTP_402_PAYMENT_REQUIRED
            )
        
        response_data = response.json()
        
        if not response_data.get('status'):
            return Response(
                {'error': response_data.get('message', 'Payment initialization failed')},
                status=status.HTTP_402_PAYMENT_REQUIRED
            )
        
        data = response_data.get('data', {})
        reference = data.get('reference')
        authorization_url = data.get('authorization_url')
        
        # Check if transaction already exists (idempotency)
        existing_transaction = Transaction.objects.filter(reference=reference).first()
        
        if existing_transaction:
            # Return existing transaction only if user matches
            if existing_transaction.user != user:
                return Response(
                    {'error': 'Unauthorized access to transaction'},
                    status=status.HTTP_403_FORBIDDEN
                )
            transaction = existing_transaction
        else:
            # Create new transaction
            transaction = Transaction.objects.create(
                user=user,
                reference=reference,
                amount=amount,
                authorization_url=authorization_url,
                status='pending'
            )
        
        return Response(
            {
                'reference': reference,
                'authorization_url': authorization_url,
                'amount': amount
            },
            status=status.HTTP_201_CREATED
        )
    
    except requests.exceptions.RequestException as e:
        return Response(
            {'error': f'Request to Paystack failed: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    except Exception as e:
        return Response(
            {'error': f'An error occurred: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def payment_status(request, reference):
    """
    Get the status of a payment transaction.
    Optionally refresh status from Paystack with refresh=true query param.
    """
    refresh = request.query_params.get('refresh', 'false').lower() == 'true'
    
    try:
        transaction = Transaction.objects.get(reference=reference)
        
        # Check if user is authorized to view this transaction
        if transaction.user != request.user:
            return Response(
                {'error': 'Unauthorized access to transaction'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Refresh from Paystack if requested or status is pending
        if refresh or transaction.status == 'pending':
            paystack_url = f'https://api.paystack.co/transaction/verify/{reference}'
            headers = {
                'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}'
            }
            
            response = requests.get(
                paystack_url,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                response_data = response.json()
                
                if response_data.get('status'):
                    data = response_data.get('data', {})
                    paystack_status = data.get('status')
                    
                    # Map Paystack status to our status
                    status_map = {
                        'success': 'success',
                        'failed': 'failed',
                        'abandoned': 'cancelled',
                        'pending': 'pending'
                    }
                    
                    new_status = status_map.get(paystack_status, 'pending')
                    
                    # Update transaction if status changed
                    if new_status != transaction.status:
                        transaction.status = new_status
                        if new_status == 'success':
                            transaction.paid_at = timezone.now()
                        transaction.save()
        
        serializer = PaymentStatusSerializer(transaction)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    except Transaction.DoesNotExist:
        return Response(
            {'error': 'Transaction not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except requests.exceptions.RequestException as e:
        # Return current status from DB even if Paystack request fails
        try:
            transaction = Transaction.objects.get(reference=reference)
            if transaction.user == request.user:
                serializer = PaymentStatusSerializer(transaction)
                return Response(serializer.data, status=status.HTTP_200_OK)
        except:
            pass
        
        return Response(
            {'error': f'Failed to verify payment status: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    except Exception as e:
        return Response(
            {'error': f'An error occurred: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def paystack_webhook(request):
    """
    Handle Paystack webhook events.
    Verifies the signature and updates transaction status.
    """
    # Get the signature from headers
    signature = request.META.get('HTTP_X_PAYSTACK_SIGNATURE')
    
    if not signature:
        return Response(
            {'error': 'Signature header missing'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Get the raw request body
        body = request.body
        
        # Verify signature
        expected_signature = hmac.new(
            settings.PAYSTACK_SECRET_KEY.encode(),
            body,
            hashlib.sha512
        ).hexdigest()
        
        if not hmac.compare_digest(signature, expected_signature):
            return Response(
                {'error': 'Invalid signature'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Parse the JSON payload
        payload = json.loads(body)
        event = payload.get('event')
        data = payload.get('data', {})
        
        # Handle charge.success event
        if event == 'charge.success':
            reference = data.get('reference')
            paystack_status = data.get('status')
            
            try:
                transaction = Transaction.objects.get(reference=reference)
                
                # Update transaction status
                if paystack_status == 'success':
                    transaction.status = 'success'
                    transaction.paid_at = timezone.now()
                    transaction.payment_method = data.get('authorization', {}).get('payment_type')
                    transaction.save()
            
            except Transaction.DoesNotExist:
                # Log this but don't fail - Paystack expects 200 OK
                pass
        
        # Return 200 OK to acknowledge receipt
        return Response(
            {'status': True},
            status=status.HTTP_200_OK
        )
    
    except json.JSONDecodeError:
        return Response(
            {'error': 'Invalid JSON payload'},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        return Response(
            {'error': f'An error occurred: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
