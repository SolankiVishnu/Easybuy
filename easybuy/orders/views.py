from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta
from cart.models import Cart, CartItem
from cart.views import get_or_create_cart
from products.models import Coupon
from .models import Order, OrderItem, Address, Payment


@login_required
def checkout(request):
    cart = get_or_create_cart(request)
    active_items = cart.items.filter(saved_for_later=False).select_related('product').prefetch_related('product__images')

    if not active_items.exists():
        messages.warning(request, 'Your cart is empty.')
        return redirect('cart:cart')

    addresses = request.user.addresses.all()
    coupon_code = request.session.get('coupon_code')
    coupon = None
    discount_amount = 0
    subtotal = sum(item.total_price for item in active_items)

    if coupon_code:
        try:
            coupon = Coupon.objects.get(code=coupon_code)
            if coupon.is_valid:
                if coupon.discount_type == 'percent':
                    discount_amount = (subtotal * coupon.discount_value) / 100
                    if coupon.max_discount:
                        discount_amount = min(discount_amount, coupon.max_discount)
                else:
                    discount_amount = min(coupon.discount_value, subtotal)
        except Coupon.DoesNotExist:
            pass

    shipping = 0 if subtotal >= 499 else 49
    total = subtotal + shipping - discount_amount

    context = {
        'cart': cart,
        'active_items': active_items,
        'addresses': addresses,
        'subtotal': subtotal,
        'shipping': shipping,
        'discount_amount': discount_amount,
        'coupon': coupon,
        'total': total,
        'razorpay_key': settings.RAZORPAY_KEY_ID,
        'upi_id': settings.UPI_ID,
    }
    return render(request, 'orders/checkout.html', context)


@login_required
def place_order(request):
    if request.method != 'POST':
        return redirect('orders:checkout')

    cart = get_or_create_cart(request)
    active_items = cart.items.filter(saved_for_later=False)

    if not active_items.exists():
        messages.error(request, 'Cart is empty.')
        return redirect('cart:cart')

    address_id = request.POST.get('address_id')
    payment_method = request.POST.get('payment_method', 'razorpay')

    if not address_id:
        messages.error(request, 'Please select a delivery address.')
        return redirect('orders:checkout')

    address = get_object_or_404(Address, pk=address_id, user=request.user)
    coupon_code = request.session.get('coupon_code', '')
    subtotal = sum(item.total_price for item in active_items)
    shipping = 0 if subtotal >= 499 else 49
    discount_amount = 0

    if coupon_code:
        try:
            coupon = Coupon.objects.get(code=coupon_code)
            if coupon.is_valid:
                if coupon.discount_type == 'percent':
                    discount_amount = (subtotal * coupon.discount_value) / 100
                    if coupon.max_discount:
                        discount_amount = min(discount_amount, coupon.max_discount)
                else:
                    discount_amount = min(coupon.discount_value, subtotal)
                coupon.used_count += 1
                coupon.save()
        except Coupon.DoesNotExist:
            pass

    total = subtotal + shipping - discount_amount

    order = Order.objects.create(
        user=request.user,
        shipping_address=address,
        subtotal=subtotal,
        shipping_charge=shipping,
        discount_amount=discount_amount,
        total_amount=total,
        coupon_code=coupon_code,
        estimated_delivery=timezone.now().date() + timedelta(days=5),
    )

    for item in active_items:
        img = item.product.primary_image
        OrderItem.objects.create(
            order=order,
            product=item.product,
            variant=item.variant,
            product_name=item.product.name,
            product_image=img.image.url if img else '',
            unit_price=item.unit_price,
            quantity=item.quantity,
        )
        # Reduce stock
        item.product.stock = max(0, item.product.stock - item.quantity)
        item.product.save()

    # Create Payment record
    payment_status = 'completed' if payment_method == 'cod' else 'pending'
    order_status = 'confirmed' if payment_method == 'cod' else 'pending'
    order.status = order_status
    order.save()

    Payment.objects.create(
        order=order,
        method=payment_method,
        amount=total,
        status=payment_status,
    )

    # Clear cart
    active_items.delete()
    if coupon_code:
        del request.session['coupon_code']

    if payment_method == 'cod':
        return redirect('orders:order_confirm', order_id=order.order_id)
    return redirect('payments:initiate', order_id=order.order_id)


@login_required
def order_confirm(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    return render(request, 'orders/order_confirm.html', {'order': order})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items')
    return render(request, 'orders/order_list.html', {'orders': orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    return render(request, 'orders/order_detail.html', {'order': order})


@login_required
def add_address(request):
    if request.method == 'POST':
        Address.objects.create(
            user=request.user,
            full_name=request.POST.get('full_name'),
            phone=request.POST.get('phone'),
            address_line1=request.POST.get('address_line1'),
            address_line2=request.POST.get('address_line2', ''),
            city=request.POST.get('city'),
            state=request.POST.get('state'),
            pincode=request.POST.get('pincode'),
            address_type=request.POST.get('address_type', 'home'),
            is_default=request.POST.get('is_default') == 'on',
        )
        messages.success(request, 'Address added successfully!')
        next_url = request.POST.get('next', 'orders:checkout')
        return redirect(next_url)
    return render(request, 'orders/add_address.html')


@login_required
def cancel_order(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    if order.status in ('pending', 'confirmed'):
        order.status = 'cancelled'
        order.save()
        # Restore stock
        for item in order.items.all():
            if item.product:
                item.product.stock += item.quantity
                item.product.save()
        messages.success(request, f'Order #{order_id} cancelled.')
    else:
        messages.error(request, 'This order cannot be cancelled.')
    return redirect('orders:order_detail', order_id=order_id)
