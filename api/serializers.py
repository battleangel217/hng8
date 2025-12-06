from rest_framework import serializers
from .models import User, Transaction


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'picture', 'google_id']
        read_only_fields = ['id']


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ['reference', 'amount', 'status', 'authorization_url', 'paid_at', 'created_at']
        read_only_fields = ['reference', 'authorization_url', 'created_at']


class PaymentInitiateSerializer(serializers.Serializer):
    amount = serializers.IntegerField(min_value=1)


class PaymentStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ['reference', 'status', 'amount', 'paid_at']
