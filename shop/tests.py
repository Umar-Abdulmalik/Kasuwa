import io
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Product, Sale

User = get_user_model()


class ProductIsolationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', password='test-pass-123')
        self.other = User.objects.create_user(username='other', password='test-pass-123')
        self.product = Product.objects.create(
            owner=self.owner, name='Rice 50kg', price='75000.00', stock=10,
        )

    def test_home_requires_login(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 302)

    def test_owner_sees_own_product(self):
        self.client.login(username='owner', password='test-pass-123')
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Rice 50kg')

    def test_other_user_cannot_see_product(self):
        self.client.login(username='other', password='test-pass-123')
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, 'Rice 50kg')

    def test_other_user_cannot_delete_product(self):
        self.client.login(username='other', password='test-pass-123')
        response = self.client.post(reverse('product_delete', args=[self.product.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_created_product_belongs_to_logged_in_user(self):
        self.client.login(username='other', password='test-pass-123')
        self.client.post(reverse('product_create'), {
            'name': 'Beans 25kg', 'price': '42000.00',
            'stock': 3, 'low_stock_threshold': 5,
        })
        product = Product.objects.get(name='Beans 25kg')
        self.assertEqual(product.owner, self.other)
        self.assertTrue(product.is_low_stock)
class SaleTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='seller', password='test-pass-123')
        self.other = User.objects.create_user(username='stranger', password='test-pass-123')
        self.product = Product.objects.create(
            owner=self.owner, name='Rice 50kg', price='75000.00', stock=10,
        )

    def test_sale_reduces_stock_and_snapshots_price(self):
        self.client.login(username='seller', password='test-pass-123')
        self.client.post(reverse('sale_create', args=[self.product.pk]), {'quantity': 2})
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)
        sale = Sale.objects.get()
        self.assertEqual(str(sale.unit_price), '75000.00')
        self.assertEqual(str(sale.total), '150000.00')

    def test_cannot_sell_more_than_stock(self):
        self.client.login(username='seller', password='test-pass-123')
        response = self.client.post(
            reverse('sale_create', args=[self.product.pk]), {'quantity': 99},
        )
        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)
        self.assertEqual(Sale.objects.count(), 0)
    def test_other_user_cannot_sell_your_product(self):
        self.client.login(username='stranger', password='test-pass-123')
        response = self.client.post(
            reverse('sale_create', args=[self.product.pk]), {'quantity': 1},
        )
        self.assertEqual(response.status_code, 404)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)        
@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ProductImageTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='photographer', password='test-pass-123')
        self.other = User.objects.create_user(username='watcher', password='test-pass-123')

    def make_image(self, name='rice.jpg'):
        buffer = io.BytesIO()
        Image.new('RGB', (10, 10), color='gold').save(buffer, format='JPEG')
        return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')

    def test_owner_can_create_product_with_image(self):
        self.client.login(username='photographer', password='test-pass-123')
        self.client.post(reverse('product_create'), {
            'name': 'Rice 50kg', 'price': '75000.00', 'stock': 10,
            'low_stock_threshold': 5, 'image': self.make_image(),
        })
        product = Product.objects.get(name='Rice 50kg')
        self.assertTrue(product.image)

    def test_fake_image_is_rejected(self):
        self.client.login(username='photographer', password='test-pass-123')
        fake = SimpleUploadedFile('evil.jpg', b'not an image', content_type='image/jpeg')
        response = self.client.post(reverse('product_create'), {
            'name': 'Fake', 'price': '100.00', 'stock': 1,
            'low_stock_threshold': 5, 'image': fake,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Product.objects.filter(name='Fake').exists())

    def test_other_user_cannot_see_product_image(self):
        Product.objects.create(
            owner=self.owner, name='Secret Rice', price='75000.00', stock=10,
            image=self.make_image(),
        )
        self.client.login(username='watcher', password='test-pass-123')
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, 'Secret Rice')        