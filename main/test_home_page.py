"""Redesigned home page: prices, brands, links and the callback form come from the admin data.

Run: manage.py test main.test_home_page"""
import re

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.utils import translation

from main.home_page import TEXTS, home_catalog, interleave, millions, models_label, text_prices
from main.uz_map import ARCS, PATHS, RINGS
from main.models import DEALER_REGION_CHOICES, Dealer, Product, ProductCardSpec, ProductCategory, ProductParameter, ProductTrim, REGION_CHOICES


class HelperTests(SimpleTestCase):
    def test_prices_from_admin_text(self):
        self.assertEqual(text_prices('COMFORT (442 000 000 сум) LUXURY (512 200 000 сум)'), [442000000, 512200000])
        self.assertEqual(text_prices('345\u00a0800\u00a0000  сум'), [345800000])
        self.assertEqual(text_prices('Narxini so‘rang'), [])
        self.assertEqual(text_prices(None), [])

    def test_labels(self):
        self.assertEqual([millions(236600000), millions(247000000), millions(400000000)], ['236,6', '247', '400'])
        self.assertEqual([models_label(n, 'ru', TEXTS['ru']) for n in (1, 3, 5, 11, 21)],
                         ['1 модель', '3 модели', '5 моделей', '11 моделей', '21 модель'])

    def test_first_screen_mixes_brands(self):
        cars = [{'brand': b, 'price': p} for b, p in (('a', None), ('a', 2), ('a', 3), ('b', None), ('c', 5))]
        self.assertEqual([(c['brand'], c['price']) for c in interleave(cars)],
                         [('a', 2), ('c', 5), ('b', None), ('a', 3), ('a', None)])

    def test_every_language_has_every_text(self):
        self.assertEqual(set(TEXTS['uz']), set(TEXTS['ru']))
        self.assertEqual(set(TEXTS['uz']), set(TEXTS['en']))


class HomePageTests(TestCase):
    def setUp(self):
        cache.clear()
        self.jetour = ProductCategory.objects.create(name='JETOUR', name_uz='JETOUR', slug='jetour')
        ProductCategory.objects.create(name='EMPTY', name_uz='EMPTY', slug='empty-brand')
        self.t2 = self.car('Jetour T2', 'jetour-t2', slider_price='999 000 000')
        ProductTrim.objects.create(product=self.t2, name='LUXURY', price=512200000)
        ProductTrim.objects.create(product=self.t2, name='COMFORT', price=442000000)
        ProductTrim.objects.create(product=self.t2, name='OLD', price=1000000, is_active=False)
        ProductCardSpec.objects.create(product=self.t2, value='Benzin', value_uz='Benzin')
        self.no_price = self.car('Jetour T9', 'jetour-t9')
        self.hidden = self.car('Hidden', 'hidden-car', is_active=False)
        Dealer.objects.create(name='Autoliga Yunusobod', name_uz='Autoliga Yunusobod', region='toshkent-shahri',
                              slug='yunusobod', is_active=True)

    def car(self, title, slug, **extra):
        if 'slider_price' in extra:
            extra['slider_price_uz'] = extra['slider_price']
        return Product.objects.create(title=title, title_uz=title, title_ru=title, title_en=title, slug=slug,
                                      category=self.jetour, main_image='products/main/x.jpg', **{'is_active': True, **extra})

    def test_catalog(self):
        with translation.override('uz'):
            c = home_catalog('uz')
        self.assertEqual([b['slug'] for b in c['brands']], ['jetour'])           # no brand without models
        cars = {x['slug']: x for x in c['cars']}
        self.assertEqual(set(cars), {'jetour-t2', 'jetour-t9'})
        self.assertEqual((cars['jetour-t2']['price'], cars['jetour-t2']['price_from']), (442000000, True))  # trims win, inactive ignored
        self.assertEqual(cars['jetour-t2']['fuel'], 'petrol')
        self.assertIsNone(cars['jetour-t9']['price'])
        self.assertEqual(c['fuels'], [])                                         # T9's fuel is unknown: no fuel filter

    def test_page_in_every_language(self):
        for prefix, lang in (('', 'uz'), ('/ru', 'ru'), ('/en', 'en')):
            r = self.client.get(prefix + '/')
            html = r.content.decode()
            self.assertEqual(r.status_code, 200, lang)
            self.assertTemplateUsed(r, 'main/home.html')
            self.assertEqual(len(re.findall(r'<h1[ >]', html)), 1, lang)
            for path in ('/products/jetour-t2/', '/brand/jetour/', '/dealers/yunusobod/'):
                self.assertIn(f'href="{prefix}{path}"', html, lang)
            self.assertIn('data-price="442000000"', html)
            self.assertNotIn('hidden-car', html)
            self.assertIn(TEXTS[lang]['on_request'], html)
            self.assertIn('rel="canonical"', html)
            self.assertIn('application/ld+json', html)
            for value, _label in REGION_CHOICES:
                self.assertIn(f'<option value="{value}">', html)
            self.assertIn('id="siteHeader"', html)
            self.assertNotIn('id="color-switcher"', html)
            self.assertIn('id="compareDialog"', html)
            self.assertNotIn('plugins.css', html)                                # the old theme is not loaded here

    def test_other_pages_keep_the_old_theme(self):
        html = self.client.get('/contact/').content.decode()
        for css in ('plugins.css', 'main_site.css', 'site_main.css', 'site_shell.css', 'large_screens.css'):
            self.assertIn(css, html)
        self.assertNotIn('home.css', html)
        self.assertNotIn('id="color-switcher"', html)

    def test_one_header_and_footer_on_every_page(self):
        def part(html, start, end):
            self.assertEqual(html.count(start), 1)
            block = html[html.index(start):]
            block = block[:block.index(end)]
            block = re.sub(r'<div class="sh__lang-list".*?</div>', '', block, flags=re.S)       # links to the same page in uz/ru/en
            return re.sub(r'\s+', ' ', block.replace(' aria-current="page"', '').replace(' is-current', ''))
        for prefix in ('', '/ru', '/en'):
            pages = [self.client.get(prefix + path).content.decode() for path in (
                '/', '/contact/', '/dealers/', '/news/', '/team/', '/test-drive/', '/products/', '/products/jetour-t2/',
                '/brand/jetour/', '/dealers/yunusobod/', '/privacy/', '/terms/')]
            for start, end in (('<header id="siteHeader"', '</header>'), ('<footer id="siteFooter"', '</footer>')):
                self.assertEqual(len({part(html, start, end) for html in pages}), 1, prefix + start)
            self.assertFalse([h for h in pages if '{#' in h or '{%' in h])
            self.assertIn(f'href="{prefix}/products/jetour-t2/"', part(pages[0], '<footer id="siteFooter"', '</footer>'))

    def test_empty_database(self):
        ProductCategory.objects.all().delete()
        Product.objects.all().delete()
        Dealer.objects.all().delete()
        self.assertEqual(self.client.get('/').status_code, 200)


class ModelPageTests(TestCase):
    def setUp(self):
        self.brand = ProductCategory.objects.create(name='Geely', slug='geely')

    def product(self, slug, **extra):
        return Product.objects.create(title=slug, title_uz=slug, slug=slug, category=self.brand,
                                      main_image='products/main/x.jpg', is_active=True, **extra)

    def html(self, slug, prefix=''):
        response = self.client.get(f'{prefix}/products/{slug}/')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')
        self.assertNotIn('{%', html)
        self.assertNotIn('{#', html)
        return html.replace('\u00a0', ' ')

    def test_trims_without_empty_rows(self):
        car = self.product('ex5')
        ProductTrim.objects.create(product=car, name='PRO', price=363_000_000, dimensions='4740 mm')
        ProductTrim.objects.create(product=car, name='MAX', price=388_000_000)
        ProductParameter.objects.create(product=car, text='Quvvati: 218 o.k.')
        self.product('ex2', slider_price="MAX (236 600 000 so'm)")
        html = self.html('ex5')
        self.assertIn('<strong>363 000 000 so‘mdan</strong>', html)
        self.assertIn('<td>388 000 000 so‘m</td>', html)
        self.assertIn('Gabaritlar', html)
        self.assertNotIn('Transmissiya', html)
        self.assertIn('<span>Quvvati</span><b>218 o.k.</b>', html)
        self.assertIn('<span class="h-car__price">236 600 000 so‘m</span>', html)
        self.assertNotIn('id="gallery"', html)
        self.assertIn('<strong>от 363 000 000 сум</strong>', self.html('ex5', '/ru'))

    def test_trims_from_the_price_text(self):
        self.product('ev', slider_price="PRO (362 800 000 so'm) MAX (381 500 000 so'm)")
        html = self.html('ev')
        self.assertIn('<th scope="col">PRO</th><th scope="col">MAX</th>', html)
        self.assertIn('<td>381 500 000 so‘m</td>', html)

    def test_model_without_data(self):
        html = self.html(self.product('t8').slug)
        self.assertIn('<strong>Narxini so‘rang</strong>', html)
        for part in ('id="narxlar"', 'id="parametrs"', 'id="gallery"', 'class="p-facts"'):
            self.assertNotIn(part, html)


class DealersMapTests(TestCase):
    def test_every_region_is_drawn_once(self):
        self.assertEqual(set(PATHS), {key for key, _label in DEALER_REGION_CHOICES})
        for names in RINGS.values():   # a ring that does not close would leave a hole in the map
            ends = [ARCS[n.lstrip('-')][::-1 if n.startswith('-') else 1] for n in names.split()]
            self.assertEqual(ends[-1][-1], ends[0][0])

    def test_pins_come_from_the_admin_coordinates(self):
        near = Dealer.objects.create(name='Autoliga Yunusobod', region='toshkent-shahri', latitude='41.375042', longitude='69.287543')
        Dealer.objects.create(name='Autoliga Olmaliq', region='toshkent-viloyati', latitude='40.894709', longitude='69.594270')
        Dealer.objects.create(name='No place', region='buxoro')
        Dealer.objects.create(name='Swapped', region='navoiy', latitude='65.38', longitude='40.10')
        for prefix in ('', '/ru', '/en'):
            html = self.client.get(f'{prefix}/dealers/').content.decode('utf-8')
            self.assertEqual(html.count(f'data-pin="{near.pk}"'), 2)          # country and phone view
            self.assertEqual(html.count('data-pin="'), 4)                      # no pin without real coordinates
            self.assertEqual(html.count('<article class="d-card"'), 4)
            self.assertIn(f'id="dealer-{near.pk}"', html)
            for gone in ('countrymap', 'simplemaps', 'libs.min.js', '{%', '{#'):
                self.assertNotIn(gone, html)
            self.assertEqual(self.client.get(f'{prefix}/dealers/{near.pk}/').status_code, 200)

    def test_without_dealers(self):
        html = self.client.get('/dealers/').content.decode('utf-8')
        self.assertIn('Hozircha diler markazlari yo‘q.', html)
        self.assertNotIn('uz-regions', html)
