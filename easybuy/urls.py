from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('accounts/', include('accounts.urls')),
    path('products/', include('products.urls')),
    path('cart/', include('cart.urls')),
    path('orders/', include('orders.urls')),
    path('payments/', include('payments.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) \
  + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Customize Admin
admin.site.site_header = "EasyBuy Admin Panel"
admin.site.site_title = "EasyBuy"
admin.site.index_title = "Welcome to EasyBuy Admin"


# from django.conf import settings
# from django.conf.urls.static import static

# urlpatterns = [
#     # your urls
# ] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)