from products.models import Category


def categories_processor(request):
    categories = Category.objects.filter(is_active=True).prefetch_related('subcategories')[:10]
    return {'nav_categories': categories}
