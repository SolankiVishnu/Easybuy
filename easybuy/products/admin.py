from django.contrib import admin
from django.utils.html import format_html
from .models import Category, SubCategory, Product, ProductImage, ProductVariant, Review, Wishlist, Banner, Coupon


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'created_at')
    list_editable = ('is_active',)
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(SubCategory)
class SubCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'is_active')
    list_filter = ('category',)
    list_editable = ('is_active',)
    prepopulated_fields = {'slug': ('name',)}


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3
    fields = ('image', 'alt_text', 'is_primary', 'order')


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 2


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'discount_price', 'stock', 'is_active', 'is_featured', 'views_count')
    list_filter = ('category', 'is_active', 'is_featured', 'is_flash_sale')
    list_editable = ('is_active', 'is_featured', 'stock')
    search_fields = ('name', 'brand', 'sku')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline, ProductVariantInline]
    readonly_fields = ('views_count', 'created_at', 'updated_at', 'sku')
    fieldsets = (
        ('Basic Info', {'fields': ('name', 'slug', 'brand', 'category', 'subcategory', 'sku')}),
        ('Description', {'fields': ('description', 'short_description')}),
        ('Pricing', {'fields': ('price', 'discount_price')}),
        ('Stock & Status', {'fields': ('stock', 'condition', 'is_active', 'is_featured', 'is_flash_sale', 'flash_sale_end')}),
        ('Statistics', {'fields': ('views_count', 'created_at', 'updated_at')}),
    )

    def discount_badge(self, obj):
        if obj.discount_percentage:
            return format_html('<span style="color:green">{}% OFF</span>', obj.discount_percentage)
        return '-'
    discount_badge.short_description = 'Discount'


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'title', 'is_verified_purchase', 'created_at')
    list_filter = ('rating', 'is_verified_purchase')
    search_fields = ('product__name', 'user__username')


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_active', 'order')
    list_editable = ('is_active', 'order')


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_type', 'discount_value', 'valid_from', 'valid_to', 'used_count', 'is_active')
    list_editable = ('is_active',)
    search_fields = ('code',)
