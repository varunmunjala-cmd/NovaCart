from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from .forms import SignupForm, SellerApplicationForm
from .models import Profile, SellerProfile
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.models import User


def signup(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Every new user gets a Profile automatically, defaulting to buyer
            Profile.objects.create(user=user, role='buyer')
            # Logs the user in immediately after signup — no need to log in separately
            login(request, user)
            return redirect('home')
    else:
        form = SignupForm()
    return render(request, 'accounts/signup.html', {'form': form})


@login_required
def become_seller(request):
    # get_or_create avoids a crash if somehow a Profile doesn't exist yet
    profile, created = Profile.objects.get_or_create(user=request.user, defaults={'role': 'buyer'})

    # If they're already a seller, just send them to their dashboard instead
    if hasattr(profile, 'sellerprofile'):
        return redirect('seller_dashboard')

    if request.method == 'POST':
        form = SellerApplicationForm(request.POST)
        if form.is_valid():
            seller_profile = form.save(commit=False)
            seller_profile.profile = profile
            seller_profile.save()

            # Upgrade their role so templates can check user.profile.role == 'seller'
            profile.role = 'seller'
            profile.save()

            return redirect('seller_dashboard')
    else:
        form = SellerApplicationForm()

    return render(request, 'accounts/become_seller.html', {'form': form})


def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = User.objects.get(email=email)
            username_found = user.username
            form = PasswordResetForm({'email': email})
            if form.is_valid():
                form.save(request=request)
        except User.DoesNotExist:
            username_found = None

        return render(request, 'registration/password_reset_done.html', {
            'username_found': username_found,
            'email_submitted': True,
        })

    # GET request — show the email input form
    return render(request, 'registration/password_reset_form.html')