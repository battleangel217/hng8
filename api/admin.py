from django.contrib import admin
from .models import User, Transaction


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['id', 'email', 'first_name', 'last_name', 'google_id']
    search_fields = ['email', 'google_id', 'first_name', 'last_name']
    readonly_fields = ['id', 'date_joined', 'last_login']
    fieldsets = (
        ('Personal info', {
            'fields': ('first_name', 'last_name', 'email', 'picture')
        }),
        ('Google OAuth', {
            'fields': ('google_id',)
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
            'classes': ('collapse',)
        }),
        ('Important dates', {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['reference', 'user', 'amount', 'status', 'created_at']
    search_fields = ['reference', 'user__email']
    list_filter = ['status', 'created_at']
    readonly_fields = ['reference', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Transaction Info', {
            'fields': ('reference', 'user', 'amount', 'status')
        }),
        ('Payment Details', {
            'fields': ('authorization_url', 'payment_method', 'paid_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
