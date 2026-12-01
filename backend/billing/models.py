from django.db import models


class BillingClient(models.Model):
    customer_id = models.CharField(max_length=120, unique=True, db_index=True)
    gym_name = models.CharField(max_length=200)
    location = models.CharField(max_length=255, blank=True, default='')
    address = models.TextField(blank=True, default='')
    phone = models.CharField(max_length=50, blank=True, default='')
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['gym_name', 'customer_id']

    def __str__(self):
        return f"{self.gym_name} ({self.customer_id})"


class MonthlyPaymentRequest(models.Model):
    STATUS_PENDING = 'PENDING'
    STATUS_APPROVED = 'APPROVED'
    STATUS_REJECTED = 'REJECTED'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    client = models.ForeignKey(
        BillingClient,
        on_delete=models.CASCADE,
        related_name='payment_requests',
    )
    billing_month = models.CharField(max_length=7, db_index=True)  # YYYY-MM
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    request_count = models.PositiveIntegerField(default=0)
    last_ping_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('client', 'billing_month')
        ordering = ['-billing_month', '-last_ping_at', '-created_at']

    def __str__(self):
        return f"{self.client.customer_id} | {self.billing_month} | {self.status}"
