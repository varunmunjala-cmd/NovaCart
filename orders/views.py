from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from cart.models import Cart
from accounts.models import Address
from .models import Order, OrderItem, Payment
from django.contrib import messages
from .forms import ReturnReasonForm, ReturnTypeForm, ExchangeForm, BankAccountForm, CancelReturnForm
from .models import ReturnRequest
from accounts.models import BankAccount


@login_required
def checkout(request):
    cart, created = Cart.objects.get_or_create(user=request.user)

    if not cart.items.exists():
        return redirect('view_cart')

        # Safety check: make sure nothing in the cart exceeds current stock
        # (stock could have changed since the item was added, e.g. another buyer bought it)
        for item in cart.items.all():
            if item.quantity > item.product.stock:
                item.quantity = item.product.stock
                item.save()
        cart = Cart.objects.get(user=request.user)  # refresh after adjustments

        if not cart.items.exists() or all(item.quantity == 0 for item in cart.items.all()):
            return redirect('view_cart')

    if request.method == 'POST':
        # Create a new address from the form fields submitted
        address = Address.objects.create(
            user=request.user,
            full_name=request.POST.get('full_name'),
            phone_number=request.POST.get('phone_number'),
            street=request.POST.get('street'),
            city=request.POST.get('city'),
            state=request.POST.get('state'),
            pincode=request.POST.get('pincode'),
        )

        # Create the Order first, so we have an ID to attach items to
        order = Order.objects.create(
            buyer=request.user,
            address=address,
            total_amount=cart.total_price,
            status='placed',
        )

        # Copy each cart item into a permanent OrderItem — this "snapshots"
        # the price and seller name so they never change even if the
        # product is edited or deleted later
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                seller_name=item.product.seller.store_name,
                quantity=item.quantity,
                price_at_purchase=item.product.price,
            )
            # Reduce stock by the quantity just purchased
            product = item.product
            product.stock = max(0, product.stock - item.quantity)
            if product.stock == 0:
                product.status = 'inactive'  # auto-hide from shop once sold out
            product.save()

        # Create a matching Payment record — simulated, no real gateway
        payment_method = request.POST.get('payment_method', 'cod')
        Payment.objects.create(
            order=order,
            method=payment_method,
            status='paid' if payment_method != 'cod' else 'pending',
            amount=cart.total_price,
        )

        # Empty the cart now that the order has been placed
        cart.items.all().delete()

        return redirect('order_success', order_id=order.id)

    return render(request, 'orders/checkout.html', {'cart': cart})


@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, buyer=request.user)
    return render(request, 'orders/order_success.html', {'order': order})


@login_required
def my_orders(request):
    orders = Order.objects.filter(buyer=request.user).order_by('-placed_at')
    return render(request, 'orders/my_orders.html', {'orders': orders})


@login_required
def seller_orders(request):
    profile = request.user.profile
    if not hasattr(profile, 'sellerprofile'):
        return redirect('become_seller')

    seller = profile.sellerprofile

    # Find every OrderItem where the product belongs to this seller —
    # this correctly isolates just their sales, even from orders that
    # also contain other sellers' products
    order_items = OrderItem.objects.filter(
        product__seller=seller
    ).select_related('order', 'order__buyer', 'product').order_by('-order__placed_at')

    return render(request, 'orders/seller_orders.html', {
        'order_items': order_items,
        'seller': seller,
    })


@login_required
def update_order_status(request, order_id):
    profile = request.user.profile
    if not hasattr(profile, 'sellerprofile'):
        return redirect('become_seller')

    seller = profile.sellerprofile
    order = get_object_or_404(Order, id=order_id)

    # Security check: only allow this if the order actually contains
    # at least one product belonging to this seller
    if not order.items.filter(product__seller=seller).exists():
        return redirect('seller_orders')

    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid_statuses = ['placed', 'shipped', 'delivered', 'cancelled']
        if new_status in valid_statuses:
            order.status = new_status
            order.save()

    return redirect('seller_orders')


@login_required
def return_start(request, item_id):
    item = get_object_or_404(OrderItem, id=item_id, order__buyer=request.user)

    if item.order.status != 'delivered':
        messages.error(request, "This item isn't eligible for return yet.")
        return redirect('my_orders')

    # Figure out how many units are still available to return
    # (in case some were already returned in a separate earlier request)
    already_requested = sum(
        r.quantity for r in item.return_requests.exclude(status='cancelled')
    )
    remaining = item.quantity - already_requested

    if remaining <= 0:
        messages.error(request, "All units of this item have already been returned or requested.")
        return redirect('my_orders')

    if request.method == 'POST':
        form = ReturnReasonForm(request.POST)
        if form.is_valid():
            qty = form.cleaned_data['quantity']
            if qty > remaining:
                form.add_error('quantity', f"You can only return up to {remaining} unit(s).")
            else:
                request.session['return_item_id'] = item.id
                request.session['return_reason'] = form.cleaned_data['reason']
                request.session['return_quantity'] = qty
                return redirect('return_policy')
    else:
        form = ReturnReasonForm(initial={'quantity': remaining})

    return render(request, 'orders/return_reason.html', {'form': form, 'item': item, 'remaining': remaining})

@login_required
def return_policy(request):
    item_id = request.session.get('return_item_id')
    if not item_id:
        return redirect('my_orders')
    item = get_object_or_404(OrderItem, id=item_id, order__buyer=request.user)

    if request.method == 'POST':
        if request.POST.get('agree') == 'yes':
            request.session['return_policy_agreed'] = True
            return redirect('return_type')
        else:
            messages.error(request, "You must agree to the return policy to continue.")

    return render(request, 'orders/return_policy.html', {'item': item})


@login_required
def return_type(request):
    item_id = request.session.get('return_item_id')
    if not item_id or not request.session.get('return_policy_agreed'):
        return redirect('my_orders')
    item = get_object_or_404(OrderItem, id=item_id, order__buyer=request.user)

    if request.method == 'POST':
        form = ReturnTypeForm(request.POST)
        if form.is_valid():
            request.session['return_type'] = form.cleaned_data['return_type']
            if form.cleaned_data['return_type'] == 'return':
                return redirect('return_bank_details')
            else:
                return redirect('return_exchange_details')
    else:
        form = ReturnTypeForm()

    return render(request, 'orders/return_type.html', {'form': form, 'item': item})


@login_required
def return_bank_details(request):
    item_id = request.session.get('return_item_id')
    if not item_id or request.session.get('return_type') != 'return':
        return redirect('my_orders')

    accounts = BankAccount.objects.filter(user=request.user)

    if request.method == 'POST':
        selected_id = request.POST.get('existing_account')
        if selected_id:
            bank_account = get_object_or_404(BankAccount, id=selected_id, user=request.user)
        else:
            form = BankAccountForm(request.POST)
            if form.is_valid():
                bank_account = form.save(commit=False)
                bank_account.user = request.user
                bank_account.save()
            else:
                return render(request, 'orders/return_bank.html', {'accounts': accounts, 'form': form})

        return _finalize_return_request(request, bank_account=bank_account)

    form = BankAccountForm()
    return render(request, 'orders/return_bank.html', {'accounts': accounts, 'form': form})


@login_required
def return_exchange_details(request):
    item_id = request.session.get('return_item_id')
    if not item_id or request.session.get('return_type') != 'exchange':
        return redirect('my_orders')
    item = get_object_or_404(OrderItem, id=item_id, order__buyer=request.user)

    if request.method == 'POST':
        form = ExchangeForm(request.POST)
        if form.is_valid():
            return _finalize_return_request(request, exchange_note=form.cleaned_data['exchange_note'])
    else:
        form = ExchangeForm()

    return render(request, 'orders/return_exchange.html', {'form': form, 'item': item})


def _finalize_return_request(request, bank_account=None, exchange_note=''):
    item = get_object_or_404(OrderItem, id=request.session['return_item_id'], order__buyer=request.user)

    return_request = ReturnRequest.objects.create(
        order_item=item,
        user=request.user,
        reason=request.session['return_reason'],
        return_type=request.session['return_type'],
        quantity=request.session['return_quantity'],
        bank_account=bank_account,
        exchange_note=exchange_note,
        policy_agreed=True,
    )

    for key in ['return_item_id', 'return_reason', 'return_policy_agreed', 'return_type', 'return_quantity']:
        request.session.pop(key, None)

    return redirect('return_confirmation', request_id=return_request.id)

@login_required
def return_confirmation(request, request_id):
    return_request = get_object_or_404(ReturnRequest, id=request_id, user=request.user)
    return render(request, 'orders/return_confirmation.html', {'return_request': return_request})



@login_required
def return_detail(request, return_id):
    return_request = get_object_or_404(ReturnRequest, id=return_id, user=request.user)
    return render(request, 'orders/return_detail.html', {'return_request': return_request})


@login_required
def return_cancel(request, return_id):
    return_request = get_object_or_404(ReturnRequest, id=return_id, user=request.user)

    if request.method == 'POST':
        form = CancelReturnForm(request.POST)
        if form.is_valid():
            return_request.status = 'cancelled'
            return_request.cancel_reason = form.cleaned_data['cancel_reason']
            return_request.save()
            messages.success(request, "Your return has been cancelled.")
            return redirect('my_orders')
    else:
        form = CancelReturnForm()

    return render(request, 'orders/return_cancel.html', {'form': form, 'return_request': return_request})