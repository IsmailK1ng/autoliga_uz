"""CSP allows Yandex.Metrika / Webvisor; home brand logos are served at 240px.

Lives outside main/tests/ because main/tests/__init__.py does not import (broken encoding).
Run: manage.py test main.test_keepalive_csp_logos"""
import io
import shutil
import tempfile

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from PIL import Image

from main.models import ProductCategory
from main.templatetags.image_tags import brand_icon_url

YANDEX = ('https://mc.yandex.ru', 'https://mc.yandex.uz', 'https://mc.yandex.com', 'https://*.webvisor.com')


def png(width, height):
    buf = io.BytesIO()
    Image.new('RGBA', (width, height), (255, 0, 0, 0)).save(buf, 'PNG')
    return ContentFile(buf.getvalue())


class CspTests(TestCase):
    def directive(self, name):
        csp = self.client.get('/robots.txt')['Content-Security-Policy']
        part = next(p for p in csp.split(';') if p.strip().startswith(name + ' '))
        return part.split()

    def test_connect_and_frame_src_allow_yandex(self):
        for name in ('connect-src', 'frame-src'):
            sources = self.directive(name)
            for host in YANDEX:
                self.assertIn(host, sources, name)

    def test_dealer_map_iframe_host_is_allowed(self):
        """The dealer page map was blank: its iframe host was not in frame-src."""
        from decimal import Decimal
        from urllib.parse import urlsplit
        from main.dealer_info import map_embed_url
        from main.models import Dealer
        url = map_embed_url(Dealer(latitude=Decimal('41.375042'), longitude=Decimal('69.287543')))
        parts = urlsplit(url)
        self.assertIn(f'{parts.scheme}://{parts.netloc}', self.directive('frame-src'))
        self.assertIn('q=41.375042%2C69.287543', url)


class BrandIconTests(TestCase):
    def setUp(self):
        cache.clear()
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def category(self, name, content):
        c = ProductCategory(name='Jetour', slug='jetour-test')
        c.icon.save(name, content, save=False)
        return c

    def size(self, url):
        path = url.split('/media/', 1)[1]
        with Image.open(f'{self.media}/{path}') as im:
            return im.size, im.format, im.mode

    def test_big_logo_is_240px_png_with_alpha(self):
        c = self.category('Jetour-Logo.png', png(3840, 2160))
        url = brand_icon_url(c.icon)
        self.assertNotEqual(url, c.icon.url)
        size, fmt, mode = self.size(url)
        self.assertEqual(size, (240, 135))
        self.assertEqual(fmt, 'PNG')
        self.assertIn('A', mode)

    def test_small_logo_is_not_upscaled(self):
        c = self.category('small.png', png(200, 100))
        self.assertEqual(self.size(brand_icon_url(c.icon))[0], (200, 100))

    def test_svg_keeps_the_original(self):
        c = self.category('logo.svg', ContentFile(b'<svg xmlns="http://www.w3.org/2000/svg"/>'))
        self.assertEqual(brand_icon_url(c.icon), c.icon.url)

    def test_empty_icon(self):
        self.assertEqual(brand_icon_url(ProductCategory(name='X', slug='x').icon), '')
