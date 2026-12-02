"""sitemap.xml <lastmod>: dealers = updated_at; the 7 static pages only from real data, never a fixed date.

Lives outside main/tests/ because main/tests/__init__.py does not import (broken encoding).
Run: manage.py test main.test_sitemap_lastmod"""
import re
from datetime import datetime, timezone as dt_timezone

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from main.models import BranchManager, Dealer, News, Product

STATIC = {'home': '/', 'products': '/products/', 'news': '/news/', 'dealers': '/dealers/',
          'contact': '/contact/', 'team': '/team/', 'test_drive': '/test-drive/'}


def at(day):
    return datetime(2026, 11, day, 12, 0, tzinfo=dt_timezone.utc)


class SitemapLastmodTests(TestCase):
    def setUp(self):
        cache.clear()

    def entries(self):
        """{loc: lastmod or None} for every <url> of /sitemap.xml."""
        xml = self.client.get('/sitemap.xml').content.decode()
        out = {}
        for block in re.findall(r'<url>(.*?)</url>', xml, re.S):
            loc = re.search(r'<loc>(.*?)</loc>', block).group(1).replace('http://testserver', '')
            lastmod = re.search(r'<lastmod>(.*?)</lastmod>', block)
            out[loc] = lastmod.group(1) if lastmod else None
        return out

    def static(self, entries, prefix=''):
        return {name: entries[prefix + path] for name, path in STATIC.items()}

    def test_no_data_means_no_lastmod(self):
        e = self.entries()
        for prefix in ('', '/ru', '/en'):
            self.assertEqual(set(self.static(e, prefix).values()), {None}, prefix)

    def test_static_pages_take_the_newest_real_date(self):
        p = Product.objects.create(title='T1', title_uz='T1', slug='t1', main_image='products/main/x.jpg', is_active=True)
        old = Product.objects.create(title='T0', title_uz='T0', slug='t0', main_image='products/main/x.jpg', is_active=False)
        n = News.objects.create(title='N', title_uz='N', slug='n', created_at='2026-11-01', is_active=True)
        d = Dealer.objects.create(name='D', name_uz='D', region='toshkent-shahri', slug='d', is_active=True)
        m = BranchManager.objects.create(full_name='M', dealer=d, photo='team/managers/m.jpg', is_active=True)
        # fix the dates (auto_now / auto_now_add set "now" on save)
        Product.objects.filter(pk=p.pk).update(updated_at=at(10))
        Product.objects.filter(pk=old.pk).update(updated_at=at(28))   # inactive: does not count
        News.objects.filter(pk=n.pk).update(updated_at=at(11))
        Dealer.objects.filter(pk=d.pk).update(updated_at=at(12))
        BranchManager.objects.filter(pk=m.pk).update(created_at=at(14))
        for prefix in ('', '/ru', '/en'):
            s = self.static(self.entries(), prefix)
            self.assertEqual(s, {'home': '2026-11-10', 'products': '2026-11-10', 'news': '2026-11-11',
                                 'dealers': '2026-11-12', 'contact': '2026-11-14', 'team': '2026-11-14',
                                 'test_drive': '2026-11-14'}, prefix)
        # a dealer edit newer than the manager moves contact/team/test_drive
        Dealer.objects.filter(pk=d.pk).update(updated_at=at(20))
        s = self.static(self.entries())
        self.assertEqual((s['dealers'], s['contact'], s['team'], s['test_drive']), ('2026-11-20',) * 4)

    def test_dealer_entries(self):
        d = Dealer.objects.create(name='D', name_uz='D', name_ru='D', name_en='D', region='toshkent-shahri', slug='d', is_active=True)
        never = Dealer.objects.create(name='E', name_uz='E', name_ru='E', name_en='E', region='toshkent-shahri', is_active=True)
        Dealer.objects.filter(pk=d.pk).update(updated_at=at(15))
        Dealer.objects.filter(pk=never.pk).update(updated_at=None)     # as after the migration: never saved since
        e = self.entries()
        for prefix in ('', '/ru', '/en'):
            self.assertEqual(e[f'{prefix}/dealers/d/'], '2026-11-15')
            self.assertIsNone(e[f'{prefix}/dealers/{never.pk}/'])
        self.assertEqual(self.static(e)['dealers'], '2026-11-15')       # NULL rows are ignored by Max()

    def test_saving_a_dealer_sets_updated_at(self):
        d = Dealer.objects.create(name='D', name_uz='D', region='toshkent-shahri', is_active=True)
        self.assertIsNotNone(d.updated_at)

    def test_query_count_does_not_grow_with_items(self):
        def count():
            cache.clear()
            with CaptureQueriesContext(connection) as q:
                self.client.get('/sitemap.xml')
            return len(q)
        Dealer.objects.create(name='D0', name_uz='D0', region='toshkent-shahri', slug='d0', is_active=True)
        first = count()
        for i in range(1, 6):
            Dealer.objects.create(name=f'D{i}', name_uz=f'D{i}', region='toshkent-shahri', slug=f'd{i}', is_active=True)
        self.assertEqual(count(), first)
