from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from orders.models import Order, Payment
import json


@login_required
def initiate_payment(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    amount_paise = int(order.total_amount * 100)  # Convert to paise

    # Mock Razorpay order creation
    razorpay_order_id = f"order_{order.order_id}_mock"
    try:
        payment = order.payment
        payment.razorpay_order_id = razorpay_order_id
        payment.save()
    except Payment.DoesNotExist:
        Payment.objects.create(
            order=order,
            method='razorpay',
            amount=order.total_amount,
            razorpay_order_id=razorpay_order_id,
        )

    context = {
        'order': order,
        'razorpay_key': settings.RAZORPAY_KEY_ID,
        'razorpay_order_id': razorpay_order_id,
        'amount_paise': amount_paise,
        'amount_inr': order.total_amount,
        'user': request.user,
    }
    return render(request, 'payments/razorpay_checkout.html', context)


@csrf_exempt
@login_required
def payment_callback(request):
    """Mock Razorpay payment verification"""
    if request.method == 'POST':
        data = json.loads(request.body) if request.content_type == 'application/json' else request.POST
        razorpay_payment_id = data.get('razorpay_payment_id', f"pay_mock_{data.get('order_id', '')}")
        razorpay_order_id = data.get('razorpay_order_id', '')
        order_id = data.get('order_id')

        try:
            order = Order.objects.get(order_id=order_id, user=request.user)
            payment = order.payment
            payment.payment_id = razorpay_payment_id
            payment.status = 'completed'
            payment.save()
            order.status = 'confirmed'
            order.save()
            return JsonResponse({'success': True, 'redirect': f'/orders/confirm/{order_id}/'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def payment_success(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    return render(request, 'payments/payment_success.html', {'order': order})


@login_required
def payment_failed(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    return render(request, 'payments/payment_failed.html', {'order': order})
