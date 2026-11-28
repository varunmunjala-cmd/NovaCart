from django.contrib import admin
from .models import Category, Product, ProductImage


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'slug')
    list_filter = ('parent',)
    search_fields = ('name',)
    # Automatically fills the slug field based on what you type in "name"
    prepopulated_fields = {'slug': ('name',)}


class ProductImageInline(admin.TabularInline):
    # This lets you add product images directly inside the Product edit page
    # instead of managing them as a separate list — much faster workflow
    model = ProductImage
    extra = 1  # shows 1 empty image upload slot by default


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'seller', 'category', 'price', 'stock', 'status', 'created_at')
    list_filter = ('status', 'category')
    search_fields = ('name', 'seller__store_name')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline]  # attaches the image upload directly here


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'is_primary')