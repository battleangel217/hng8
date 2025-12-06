from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    # Google OAuth endpoints
    path('auth/google/', views.google_auth_start, name='google_auth_start'),
    path('auth/google/callback/', views.google_auth_callback, name='google_auth_callback'),
    
    # Paystack payment endpoints
    path('payments/paystack/initiate/', views.initiate_payment, name='initiate_payment'),
    path('payments/<str:reference>/status/', views.payment_status, name='payment_status'),
    path('payments/paystack/webhook/', views.paystack_webhook, name='paystack_webhook'),
]
