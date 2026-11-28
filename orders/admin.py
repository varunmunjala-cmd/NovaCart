from django.contrib import admin
from .models import Order, OrderItem, Payment,ReturnRequest


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('price_at_purchase',)


class PaymentInline(admin.StackedInline):
    model = Payment
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'buyer', 'status', 'total_amount', 'placed_at')
    list_filter = ('status',)
    search_fields = ('buyer__username',)
    inlines = [OrderItemInline, PaymentInline]


@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ('order_item', 'user', 'return_type', 'reason', 'status', 'requested_at')
    list_filter = ('status', 'return_type', 'reason')
    search_fields = ('user__username',)