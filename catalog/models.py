from django.db import models
from accounts.models import SellerProfile

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    # self=parent category lets you nest categories, e.g. Electronics > Mobiles
    # null=True, blank=True means top-level categories can leave this empty
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE,
        null=True, blank=True, related_name='subcategories'
    )

    # slug is a URL-friendly version of the name, e.g. "mobiles" instead of "Mobiles"
    # used later for clean category page URLs like /category/mobiles/
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    # Every product belongs to exactly one seller
    seller = models.ForeignKey(SellerProfile, on_delete=models.CASCADE, related_name='products')

    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='products')

    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()

    # max_digits/decimal_places control precision — good for prices, avoids float rounding errors
    price = models.DecimalField(max_digits=10, decimal_places=2)

    # For showing discounts, e.g. price=1499, original_price=1999
    original_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    stock = models.PositiveIntegerField(default=0)

    STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @property
    def in_stock(self):
        # A handy shortcut you can use in templates: {{ product.in_stock }}
        return self.stock > 0

    @property
    def average_rating(self):
        # .aggregate() runs a database calculation instead of pulling all reviews
        # into Python and averaging manually — much faster as reviews grow
        from django.db.models import Avg
        result = self.reviews.aggregate(avg=Avg('rating'))
        return round(result['avg'], 1) if result['avg'] else 0

    @property
    def review_count(self):
        return self.reviews.count()


class ProductImage(models.Model):
    # A product can have many images (main photo + gallery)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/')
    is_primary = models.BooleanField(default=False)

    def __str__(self):
        return f"Image for {self.product.name}"