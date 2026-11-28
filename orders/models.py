from django.db import models
from django.contrib.auth.models import User
from catalog.models import Product
from accounts.models import Address


class Order(models.Model):
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    address = models.ForeignKey(Address, on_delete=models.SET_NULL, null=True)

    STATUS_CHOICES = (
        ('placed', 'Placed'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    )
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='placed')

    # Snapshot of the final total at checkout — doesn't recalculate later
    # even if product prices change, this stays fixed to what was actually charged
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    placed_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order #{self.id} - {self.buyer.username}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)

    # We store the seller directly here too (not just via product) —
    # useful because if a product gets deleted later, we still know who sold it
    seller_name = models.CharField(max_length=150)

    quantity = models.PositiveIntegerField()

    # IMPORTANT: this is the price AT THE TIME OF PURCHASE, copied in when the
    # order is created — never pulled live from Product.price. This is what
    # keeps past orders accurate even if the seller changes the price later.
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.product.name if self.product else 'Deleted product'}"

    @property
    def subtotal(self):
        return self.quantity * self.price_at_purchase


class Payment(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment')

    METHOD_CHOICES = (
        ('cod', 'Cash on Delivery'),
        ('card', 'Card'),
        ('upi', 'UPI'),
    )
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default='cod')

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')

    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Payment for Order #{self.order.id} - {self.status}"


class ReturnRequest(models.Model):
    REASON_CHOICES = (
        ('material_issue', 'Material Issue'),
        ('size_issue', 'Size Issue'),
        ('wrong_product', 'Received Wrong Product'),
        ('different_colour', 'Different Colour'),
        ('other', 'Other'),
    )
    TYPE_CHOICES = (
        ('return', 'Return'),
        ('exchange', 'Exchange'),
    )
    STATUS_CHOICES = (
        ('requested', 'Requested'),
        ('approved', 'Approved'),
        ('pickup_scheduled', 'Pickup Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rejected', 'Rejected'),
    )
    CANCEL_REASON_CHOICES = (
        ('pickup_agent_request', 'The pickup agent asked me to cancel and create a new return'),
        ('want_replacement', 'I want a replacement instead'),
        ('wrong_reason', 'Selected wrong return reason'),
        ('wrong_address', 'Selected wrong address for pickup'),
        ('happy_with_product', 'I am happy with the product'),
        ('not_available', 'I am not available at the time of pickup'),
        ('other', 'Others'),
    )

    order_item = models.ForeignKey(OrderItem, on_delete=models.CASCADE, related_name='return_requests')
    quantity = models.PositiveIntegerField(default=1)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='return_requests')

    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    return_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='return')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='requested')

    bank_account = models.ForeignKey('accounts.BankAccount', on_delete=models.SET_NULL, null=True, blank=True)
    exchange_note = models.TextField(blank=True)

    cancel_reason = models.CharField(max_length=30, choices=CANCEL_REASON_CHOICES, blank=True)

    policy_agreed = models.BooleanField(default=False)
    requested_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def _str_(self):
        product_name = self.order_item.product.name if self.order_item.product else "Deleted product"
        return f"{self.get_return_type_display()} - {product_name}"