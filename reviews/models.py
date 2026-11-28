from django.db import models
from  django.contrib.auth.models import User
from catalog.models import Product


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')

    # Restricting rating to 1-5 using choices — keeps data clean, no risk of someone
    # saving rating=27 by mistake through the admin panel
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES)

    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # A user can only review a specific product once — stops spam/duplicate reviews
        unique_together = ('product', 'user')
        ordering = ['-created_at']  # newest reviews show first by default

    def __str__(self):
        return f"{self.user.username} rated {self.product.name} - {self.rating}★"

