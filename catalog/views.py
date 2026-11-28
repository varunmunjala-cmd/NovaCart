from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Product, Category, ProductImage
from .forms import ProductForm
from reviews.models import Review
from reviews.forms import ReviewForm
from orders.models import OrderItem
from django.core.paginator import Paginator


def home(request):
    products = Product.objects.filter(status='active').order_by('-created_at')[:8]
    categories = Category.objects.filter(parent__isnull=True)[:8]
    return render(request, 'catalog/home.html', {'products': products, 'categories': categories})

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, status='active')
    reviews = product.reviews.all()

    # Check if this logged-in user has already reviewed this product
    user_has_reviewed = False
    can_review = False

    if request.user.is_authenticated:
        user_has_reviewed = reviews.filter(user=request.user).exists()
        # Only let them review if they've actually bought this product before
        can_review = OrderItem.objects.filter(
            order__buyer=request.user, product=product
        ).exists() and not user_has_reviewed

        if request.method == 'POST' and can_review:
            form = ReviewForm(request.POST)
            if form.is_valid():
                review = form.save(commit=False)
                review.product = product
                review.user = request.user
                review.save()
                return redirect('product_detail', slug=product.slug)
        else:
            form = ReviewForm()
    else:
        form = ReviewForm()

    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'reviews': reviews,
        'form': form,
        'can_review': can_review,
        'user_has_reviewed': user_has_reviewed,
    })


@login_required
def seller_dashboard(request):
    profile = request.user.profile
    if not hasattr(profile, 'sellerprofile'):
        return redirect('become_seller')

    seller = profile.sellerprofile
    products = Product.objects.filter(seller=seller)

    context = {
        'seller': seller,
        'products': products,
        'product_count': products.count(),
    }
    return render(request, 'catalog/seller_dashboard.html', context)


@login_required
def add_product(request):
    profile = request.user.profile
    if not hasattr(profile, 'sellerprofile'):
        return redirect('become_seller')

    seller = profile.sellerprofile

    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save(commit=False)
            product.seller = seller
            product.save()

            # Handle multiple uploaded images from the same form
            images = request.FILES.getlist('images')
            for image in images:
                ProductImage.objects.create(product=product, image=image)

            return redirect('seller_dashboard')
    else:
        form = ProductForm()

    return render(request, 'catalog/add_product.html', {'form': form})


def shop(request):
    query = request.GET.get('q', '')
    products = Product.objects.filter(status='active')
    if query:
        products = products.filter(name__icontains=query)
    products = products.order_by('-created_at')

    paginator = Paginator(products, 12)  # 12 products per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.filter(parent__isnull=True)
    return render(request, 'catalog/shop.html', {
        'products': page_obj,
        'categories': categories,
        'query': query,
        'page_obj': page_obj,
    })

def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = Product.objects.filter(category=category, status='active')
    return render(request, 'catalog/category_detail.html', {'category': category, 'products': products})


@login_required
def edit_product(request, product_id):
    profile = request.user.profile
    product = get_object_or_404(Product, id=product_id, seller=profile.sellerprofile)

    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()

            # Add any newly uploaded images (doesn't touch existing ones)
            images = request.FILES.getlist('images')
            for image in images:
                ProductImage.objects.create(product=product, image=image)

            return redirect('seller_dashboard')
    else:
        form = ProductForm(instance=product)

    return render(request, 'catalog/add_product.html', {
        'form': form,
        'editing': True,
        'product': product,
    })


@login_required
def delete_product_image(request, image_id):
    image = get_object_or_404(ProductImage, id=image_id)
    profile = request.user.profile
    # Security check: only the actual seller who owns this product's image can delete it
    if image.product.seller == profile.sellerprofile:
        image.delete()
    return redirect('edit_product', product_id=image.product.id)


@login_required
def toggle_product_status(request, product_id):
    profile = request.user.profile
    product = get_object_or_404(Product, id=product_id, seller=profile.sellerprofile)
    product.status = 'inactive' if product.status == 'active' else 'active'
    product.save()
    return redirect('seller_dashboard')