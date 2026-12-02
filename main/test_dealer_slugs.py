"""Dealer slug URLs /dealers/<slug>/, the 301 from the id URL, slug history and every place that links a dealer.

Lives outside main/tests/ because main/tests/__init__.py does not import (broken encoding).
Run: manage.py test main.test_dealer_slugs"""
import json
import re

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import translation

from main.models import BranchManager, Dealer, Product, Redirect

PREFIX = {'uz': '', 'ru': '/ru', 'en': '/en'}


def dealer(name, slug=None, **extra):
    return Dealer.objects.create(
        name=name, name_uz=name, name_ru=name, name_en=name, region='toshkent-shahri', slug=slug,
        address='Amir Temur 1', address_uz='Amir Temur 1', phone='+998 71 200 00 00', is_active=True, **extra)


def json_ld(page):
    out = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        data = json.loads(block)
        for item in (data.get('@graph', [data]) if isinstance(data, dict) else data):
            out.append(item)
    return out


class DealerSlugTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.slugged = dealer('Jetour Yunusobod', slug='jetour-yunusobod')
        cls.plain = dealer('Geely Chilonzor')                       # no slug: keeps /dealers/<id>/
        # photo is a required field (the dealer page prints photo.url)
        BranchManager.objects.create(full_name='A. Manager', dealer=cls.slugged, photo='team/managers/a.jpg', is_active=True)

    def setUp(self):
        cache.clear()

    def get(self, url, status=200):
        r = self.client.get(url)
        self.assertEqual(r.status_code, status, url)
        return r

    # -- URLs
    def test_get_absolute_url(self):
        # reverse() follows the active language (a /ru/ request gives /ru/...): pin uz here
        with translation.override('uz'):
            self.assertEqual(self.slugged.get_absolute_url(), '/dealers/jetour-yunusobod/')
            self.assertEqual(self.plain.get_absolute_url(), f'/dealers/{self.plain.pk}/')
        with translation.override('ru'):
            self.assertEqual(self.slugged.get_absolute_url(), '/ru/dealers/jetour-yunusobod/')

    def test_slug_urls_in_every_language(self):
        for lang, pre in PREFIX.items():
            with self.subTest(lang=lang):
                page = self.get(f'{pre}/dealers/jetour-yunusobod/').content.decode()
                self.assertIn('Jetour Yunusobod', page)

    def test_id_url_answers_301_to_the_slug_url_in_one_hop(self):
        for pre in PREFIX.values():
            with self.subTest(prefix=pre):
                r = self.get(f'{pre}/dealers/{self.slugged.pk}/?utm_source=x', status=301)
                self.assertEqual(r['Location'], f'{pre}/dealers/jetour-yunusobod/?utm_source=x')
                self.get(r['Location'], status=200)                  # the target is the page itself: one hop

    def test_dealer_without_slug_renders_on_the_id_url(self):
        page = self.get(f'/ru/dealers/{self.plain.pk}/').content.decode()
        self.assertIn('Geely Chilonzor', page)
        self.assertIn(f'<link rel="canonical" href="http://testserver/ru/dealers/{self.plain.pk}/" />', page)

    def test_unknown_slug_and_inactive_dealer_are_404(self):
        self.get('/dealers/no-such-dealer/', status=404)
        Dealer.objects.filter(pk=self.slugged.pk).update(is_active=False)
        self.get('/dealers/jetour-yunusobod/', status=404)
        self.get(f'/dealers/{self.slugged.pk}/', status=404)

    # -- head and structured data
    def test_canonical_and_hreflang(self):
        page = self.get('/ru/dealers/jetour-yunusobod/').content.decode()
        self.assertIn('<link rel="canonical" href="http://testserver/ru/dealers/jetour-yunusobod/" />', page)
        for lang, pre in PREFIX.items():
            self.assertIn(f'<link rel="alternate" hreflang="{lang}" href="http://testserver{pre}/dealers/jetour-yunusobod/" />', page)
        self.assertIn('<link rel="alternate" hreflang="x-default" href="http://testserver/dealers/jetour-yunusobod/" />', page)
        self.assertNotIn(f'/dealers/{self.slugged.pk}/', page)

    def test_breadcrumb_and_auto_dealer_url(self):
        items = json_ld(self.get('/en/dealers/jetour-yunusobod/').content.decode())
        crumbs = next(i for i in items if i.get('@type') == 'BreadcrumbList')['itemListElement']
        self.assertEqual(crumbs[-1]['item'], 'http://testserver/en/dealers/jetour-yunusobod/')
        dealer_ld = next(i for i in items if i.get('@type') == 'AutoDealer')
        self.assertEqual(dealer_ld['url'], 'http://testserver/en/dealers/jetour-yunusobod/')

    def test_dealer_list_links_and_json_ld(self):
        page = self.get('/dealers/').content.decode()
        self.assertIn('href="/dealers/jetour-yunusobod/"', page)
        self.assertIn(f'href="/dealers/{self.plain.pk}/"', page)
        self.assertNotIn(f'/dealers/{self.slugged.pk}/', page)
        urls = {i['name']: i['url'] for i in json_ld(page) if i.get('@type') == 'AutoDealer'}
        self.assertEqual(urls['Jetour Yunusobod'], 'http://testserver/dealers/jetour-yunusobod/')
        self.assertEqual(urls['Geely Chilonzor'], f'http://testserver/dealers/{self.plain.pk}/')

    def test_sitemap_locations(self):
        xml = self.get('/sitemap.xml').content.decode()
        for pre in PREFIX.values():
            self.assertIn(f'<loc>http://testserver{pre}/dealers/jetour-yunusobod/</loc>', xml)
            self.assertIn(f'<loc>http://testserver{pre}/dealers/{self.plain.pk}/</loc>', xml)
        self.assertNotIn(f'/dealers/{self.slugged.pk}/', xml)

    # -- slug history
    def test_slug_change_creates_a_redirect_and_keeps_one_hop(self):
        d = Dealer.objects.get(pk=self.slugged.pk)
        d.slug = 'jetour-yunusobod-markaz'
        d.save()
        row = Redirect.objects.get(old_path='/dealers/jetour-yunusobod/')
        self.assertEqual((row.target_url, row.is_active, row.is_automatic), ('/dealers/jetour-yunusobod-markaz/', True, True))
        self.assertIsNone(row.target_product_id)
        r = self.get('/ru/dealers/jetour-yunusobod/?utm_source=x', status=301)
        self.assertEqual(r['Location'], '/ru/dealers/jetour-yunusobod-markaz/?utm_source=x')
        # a second change: the oldest URL goes straight to the newest one
        d.slug = 'yunusobod'
        d.save()
        self.assertEqual(self.get('/dealers/jetour-yunusobod/', status=301)['Location'], '/dealers/yunusobod/')
        self.assertEqual(self.get('/dealers/jetour-yunusobod-markaz/', status=301)['Location'], '/dealers/yunusobod/')
        # back to the first slug: no loop, the page is live again
        d.slug = 'jetour-yunusobod'
        d.save()
        self.assertFalse(Redirect.objects.filter(old_path='/dealers/jetour-yunusobod/').exists())
        self.get('/dealers/jetour-yunusobod/', status=200)
        self.assertEqual(self.get('/dealers/yunusobod/', status=301)['Location'], '/dealers/jetour-yunusobod/')

    def test_clearing_the_slug_redirects_to_the_id_url(self):
        d = Dealer.objects.get(pk=self.slugged.pk)
        d.slug = ''
        d.save()
        self.assertIsNone(Dealer.objects.get(pk=d.pk).slug)
        self.assertEqual(self.get('/dealers/jetour-yunusobod/', status=301)['Location'], f'/dealers/{d.pk}/')
        self.get(f'/dealers/{d.pk}/', status=200)

    def test_no_redirect_for_a_first_slug_or_a_new_dealer(self):
        d = Dealer.objects.get(pk=self.plain.pk)
        d.slug = 'geely-chilonzor'
        d.save()
        dealer('New One', slug='new-one')
        self.assertFalse(Redirect.objects.exists())                  # the id URL is handled by the view
        self.assertEqual(self.get(f'/dealers/{d.pk}/', status=301)['Location'], '/dealers/geely-chilonzor/')

    def test_slug_change_keeps_free_url_rows_that_point_to_the_old_url(self):
        # regression (products too): the history row used to be saved empty first, and Redirect.after_save
        # copied that empty target into every row pointing at the old URL
        product = Product.objects.create(title='T1', title_uz='T1', slug='t1', main_image='products/main/x.jpg', is_active=True)
        manual = Redirect.objects.create(old_path='/old-page/', target_url='/products/t1/')
        product.slug = 't1-2026'
        product.save()
        manual.refresh_from_db()
        self.assertEqual((manual.target_url, manual.target_product_id), ('', product.pk))  # now straight to the product
        self.assertEqual(self.get('/old-page/', status=301)['Location'], '/products/t1-2026/')
        self.assertEqual(self.get('/products/t1/', status=301)['Location'], '/products/t1-2026/')

    def test_a_redirect_cannot_hide_a_live_dealer_page(self):
        row = Redirect(old_path='/dealers/jetour-yunusobod/', target_url='/dealers/')
        with self.assertRaises(ValidationError):
            row.full_clean()

    # -- admin validation
    def test_slug_validation(self):
        for bad in ('Jetour-Yunusobod', 'jetour yunusobod', 'jetour_yunusobod', '-jetour', 'jetour-', 'a--b', '12345'):
            with self.subTest(slug=bad), self.assertRaises(ValidationError):
                Dealer(name='X', region='toshkent-shahri', slug=bad).full_clean()
        ok = Dealer(name='X', region='toshkent-shahri', slug='samarqand-1')
        ok.full_clean()
        empty = Dealer(name='Y', region='toshkent-shahri', slug='')
        empty.full_clean()
        self.assertIsNone(empty.slug)                               # blank -> NULL, several dealers may have none
        with self.assertRaises(ValidationError):                    # unique
            Dealer(name='Z', region='toshkent-shahri', slug='jetour-yunusobod').full_clean()

    # -- queries
    def queries(self, url):
        cache.clear()
        with CaptureQueriesContext(connection) as q:
            self.get(url)
        return len(q)

    def test_slug_page_costs_the_same_queries_as_the_id_page(self):
        Dealer.objects.filter(pk=self.plain.pk).update(slug=None)
        BranchManager.objects.create(full_name='B. Manager', dealer=self.plain, photo='team/managers/b.jpg', is_active=True)
        self.assertEqual(self.queries('/dealers/jetour-yunusobod/'), self.queries(f'/dealers/{self.plain.pk}/'))
