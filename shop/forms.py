from django import forms

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'price', 'stock', 'low_stock_threshold', 'image']
        labels = {
            'name': 'Product name',
            'price': 'Price (₦)',
            'stock': 'Stock quantity',
            'low_stock_threshold': 'Warn me when stock is at or below',
            'image': 'Product photo (optional)',
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image and image.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Image is too large. Please use one under 5 MB.')
        return image


class SaleForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, label='Quantity sold')