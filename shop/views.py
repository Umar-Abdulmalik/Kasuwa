from django.db.models import Sum
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ProductForm, SaleForm
from .models import Product, Sale


@login_required
def home(request):
    products = Product.objects.filter(owner=request.user)
    today = timezone.localdate()
    week_ago = today - timezone.timedelta(days=6)
    sales = Sale.objects.filter(product__owner=request.user)
    todays_sales = sales.filter(created_at__date=today)
    week_sales = sales.filter(created_at__date__gte=week_ago)
    best_sellers = (
        products.annotate(sold=Sum('sales__quantity'))
        .filter(sold__isnull=False)
        .order_by('-sold')[:3]
    )
    return render(request, 'shop/home.html', {
        'products': products,
        'todays_sales': todays_sales,
        'todays_total': sum(sale.total for sale in todays_sales),
        'week_total': sum(sale.total for sale in week_sales),
        'best_sellers': best_sellers,
        'low_stock_count': sum(1 for p in products if p.is_low_stock),
    })

@login_required
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.owner = request.user
            product.save()
            messages.success(request, f'{product.name} added to your shop.')
            return redirect('home')
    else:
        form = ProductForm()
    return render(request, 'shop/product_form.html', {'form': form})


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk, owner=request.user)
    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.success(request, f'{name} deleted.')
        return redirect('home')
    return render(request, 'shop/product_confirm_delete.html', {'product': product})


@login_required
def sale_create(request, pk):
    product = get_object_or_404(Product, pk=pk, owner=request.user)
    if request.method == 'POST':
        form = SaleForm(request.POST)
        if form.is_valid():
            quantity = form.cleaned_data['quantity']
            with transaction.atomic():
                locked = Product.objects.select_for_update().get(pk=product.pk)
                if quantity > locked.stock:
                    form.add_error(
                        'quantity',
                        f'You only have {locked.stock} in stock.',
                    )
                else:
                    Sale.objects.create(
                        product=locked,
                        quantity=quantity,
                        unit_price=locked.price,
                        total=locked.price * quantity,
                    )
                    locked.stock -= quantity
                    locked.save(update_fields=['stock', 'updated_at'])
                    messages.success(
                        request,
                        f'Sold {quantity} x {locked.name}. '
                        f'{locked.stock} left in stock.',
                    )
                    return redirect('home')
    else:
        form = SaleForm()
    return render(request, 'shop/sale_form.html', {
        'form': form,
        'product': product,
    })