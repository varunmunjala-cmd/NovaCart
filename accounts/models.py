from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    # This links one Profile to exactly one Django User (1-to-1 relationship)
    # If the User is deleted, their Profile gets deleted too (on_delete=CASCADE)
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    # role tells us if this person is a buyer or a seller
    # choices= restricts the value to only these two options in Django admin/forms
    ROLE_CHOICES = (
        ('buyer', 'Buyer'),
        ('seller', 'Seller'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='buyer')

    phone_number = models.CharField(max_length=15, blank=True)

    # auto_now_add sets this automatically the moment the Profile is created
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        # This controls how the object shows up in Django admin — makes it readable
        return f"{self.user.username} ({self.role})"


class SellerProfile(models.Model):
    # Only users with role='seller' should really have one of these
    # We link it to Profile, not directly to User, so we stay consistent
    profile = models.OneToOneField(Profile, on_delete=models.CASCADE)

    store_name = models.CharField(max_length=150)
    gst_number = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)

    # rating will be updated later based on reviews — starts at 0
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)

    def __str__(self):
        return self.store_name


class Address(models.Model):
    # A user can have MANY addresses, so this is a normal ForeignKey (not OneToOne)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')

    full_name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=15)
    street = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    # If a user has multiple addresses, this marks which one is the default
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.full_name} - {self.city}"



class BankAccount(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bank_accounts')
    account_holder_name = models.CharField(max_length=150)
    account_number = models.CharField(max_length=20)
    ifsc_code = models.CharField(max_length=11)
    bank_name = models.CharField(max_length=100)
    is_default = models.BooleanField(default=False)
    added_at = models.DateTimeField(auto_now_add=True)

    def _str_(self):
        # Shows only last 4 digits for privacy, e.g. "HDFC Bank - **1234"
        return f"{self.bank_name} - **{self.account_number[-4:]}"