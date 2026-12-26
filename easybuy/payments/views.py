from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from orders.models import Order, Payment
from urllib.parse import quote
import hashlib
import hmac
import json


def _is_live_razorpay():
    key_id = getattr(settings, 'RAZORPAY_KEY_ID', '')
    key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '')
    return (
        bool(key_id)
        and bool(key_secret)
        and key_id != 'rzp_test_your_key_id'
        and key_secret != 'your_razorpay_secret'
    )


@login_required
def initiate_payment(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    if order.status == 'confirmed' and hasattr(order, 'payment') and order.payment.status == 'completed':
        return redirect('orders:order_confirm', order_id=order.order_id)

    amount_paise = int(order.total_amount * 100)
    razorpay_order_id = f"order_{order.order_id}_eb"
    use_real_razorpay = False

    if _is_live_razorpay():
        try:
            import requests
            resp = requests.post(
                'https://api.razorpay.com/v1/orders',
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
                json={
                    'amount': amount_paise,
                    'currency': 'INR',
                    'receipt': order.order_id,
                    'payment_capture': 1,
                },
                timeout=8,
            )
            if resp.status_code == 200:
                razorpay_order_id = resp.json().get('id', razorpay_order_id)
                use_real_razorpay = True
        except Exception:
            pass

    payment, created = Payment.objects.get_or_create(
        order=order,
        defaults={
            'method': 'upi',
            'amount': order.total_amount,
            'razorpay_order_id': razorpay_order_id,
        },
    )
    if not created:
        payment.razorpay_order_id = razorpay_order_id
        payment.amount = order.total_amount
        payment.save()

    upi_id = getattr(settings, 'UPI_ID', 'easybuy@okicici')
    merchant_name = getattr(settings, 'UPI_MERCHANT_NAME', 'EasyBuy Store')
    amount_str = f"{order.total_amount:.2f}"
    upi_uri = (
        f"upi://pay?pa={quote(upi_id)}"
        f"&pn={quote(merchant_name)}"
        f"&am={amount_str}"
        f"&cu=INR"
        f"&tn={quote(f'Order {order.order_id}')}"
        f"&tr={quote(order.order_id)}"
    )

    context = {
        'order': order,
        'payment': payment,
        'razorpay_key': settings.RAZORPAY_KEY_ID,
        'razorpay_order_id': razorpay_order_id,
        'use_real_razorpay': use_real_razorpay,
        'amount_paise': amount_paise,
        'amount_inr': order.total_amount,
        'upi_id': upi_id,
        'merchant_name': merchant_name,
        'upi_uri': upi_uri,
        'user': request.user,
    }
    return render(request, 'payments/razorpay_checkout.html', context)


@csrf_exempt
@login_required
def payment_callback(request):
    """Verify and complete Razorpay, UPI QR, Card, NetBanking, or Wallet payment."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request'}, status=400)

    try:
        data = json.loads(request.body) if request.content_type == 'application/json' else request.POST
    except Exception:
        return JsonResponse({'success': False, 'error': 'Invalid payload'}, status=400)

    order_id = data.get('order_id')
    action = data.get('action', 'complete')
    payment_method = data.get('payment_method', 'upi')
    razorpay_payment_id = data.get('razorpay_payment_id', '').strip()
    razorpay_order_id = data.get('razorpay_order_id', '').strip()
    razorpay_signature = data.get('razorpay_signature', '').strip()

    try:
        order = Order.objects.get(order_id=order_id, user=request.user)
        payment = order.payment
    except (Order.DoesNotExist, Payment.DoesNotExist):
        return JsonResponse({'success': False, 'error': 'Order not found'}, status=404)

    if action == 'fail':
        payment.status = 'failed'
        payment.save()
        return JsonResponse({'success': True, 'redirect': f'/payments/failed/{order_id}/'})

    # Verify Razorpay signature when real Razorpay checkout was used
    if razorpay_signature and _is_live_razorpay():
        msg = f"{razorpay_order_id}|{razorpay_payment_id}".encode('utf-8')
        expected = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode('utf-8'),
            msg,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, razorpay_signature):
            payment.status = 'failed'
            payment.save()
            return JsonResponse({'success': False, 'error': 'Signature verification failed'}, status=400)

    valid_methods = {choice[0] for choice in Payment.PAYMENT_METHOD_CHOICES}
    if payment_method in valid_methods:
        payment.method = payment_method

    if not razorpay_payment_id:
        razorpay_payment_id = f"pay_{payment.method}_{order.order_id}"

    payment.payment_id = razorpay_payment_id
    payment.status = 'completed'
    payment.save()

    order.status = 'confirmed'
    order.save()

    return JsonResponse({'success': True, 'redirect': f'/payments/success/{order_id}/'})


@login_required
def payment_success(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    return render(request, 'payments/payment_success.html', {'order': order})


@login_required
def payment_failed(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    return render(request, 'payments/payment_failed.html', {'order': order})
