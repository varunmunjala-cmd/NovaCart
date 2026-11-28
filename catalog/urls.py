from tkinter.font import names

from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('shop/',views.shop,name='shop'),
    path('category/<slug:slug>/',views.category_detail,name='category_detail'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('seller/dashboard/', views.seller_dashboard, name='seller_dashboard'),
    path('seller/add-product/', views.add_product, name='add_product'),
    path('seller/product-image/<int:image_id>/delete/',views.delete_product_image,name='delete_product_image'),
    path('seller/product/<int:product_id>/edit/', views.edit_product, name='edit_product'),
    path('seller/product/<int:product_id>/toggle/', views.toggle_product_status, name='toggle_product_status')
]