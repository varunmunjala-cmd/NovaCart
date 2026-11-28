from django.db import models
from django.contrib.auth.models import User
from catalog.models import Product


class Cart(models.Model):
    # One cart per user — OneToOne ensures a user can't accidentally have two carts
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart of {self.user.username}"

    @property
    def total_price(self):
        # Adds up price * quantity for every item in this cart
        # .all() pulls related CartItems via the related_name='items' below
        return sum(item.subtotal for item in self.items.all())

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())


class CartItem(models.Model):
    # related_name='items' lets us write cart.items.all() instead of cart.cartitem_set.all()
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Prevents the same product appearing twice as separate rows in one cart
        # If added again, you update quantity instead of creating a duplicate row
        unique_together = ('cart', 'product')

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    @property
    def subtotal(self):
        # price at the moment of viewing — not locked in yet (that happens at Order time)
        return self.product.price * self.quantity


class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Same product can't be wishlisted twice by the same user
        unique_together = ('user', 'product')

    def __str__(self):
        return f"{self.user.username} - {self.product.name}"

