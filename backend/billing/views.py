import json
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import BillingClient, MonthlyPaymentRequest


def _parse_json(request):
    try:
        return json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return {}


def _to_decimal(val, default=Decimal('0.00')):
    try:
        return Decimal(str(val))
    except (InvalidOperation, TypeError, ValueError):
        return default


def _serialize_request(req):
    return {
        'id': req.id,
        'customerId': req.client.customer_id,
        'gymName': req.client.gym_name,
        'location': req.client.location,
        'address': req.client.address,
        'phone': req.client.phone,
        'price': float(req.price),
        'clientMonthlyPrice': float(req.client.monthly_price),
        'billingMonth': req.billing_month,
        'status': req.status,
        'requestCount': req.request_count,
        'lastPingAt': req.last_ping_at.isoformat() if req.last_ping_at else None,
        'approvedAt': req.approved_at.isoformat() if req.approved_at else None,
        'notes': req.notes,
        'createdAt': req.created_at.isoformat(),
    }


@csrf_exempt
@require_http_methods(['POST'])
def verify_monthly_billing(request):
    """
    Public endpoint hit by every white-labeled Gym desktop/server installation
    on startup, monthly cycle change, and periodic background checks.
    """
    data = _parse_json(request)
    customer_id = str(
        data.get('customerId') or request.headers.get('X-Customer-Id') or ''
    ).strip()
    gym_name = str(data.get('gymName') or data.get('appName') or customer_id).strip()
    location = str(data.get('location') or '').strip()
    address = str(data.get('address') or '').strip()
    phone = str(data.get('phone') or '').strip()
    incoming_price = _to_decimal(data.get('price'), Decimal('0.00'))
    billing_month = str(data.get('billingMonth') or '').strip()

    if not billing_month:
        now = timezone.localtime()
        billing_month = f"{now.year}-{now.month:02d}"

    if not customer_id:
        return JsonResponse(
            {'paid': False, 'error': 'customerId is required'},
            status=400,
        )

    with transaction.atomic():
        client, created = BillingClient.objects.get_or_create(
            customer_id=customer_id,
            defaults={
                'gym_name': gym_name or customer_id,
                'location': location,
                'address': address,
                'phone': phone,
                'monthly_price': incoming_price,
            },
        )

        changed_fields = []
        if not created:
            if gym_name and client.gym_name != gym_name:
                client.gym_name = gym_name
                changed_fields.append('gym_name')
            if location and client.location != location:
                client.location = location
                changed_fields.append('location')
            if address and client.address != address:
                client.address = address
                changed_fields.append('address')
            if phone and client.phone != phone:
                client.phone = phone
                changed_fields.append('phone')
            if client.monthly_price == Decimal('0.00') and incoming_price > Decimal('0.00'):
                client.monthly_price = incoming_price
                changed_fields.append('monthly_price')
            if changed_fields:
                client.save(update_fields=changed_fields + ['updated_at'])

        effective_price = client.monthly_price if client.monthly_price > 0 else incoming_price
        pay_req, req_created = MonthlyPaymentRequest.objects.get_or_create(
            client=client,
            billing_month=billing_month,
            defaults={
                'status': MonthlyPaymentRequest.STATUS_PENDING,
                'price': effective_price,
                'request_count': 1,
                'last_ping_at': timezone.now(),
            },
        )

        if not req_created:
            pay_req.request_count += 1
            pay_req.last_ping_at = timezone.now()
            if pay_req.price == Decimal('0.00') and effective_price > Decimal('0.00'):
                pay_req.price = effective_price
            pay_req.save(update_fields=['request_count', 'last_ping_at', 'price', 'updated_at'])

    if pay_req.status == MonthlyPaymentRequest.STATUS_APPROVED:
        return JsonResponse({
            'paid': True,
            'approved': True,
            'status': 'PAID',
            'customerId': client.customer_id,
            'billingMonth': billing_month,
            'price': float(pay_req.price),
        })

    if pay_req.status == MonthlyPaymentRequest.STATUS_REJECTED:
        msg = 'Your monthly service access has been paused. Please contact Octoide Solutions.'
    else:
        msg = f'Your monthly service payment for {billing_month} is pending approval. Please contact Octoide Solutions.'

    return JsonResponse({
        'paid': False,
        'approved': False,
        'status': pay_req.status,
        'customerId': client.customer_id,
        'billingMonth': billing_month,
        'price': float(pay_req.price),
        'message': msg,
    })


@require_http_methods(['GET'])
def list_requests(request):
    month = str(request.GET.get('month') or '').strip()
    status_filter = str(request.GET.get('status') or 'ALL').strip().upper()
    search = str(request.GET.get('search') or '').strip()

    qs = MonthlyPaymentRequest.objects.select_related('client').all()
    if month and month != 'ALL':
        qs = qs.filter(billing_month=month)
    if status_filter and status_filter != 'ALL':
        qs = qs.filter(status=status_filter)
    if search:
        qs = qs.filter(
            Q(client__customer_id__icontains=search) |
            Q(client__gym_name__icontains=search) |
            Q(client__location__icontains=search)
        )

    # Summary computed for selected month (or all if month == ALL/empty)
    summary_qs = MonthlyPaymentRequest.objects.all()
    if month and month != 'ALL':
        summary_qs = summary_qs.filter(billing_month=month)

    pending_count = summary_qs.filter(status=MonthlyPaymentRequest.STATUS_PENDING).count()
    approved_qs = summary_qs.filter(status=MonthlyPaymentRequest.STATUS_APPROVED)
    approved_count = approved_qs.count()
    rejected_count = summary_qs.filter(status=MonthlyPaymentRequest.STATUS_REJECTED).count()

    collected_revenue = sum((float(r.price) for r in approved_qs), 0.0)
    pending_revenue = sum(
        (float(r.price) for r in summary_qs.filter(status=MonthlyPaymentRequest.STATUS_PENDING)),
        0.0,
    )

    available_months = list(
        MonthlyPaymentRequest.objects.values_list('billing_month', flat=True)
        .distinct()
        .order_by('-billing_month')
    )

    return JsonResponse({
        'requests': [_serialize_request(r) for r in qs],
        'summary': {
            'totalClients': BillingClient.objects.count(),
            'pendingCount': pending_count,
            'approvedCount': approved_count,
            'rejectedCount': rejected_count,
            'collectedRevenue': collected_revenue,
            'pendingRevenue': pending_revenue,
            'availableMonths': available_months,
        },
    })


@csrf_exempt
@require_http_methods(['POST'])
def update_request_status(request, pk, action):
    try:
        pay_req = MonthlyPaymentRequest.objects.select_related('client').get(pk=pk)
    except MonthlyPaymentRequest.DoesNotExist:
        return JsonResponse({'error': 'Request not found'}, status=404)

    data = _parse_json(request)
    if action == 'approve':
        pay_req.status = MonthlyPaymentRequest.STATUS_APPROVED
        pay_req.approved_at = timezone.now()
    elif action == 'reject':
        pay_req.status = MonthlyPaymentRequest.STATUS_REJECTED
        pay_req.approved_at = None
    elif action == 'pending':
        pay_req.status = MonthlyPaymentRequest.STATUS_PENDING
        pay_req.approved_at = None
    else:
        return JsonResponse({'error': 'Invalid action'}, status=400)

    if 'notes' in data:
        pay_req.notes = str(data.get('notes') or '')[:255]

    pay_req.save()
    return JsonResponse({'success': True, 'request': _serialize_request(pay_req)})


@csrf_exempt
@require_http_methods(['PATCH', 'PUT'])
def update_client(request, customer_id):
    try:
        client = BillingClient.objects.get(customer_id=customer_id)
    except BillingClient.DoesNotExist:
        return JsonResponse({'error': 'Client not found'}, status=404)

    data = _parse_json(request)
    if 'gymName' in data and str(data['gymName']).strip():
        client.gym_name = str(data['gymName']).strip()
    if 'location' in data:
        client.location = str(data['location'] or '').strip()
    if 'price' in data:
        new_price = _to_decimal(data['price'], client.monthly_price)
        client.monthly_price = new_price
        # Also update any PENDING requests for this client
        MonthlyPaymentRequest.objects.filter(
            client=client,
            status=MonthlyPaymentRequest.STATUS_PENDING,
        ).update(price=new_price)

    client.save()
    return JsonResponse({
        'success': True,
        'client': {
            'customerId': client.customer_id,
            'gymName': client.gym_name,
            'location': client.location,
            'price': float(client.monthly_price),
        },
    })
