from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    """
    Custom User model to store additional OAuth information.
    """
    google_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    picture = models.URLField(null=True, blank=True)
    
    class Meta:
        db_table = 'users'
    
    def __str__(self):
        return self.email


class Transaction(models.Model):
    """
    Model to store payment transactions from Paystack.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    reference = models.CharField(max_length=255, unique=True, db_index=True)
    amount = models.IntegerField()  # Amount in kobo
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    authorization_url = models.URLField(null=True, blank=True)
    payment_method = models.CharField(max_length=50, null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'transactions'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.reference} - {self.status}"
