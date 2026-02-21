from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from products.models import Product, ProductVariant, Coupon
from .models import Cart, CartItem
import json


def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        cart, _ = Cart.objects.get_or_create(session_key=request.session.session_key)
    return cart


def cart_detail(request):
    cart = get_or_create_cart(request)
    active_items = cart.items.filter(saved_for_later=False).select_related('product', 'variant').prefetch_related('product__images')
    saved_items = cart.items.filter(saved_for_later=True).select_related('product', 'variant').prefetch_related('product__images')

    coupon_code = request.session.get('coupon_code')
    coupon = None
    discount_amount = 0
    if coupon_code:
        try:
            coupon = Coupon.objects.get(code=coupon_code)
            if coupon.is_valid:
                subtotal = sum(item.total_price for item in active_items)
                if coupon.discount_type == 'percent':
                    discount_amount = (subtotal * coupon.discount_value) / 100
                    if coupon.max_discount:
                        discount_amount = min(discount_amount, coupon.max_discount)
                else:
                    discount_amount = min(coupon.discount_value, subtotal)
            else:
                del request.session['coupon_code']
                coupon = None
        except Coupon.DoesNotExist:
            del request.session['coupon_code']

    subtotal = sum(item.total_price for item in active_items)
    shipping = 0 if subtotal >= 499 else 49
    total = subtotal + shipping - discount_amount

    context = {
        'cart': cart,
        'active_items': active_items,
        'saved_items': saved_items,
        'coupon': coupon,
        'discount_amount': discount_amount,
        'subtotal': subtotal,
        'shipping': shipping,
        'total': total,
    }
    return render(request, 'cart/cart.html', context)


@require_POST
def add_to_cart(request):
    data = json.loads(request.body) if request.content_type == 'application/json' else request.POST
    product_id = data.get('product_id')
    quantity = int(data.get('quantity', 1))
    variant_id = data.get('variant_id')

    product = get_object_or_404(Product, pk=product_id, is_active=True)
    variant = None
    if variant_id:
        variant = get_object_or_404(ProductVariant, pk=variant_id, product=product)

    cart = get_or_create_cart(request)
    item, created = CartItem.objects.get_or_create(
        cart=cart, product=product, variant=variant,
        defaults={'quantity': quantity, 'saved_for_later': False}
    )
    if not created:
        item.quantity = min(item.quantity + quantity, product.stock)
        item.saved_for_later = False
        item.save()

    return JsonResponse({
        'success': True,
        'cart_count': cart.total_items,
        'message': f'"{product.name}" added to cart!',
    })


@require_POST
def update_cart(request):
    item_id = request.POST.get('item_id')
    action = request.POST.get('action')
    item = get_object_or_404(CartItem, pk=item_id, cart=get_or_create_cart(request))

    if action == 'increase':
        if item.quantity < item.product.stock:
            item.quantity += 1
            item.save()
    elif action == 'decrease':
        if item.quantity > 1:
            item.quantity -= 1
            item.save()
        else:
            item.delete()
            return JsonResponse({'success': True, 'removed': True, 'cart_count': get_or_create_cart(request).total_items})
    elif action == 'remove':
        item.delete()
        return JsonResponse({'success': True, 'removed': True, 'cart_count': get_or_create_cart(request).total_items})
    elif action == 'save_later':
        item.saved_for_later = True
        item.save()
        return JsonResponse({'success': True, 'saved': True})
    elif action == 'move_to_cart':
        item.saved_for_later = False
        item.save()

    cart = get_or_create_cart(request)
    subtotal = sum(i.total_price for i in cart.items.filter(saved_for_later=False))
    return JsonResponse({
        'success': True,
        'quantity': item.quantity if CartItem.objects.filter(pk=item_id).exists() else 0,
        'item_total': str(item.total_price) if CartItem.objects.filter(pk=item_id).exists() else '0',
        'subtotal': str(subtotal),
        'cart_count': cart.total_items,
    })


@require_POST
def apply_coupon(request):
    code = request.POST.get('code', '').strip().upper()
    cart = get_or_create_cart(request)
    active_items = cart.items.filter(saved_for_later=False)
    subtotal = sum(item.total_price for item in active_items)

    try:
        coupon = Coupon.objects.get(code=code)
        if not coupon.is_valid:
            return JsonResponse({'success': False, 'message': 'Coupon expired or invalid.'})
        if subtotal < coupon.min_order_amount:
            return JsonResponse({'success': False, 'message': f'Min order ₹{coupon.min_order_amount} required.'})

        request.session['coupon_code'] = code
        if coupon.discount_type == 'percent':
            discount = (subtotal * coupon.discount_value) / 100
            if coupon.max_discount:
                discount = min(discount, coupon.max_discount)
        else:
            discount = min(coupon.discount_value, subtotal)

        return JsonResponse({
            'success': True,
            'message': f'Coupon applied! You save ₹{discount:.2f}',
            'discount': str(round(discount, 2)),
        })
    except Coupon.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Invalid coupon code.'})
