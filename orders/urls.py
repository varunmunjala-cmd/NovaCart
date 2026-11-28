from django.urls import path
from . import views

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('success/<int:order_id>/', views.order_success, name='order_success'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('seller/orders/',views.seller_orders,name='seller_orders'),
    path('return/start/<int:item_id>/', views.return_start, name='return_start'),
    path('return/policy/', views.return_policy, name='return_policy'),
    path('return/type/', views.return_type, name='return_type'),
    path('return/bank-details/', views.return_bank_details, name='return_bank_details'),
    path('return/exchange-details/', views.return_exchange_details, name='return_exchange_details'),
    path('return/confirmation/<int:request_id>/', views.return_confirmation, name='return_confirmation'),
    path('return/<int:return_id>/', views.return_detail, name='return_detail'),
    path('return/<int:return_id>/cancel/', views.return_cancel, name='return_cancel'),
    path('seller/orders/<int:order_id>/update-status/',views.update_order_status,name='update_order_status'),
]