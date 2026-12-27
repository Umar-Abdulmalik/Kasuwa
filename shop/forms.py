from django import forms

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'price', 'stock', 'low_stock_threshold']
        labels = {
            'name': 'Product name',
            'price': 'Price (₦)',
            'stock': 'Stock quantity',
            'low_stock_threshold': 'Warn me when stock is at or below',
        }


class SaleForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, label='Quantity sold')