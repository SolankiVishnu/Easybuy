from django.shortcuts import render
from products.models import Product, Category, Banner


def home(request):
    banners = Banner.objects.filter(is_active=True)[:5]
    categories = Category.objects.filter(is_active=True)[:10]
    featured_products = Product.objects.filter(is_active=True, is_featured=True).prefetch_related('images')[:12]
    flash_sale = Product.objects.filter(is_active=True, is_flash_sale=True).prefetch_related('images')[:8]
    trending = Product.objects.filter(is_active=True).order_by('-views_count').prefetch_related('images')[:12]
    new_arrivals = Product.objects.filter(is_active=True).order_by('-created_at').prefetch_related('images')[:12]

    # Recently viewed
    recently_viewed_ids = request.session.get('recently_viewed', [])
    recently_viewed = Product.objects.filter(pk__in=recently_viewed_ids, is_active=True).prefetch_related('images')[:6]

    context = {
        'banners': banners,
        'categories': categories,
        'featured_products': featured_products,
        'flash_sale': flash_sale,
        'trending': trending,
        'new_arrivals': new_arrivals,
        'recently_viewed': recently_viewed,
    }
    return render(request, 'core/home.html', context)
