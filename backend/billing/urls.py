from django.urls import path
from . import views

urlpatterns = [
    path('billing/verify', views.verify_monthly_billing, name='verify_monthly_billing'),
    path('admin/requests', views.list_requests, name='list_requests'),
    path('admin/requests/<int:pk>/approve', views.update_request_status, {'action': 'approve'}, name='approve_request'),
    path('admin/requests/<int:pk>/reject', views.update_request_status, {'action': 'reject'}, name='reject_request'),
    path('admin/requests/<int:pk>/pending', views.update_request_status, {'action': 'pending'}, name='pending_request'),
    path('admin/clients/<str:customer_id>', views.update_client, name='update_client'),
]
