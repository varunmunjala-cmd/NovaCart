from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import SellerProfile


class SignupForm(UserCreationForm):
    # UserCreationForm already gives us username + password + confirm password
    # We just add email on top of it
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class SellerApplicationForm(forms.ModelForm):
    class Meta:
        model = SellerProfile
        fields = ['store_name', 'gst_number']
        widgets = {
            'store_name': forms.TextInput(attrs={'placeholder': 'e.g. Varun\'s Store'}),
            'gst_number': forms.TextInput(attrs={'placeholder': 'Optional'}),
        }