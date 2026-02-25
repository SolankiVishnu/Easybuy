from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('search/', views.search_products, name='search'),
    path('live-search/', views.live_search, name='live_search'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/toggle/<int:product_id>/', views.toggle_wishlist, name='toggle_wishlist'),
    path('<slug:slug>/', views.product_detail, name='product_detail'),
    path('<int:product_id>/review/', views.add_review, name='add_review'),
]
