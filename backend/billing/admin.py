from django.contrib import admin
from .models import BillingClient, MonthlyPaymentRequest


@admin.register(BillingClient)
class BillingClientAdmin(admin.ModelAdmin):
    list_display = ('customer_id', 'gym_name', 'location', 'monthly_price', 'updated_at')
    search_fields = ('customer_id', 'gym_name', 'location')


@admin.register(MonthlyPaymentRequest)
class MonthlyPaymentRequestAdmin(admin.ModelAdmin):
    list_display = ('client', 'billing_month', 'status', 'price', 'request_count', 'last_ping_at')
    list_filter = ('status', 'billing_month')
    search_fields = ('client__customer_id', 'client__gym_name', 'client__location')
