from django.contrib import admin
from .models import Order, OrderItem, Address, Payment

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product_name', 'unit_price', 'quantity')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_id', 'user', 'status', 'total_amount', 'created_at')
    list_filter = ('status',)
    list_editable = ('status',)
    search_fields = ('order_id', 'user__username', 'user__email')
    inlines = [OrderItemInline]
    readonly_fields = ('order_id', 'created_at', 'updated_at')

@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'city', 'state', 'is_default')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('order', 'method', 'amount', 'status', 'created_at')
    list_filter = ('status', 'method')


# from django.contrib import admin
# from .models import Payment
# from django.utils.html import format_html

# class PaymentAdmin(admin.ModelAdmin):
#     list_display = ('order', 'method', 'amount', 'status', 'created_at', 'show_qr')

#     def show_qr(self, obj):
#         if obj.qr_code:
#             return format_html('<img src="{}" width="50" height="50" />', obj.qr_code.url)
#         return "No QR"
    
#     show_qr.short_description = 'QR Code'

# admin.site.register(Payment, PaymentAdmin)