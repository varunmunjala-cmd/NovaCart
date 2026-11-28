from django.contrib import admin
from.models import Profile,SellerProfile,Address,BankAccount

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone_number', 'created_at')
    list_filter = ('role',)
    search_fields = ('user__username', 'phone_number')

@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ('store_name', 'profile', 'is_verified', 'rating')
    list_filter = ('is_verified',)
    search_fields = ('store_name',)

@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'city', 'state', 'is_default')
    search_fields = ('full_name', 'city')


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ('user', 'bank_name', 'account_holder_name', 'is_default')
    search_fields = ('user__username', 'account_holder_name')