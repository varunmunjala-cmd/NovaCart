from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from catalog.models import Product
from .models import Cart, CartItem , Wishlist

@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart, created = Cart.objects.get_or_create(user=request.user)
    item, item_created = CartItem.objects.get_or_create(cart=cart, product=product)

    if not item_created:
        item.quantity += 1

    # Don't let the cart quantity exceed what's actually in stock
    if item.quantity > product.stock:
        item.quantity = product.stock

    item.save()
    return redirect('view_cart')

@login_required
def view_cart(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    return render(request, 'cart/cart.html', {'cart': cart})

@login_required
def remove_from_cart(request, item_id):
    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    item.delete()
    return redirect('view_cart')

@login_required
def update_quantity(request, item_id):
    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    if request.method == 'POST':
        try:
            new_qty = int(request.POST.get('quantity', 1))
        except (ValueError, TypeError):
            new_qty = 1  # if someone submits garbage like "abc", fall back safely

        if new_qty < 1:
            new_qty = 1
        item.quantity = min(new_qty, item.product.stock) if item.product.stock > 0 else 0
        item.save()
    return redirect('view_cart')


@login_required
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.delete()  # already existed, so this click means "remove it"
    return redirect(request.META.get('HTTP_REFERER', 'home'))

@login_required
def view_wishlist(request):
    items = Wishlist.objects.filter(user=request.user).select_related('product')
    return render(request, 'cart/wishlist.html', {'items': items})
