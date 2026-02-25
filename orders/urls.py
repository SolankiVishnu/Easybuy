from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('place/', views.place_order, name='place_order'),
    path('confirm/<str:order_id>/', views.order_confirm, name='order_confirm'),
    path('history/', views.order_list, name='order_list'),
    path('<str:order_id>/', views.order_detail, name='order_detail'),
    path('<str:order_id>/cancel/', views.cancel_order, name='cancel_order'),
    path('address/add/', views.add_address, name='add_address'),
]
