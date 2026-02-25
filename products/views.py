from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Q, Avg, Count
from django.core.paginator import Paginator
from django.contrib import messages
from django.conf import settings
from .models import Product, Category, SubCategory, Review, Wishlist, Banner
from cart.models import Cart, CartItem


def product_list(request):
    products = Product.objects.filter(is_active=True).prefetch_related('images')
    category_slug = request.GET.get('category')
    subcategory_slug = request.GET.get('subcategory')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    sort_by = request.GET.get('sort', 'newest')
    min_rating = request.GET.get('rating')
    brand = request.GET.get('brand')
    current_category = None
    current_subcategory = None

    if category_slug:
        current_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=current_category)

    if subcategory_slug:
        current_subcategory = get_object_or_404(SubCategory, slug=subcategory_slug)
        products = products.filter(subcategory=current_subcategory)

    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)
    if brand:
        products = products.filter(brand__icontains=brand)

    sort_map = {
        'price_low': 'discount_price',
        'price_high': '-discount_price',
        'newest': '-created_at',
        'popular': '-views_count',
        'rating': '-avg_rating_val',
    }
    if sort_by == 'rating':
        products = products.annotate(avg_rating_val=Avg('reviews__rating')).order_by('-avg_rating_val')
    else:
        products = products.order_by(sort_map.get(sort_by, '-created_at'))

    categories = Category.objects.filter(is_active=True)
    brands = Product.objects.filter(is_active=True).values_list('brand', flat=True).distinct().exclude(brand='')

    paginator = Paginator(products, settings.PRODUCTS_PER_PAGE)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'products': page_obj,
        'categories': categories,
        'current_category': current_category,
        'current_subcategory': current_subcategory,
        'sort_by': sort_by,
        'brands': brands,
        'min_price': min_price,
        'max_price': max_price,
        'total_count': paginator.count,
    }
    return render(request, 'products/product_list.html', context)


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    # Increment view count
    Product.objects.filter(pk=product.pk).update(views_count=product.views_count + 1)

    reviews = product.reviews.select_related('user').all()
    related_products = Product.objects.filter(
        category=product.category, is_active=True
    ).exclude(pk=product.pk)[:8]

    # Recently viewed
    recently_viewed_ids = request.session.get('recently_viewed', [])
    if product.pk not in recently_viewed_ids:
        recently_viewed_ids.insert(0, product.pk)
        request.session['recently_viewed'] = recently_viewed_ids[:10]
    recently_viewed = Product.objects.filter(
        pk__in=recently_viewed_ids, is_active=True
    ).exclude(pk=product.pk)[:6]

    in_wishlist = False
    user_review = None
    if request.user.is_authenticated:
        in_wishlist = Wishlist.objects.filter(user=request.user, product=product).exists()
        user_review = reviews.filter(user=request.user).first()

    # Rating distribution
    rating_dist = {i: reviews.filter(rating=i).count() for i in range(5, 0, -1)}

    context = {
        'product': product,
        'reviews': reviews,
        'related_products': related_products,
        'recently_viewed': recently_viewed,
        'in_wishlist': in_wishlist,
        'user_review': user_review,
        'rating_dist': rating_dist,
    }
    return render(request, 'products/product_detail.html', context)


def search_products(request):
    query = request.GET.get('q', '').strip()
    products = Product.objects.filter(is_active=True)
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(brand__icontains=query) |
            Q(category__name__icontains=query)
        )
    paginator = Paginator(products, settings.PRODUCTS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'products/search_results.html', {
        'products': page_obj,
        'query': query,
        'total_count': paginator.count,
    })


def live_search(request):
    """AJAX live search suggestions"""
    query = request.GET.get('q', '').strip()
    results = []
    if len(query) >= 2:
        products = Product.objects.filter(
            Q(name__icontains=query) | Q(brand__icontains=query),
            is_active=True
        )[:8]
        for p in products:
            results.append({
                'id': p.id,
                'name': p.name,
                'brand': p.brand,
                'price': str(p.effective_price),
                'slug': p.slug,
                'image': p.primary_image.image.url if p.primary_image else '',
            })
    return JsonResponse({'results': results})


@login_required
def toggle_wishlist(request, product_id):
    """AJAX wishlist toggle"""
    product = get_object_or_404(Product, pk=product_id)
    wishlist_item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if not created:
        wishlist_item.delete()
        in_wishlist = False
        msg = 'Removed from Wishlist'
    else:
        in_wishlist = True
        msg = 'Added to Wishlist'
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'in_wishlist': in_wishlist, 'message': msg})
    messages.success(request, msg)
    return redirect(request.META.get('HTTP_REFERER', '/'))


@login_required
def wishlist(request):
    items = Wishlist.objects.filter(user=request.user).select_related('product').prefetch_related('product__images')
    return render(request, 'products/wishlist.html', {'items': items})


@login_required
def add_review(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if request.method == 'POST':
        rating = int(request.POST.get('rating', 5))
        title = request.POST.get('title', '').strip()
        comment = request.POST.get('comment', '').strip()
        if title and comment:
            Review.objects.update_or_create(
                user=request.user, product=product,
                defaults={'rating': rating, 'title': title, 'comment': comment}
            )
            messages.success(request, 'Review submitted successfully!')
        else:
            messages.error(request, 'Please fill all fields.')
    return redirect('products:product_detail', slug=product.slug)
