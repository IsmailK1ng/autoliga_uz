"""import_trims_from_text and the view_model price_from rule.

Fixtures: the price texts of the 16 live models exactly as autoliga.uz showed them on 2026-12-02
(uz/ru/en). "So‘rov asosida" / "По запросу" / "On request" is the template's text for an empty
slider_price, so those models are stored empty here.
Lives outside main/tests/ because main/tests/__init__.py does not import (broken encoding)."""
import re
import shutil
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from main.management.commands.import_trims_from_text import Skip, parse_text
from main.models import Product, ProductCategory, ProductTrim

LIVE = {
    # slug: (uz, ru, en)
    'jetour-t2': ("COMFORT (442 000 000 so'm) LUXURY (512 200 000 so'm)",
                  'COMFORT (442 000 000 сум) LUXURY (512 200 000 сум)',
                  'COMFORT (442 000 000 sum) LUXURY (512 200 000 sum)'),
    'monjaro': ('LUXURY (508 100 000) FLAGSHIP(530 000 000)',) * 3,
    'jetour-x50': ('Comfort (253 500 000 soʻm) Luxury (273 000 000 soʻm)',
                   'Комфорт (247 000 000 сум) Роскошь (273 000 000 сум)',
                   'Comfort (247 000 000 sum) Luxury (273 000 000 sum)'),
    'jetour-dashing': ("COMFORT (345 800 000 so'm) PREMIUM (377 000 000 so'm)",
                       'COMFORT (345 800 000 сум) PREMIUM (377 000 000 сум)',
                       'COMFORT (345 800 000 sum) PREMIUM (377 000 000 sum)'),
    'soueast-s09': ('403 000 000 sum', '403 000 000 сум', '403 000 000 sum'),
    'soueast-s07': ('351 000 000 sum', '351 000 000 сум', '351 000 000 sum'),
    'soueast-s09-dm': ("451 100 000 so'm", '451 100 000 сум', '451 100 000 sum'),
    'jac-t8': ('', '', ''),
    'soueast-s06': ('', '', ''),
    'soueast-s06-dm': ('', '', ''),
    'jetour-t1': ('COMFORT (386 500 000) PREMIUM(449 500 000)',) * 3,
    'jetour-x70': ('PREMIUM(318 500 000)',) * 3,
    'geely-ex5-ev': ('', '', ''),
    'geely-ex5-em-i': ('PRO (363 000 000) MAX (388 000 000)',) * 3,
    'emgrand': ('FLAGSHIP(246 500 000)',) * 3,
    'geely-ex2': ('MAX (236 600 000)',) * 3,
}

EXPECTED = {
    'jetour-t2': [('COMFORT', 442_000_000), ('LUXURY', 512_200_000)],
    'monjaro': [('LUXURY', 508_100_000), ('FLAGSHIP', 530_000_000)],
    'jetour-dashing': [('COMFORT', 345_800_000), ('PREMIUM', 377_000_000)],
    'jetour-t1': [('COMFORT', 386_500_000), ('PREMIUM', 449_500_000)],
    'jetour-x70': [('PREMIUM', 318_500_000)],
    'geely-ex5-em-i': [('PRO', 363_000_000), ('MAX', 388_000_000)],
    'emgrand': [('FLAGSHIP', 246_500_000)],
    'geely-ex2': [('MAX', 236_600_000)],
}
SKIP_REASON = {
    'jetour-x50': 'prices differ between languages',
    'soueast-s09': 'a price without a trim name',
    'soueast-s07': 'a price without a trim name',
    'soueast-s09-dm': 'a price without a trim name',
    'jac-t8': 'no price text',
    'soueast-s06': 'no price text',
    'soueast-s06-dm': 'no price text',
    'geely-ex5-ev': 'no price text',
}


def seed_live_models():
    brand = ProductCategory.objects.create(name='Brand', slug='brand')
    for slug, (uz, ru, en) in LIVE.items():
        Product.objects.create(title=slug, title_uz=slug, slug=slug, category=brand, main_image='products/main/x.jpg',
                               is_active=True, slider_price=uz, slider_price_uz=uz, slider_price_ru=ru, slider_price_en=en)


def run(*args):
    out = StringIO()
    call_command('import_trims_from_text', *args, stdout=out)
    return out.getvalue()


def trims():
    return sorted((t.product.slug, t.order, t.name, t.price, t.is_active) for t in ProductTrim.objects.select_related('product'))


def ids_in_file(path):
    """{slug: [ids]} plus 'all' from the id file written by --apply."""
    out = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            key, _, ids = line.partition('\t')
            out[key] = [int(i) for i in ids.split(',') if i]
    return out


class ImportTrimsCommandTests(TestCase):
    def setUp(self):
        seed_live_models()
        # --apply writes its id file to the home folder: use a temporary one, never the real home
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        patcher = mock.patch.object(Path, 'home', return_value=self.home)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_apply_prints_and_files_the_ids_of_exactly_the_created_rows(self):
        out = run('--apply')
        db = {slug: list(ProductTrim.objects.filter(product__slug=slug).order_by('id').values_list('id', flat=True))
              for slug in EXPECTED}
        all_ids = sorted(i for ids in db.values() for i in ids)
        self.assertEqual(len(all_ids), sum(len(items) for items in EXPECTED.values()))  # 13
        # printed: per model and all together
        for slug, ids in db.items():
            self.assertRegex(out, rf'(?m)^ +{re.escape(slug)} +created ProductTrim ids: {", ".join(map(str, ids))}$')
        printed = re.search(r'(?m)^ProductTrim ids created: (.*)$', out).group(1)
        self.assertEqual(sorted(int(i) for i in printed.split(', ')), all_ids)
        # the file: its path is printed, it is in the home folder, and it lists the same ids
        path = Path(re.search(r'(?m)^ids file: (.*)$', out).group(1).strip())
        self.assertIn(f'ids of created rows are written to: {path}', out)
        self.assertEqual(path.parent, self.home)
        filed = ids_in_file(path)
        self.assertEqual(sorted(filed.pop('all')), all_ids)
        self.assertEqual(filed, db)
        # those ids are enough to undo exactly these rows
        ProductTrim.objects.filter(id__in=all_ids).delete()
        self.assertFalse(ProductTrim.objects.exists())

    def test_ids_dir_option_and_a_new_file_per_run(self):
        target = self.home / 'elsewhere'
        first = re.search(r'(?m)^ids file: (.*)$', run('--apply', '--ids-dir', str(target))).group(1).strip()
        second = re.search(r'(?m)^ids file: (.*)$', run('--apply', '--ids-dir', str(target))).group(1).strip()
        self.assertEqual(Path(first).parent, target)
        self.assertNotEqual(first, second)                      # never overwritten
        self.assertEqual(len(ids_in_file(first)['all']), sum(len(items) for items in EXPECTED.values()))
        self.assertEqual(ids_in_file(second), {'all': []})     # second run: nothing created, nothing listed

    def test_dry_run_writes_no_file(self):
        out = run()
        self.assertNotIn('ids file', out)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_dry_run_is_the_default_and_writes_nothing(self):
        out = run()
        self.assertIn('DRY RUN', out)
        self.assertFalse(ProductTrim.objects.exists())
        for slug in EXPECTED:
            self.assertRegex(out, rf'(?m)^TRIMS  {re.escape(slug)} ')
        for slug, reason in SKIP_REASON.items():
            self.assertRegex(out, rf'(?m)^SKIP   {re.escape(slug)} +.*{re.escape(reason)}')
        self.assertIn('models with trims proposed: 8, skipped: 8', out)

    def test_apply_creates_exactly_the_written_trims(self):
        run('--apply')
        expected = sorted((slug, i, name, price, True)
                          for slug, items in EXPECTED.items() for i, (name, price) in enumerate(items, start=1))
        self.assertEqual(trims(), expected)

    def test_second_apply_adds_nothing(self):
        run('--apply')
        before = trims()
        out = run('--apply')
        self.assertEqual(trims(), before)
        self.assertIn('trims created: 0', out)
        self.assertRegex(out, r'(?m)^SKIP   monjaro +already has 2 trim\(s\); not touched')

    def test_a_model_with_trims_is_never_touched(self):
        monjaro = Product.objects.get(slug='monjaro')
        ProductTrim.objects.create(product=monjaro, name='Hidden', price=1, is_active=False)
        run('--apply', '--slug', 'monjaro')
        self.assertEqual(list(monjaro.trims.values_list('name', 'price')), [('Hidden', 1)])

    def test_old_price_text_is_kept(self):
        run('--apply')
        self.assertEqual(Product.objects.get(slug='monjaro').slider_price_uz, LIVE['monjaro'][0])


class ParseTextTests(TestCase):
    def test_clear_patterns(self):
        self.assertEqual(parse_text('A1 Plus (1 000 000 000), B (20 000 000 UZS)'),
                         [('A1 Plus', 1_000_000_000), ('B', 20_000_000)])

    def test_skips(self):
        for text, reason in (
            ('', 'no price text'),
            ('403 000 000 sum', 'a price without a trim name'),
            ('COMFORT (386 500 000) and more', 'not in the "NAME (PRICE)" form'),
            ('COMFORT (386 500)', 'implausible price'),
            ('COMFORT (1 000 000 000 $)', 'not in the "NAME (PRICE)" form'),
            ('Narxi: COMFORT (386 500 000)', 'unclear trim name'),
            ('MAX (236 600 000) max (240 000 000)', 'the same trim name twice'),
            ('from 289 900 000 sum', 'not in the "NAME (PRICE)" form'),
        ):
            with self.subTest(text=text), self.assertRaisesRegex(Skip, re.escape(reason)):
                parse_text(text)


class ViewModelPriceFromTests(TestCase):
    def setUp(self):
        brand = ProductCategory.objects.create(name='Jetour', slug='jetour')
        self.product = Product.objects.create(title='T1', title_uz='T1', slug='jetour-t1', category=brand,
                                              main_image='products/main/none.jpg', is_active=True)

    def push(self):
        html = self.client.get('/products/jetour-t1/').content.decode('utf-8')
        return re.search(r"event: 'view_model',(.*?)\}\);", html, re.S).group(1)

    def test_price_from_left_out_without_trim_price(self):
        push = self.push()
        self.assertNotIn('price_from', push)
        self.assertRegex(push, r"car_brand: 'jetour'\s*$")  # no trailing comma

    def test_price_from_present_with_trims(self):
        ProductTrim.objects.create(product=self.product, name='Base', price=389_000_000, is_active=True)
        self.assertRegex(self.push(), r"car_brand: 'jetour',\s*price_from: 389000000\s*$")
