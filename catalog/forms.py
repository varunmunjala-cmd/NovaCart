from django import forms
from django.utils.text import slugify
from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['category', 'name', 'description', 'price', 'original_price', 'stock', 'status']

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price <= 0:
            raise forms.ValidationError("Price must be greater than ₹0.")
        return price

    def clean_stock(self):
        stock = self.cleaned_data.get('stock')
        if stock is not None and stock < 0:
            raise forms.ValidationError("Stock cannot be negative.")
        return stock

    def clean(self):
        cleaned_data = super().clean()
        price = cleaned_data.get('price')
        original_price = cleaned_data.get('original_price')
        # If a discount price is set, it should actually be higher than the sale price —
        # otherwise "original_price" showing lower than "price" looks broken on the product card
        if original_price and price and original_price <= price:
            self.add_error('original_price', "Original price should be higher than the current price.")
        return cleaned_data

    def save(self, commit=True):
        product = super().save(commit=False)
        if not product.slug:
            product.slug = slugify(product.name)
        if commit:
            product.save()
        return product