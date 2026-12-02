"""Propose ProductTrim rows from the free-text price of a model (Product.slider_price_uz/ru/en).

    python manage.py import_trims_from_text            # dry run (default): prints the plan, writes nothing
    python manage.py import_trims_from_text --apply    # creates the trims; prints their ids and writes them
                                                       # to a new file in the home folder (path printed)
    python manage.py import_trims_from_text --apply --ids-dir D:\backups   # the id file goes there instead
    python manage.py import_trims_from_text --slug jetour-t1 --slug monjaro

Only a text made entirely of items "<TRIM NAME> (<price digits>[ currency])" is used, for example
"COMFORT (386 500 000) PREMIUM(449 500 000)" or "COMFORT (442 000 000 so'm) LUXURY (512 200 000 so'm)".
Rules:
- every non-empty language (uz, ru, en) must parse, and all must give the same prices in the same
  order; the names are taken as written from the first non-empty language (uz first);
- a price is the written digits as an integer in UZS; nothing is rounded, guessed or converted;
- a model that already has any trim (active or not) is never touched, so a second run adds nothing;
- anything else is skipped and listed with the reason.
New trims get order 1, 2, 3 ... as written and is_active=True; the old price text is not changed.
"""
import os
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from main.models import Product, ProductTrim

LANGS = ('uz', 'ru', 'en')
NUMBER = r"\d{1,3}(?:[   ]\d{3})+|\d{4,}"
CURRENCY = r"(?:so['ʻ’‘`]?m|sum|сум|uzs)"
ITEM = re.compile(rf"\s*(?P<name>[^()\d][^()]*?)\s*\(\s*(?P<price>{NUMBER})\s*(?:{CURRENCY})?\s*\)\s*[,;]?", re.I)
PRICE_ONLY = re.compile(rf"^\s*(?:{NUMBER})\s*(?:{CURRENCY})?\.?\s*$", re.I)
NAME = re.compile(r"^[^\W\d_](?:[\w .+\-'ʻ’/]*[\w+.])?$")
MIN_PRICE, MAX_PRICE = 10_000_000, 20_000_000_000  # outside this range the digits are not a car price in UZS


class Skip(Exception):
    pass


def parse_text(text):
    """'A (1 000 000) B(2 000 000)' -> [('A', 1000000), ('B', 2000000)]; raises Skip with the reason."""
    text = ' '.join((text or '').split())
    if not text:
        raise Skip('no price text')
    if PRICE_ONLY.match(text):
        raise Skip('a price without a trim name')
    items, pos = [], 0
    while pos < len(text):
        m = ITEM.match(text, pos)
        if not m or m.end() == pos:
            raise Skip(f'not in the "NAME (PRICE)" form at: "{text[pos:pos + 40]}"')
        name, price = m.group('name').strip(), int(re.sub(r'\D', '', m.group('price')))
        if not NAME.match(name) or len(name) > 100:
            raise Skip(f'unclear trim name "{name}"')
        if not MIN_PRICE <= price <= MAX_PRICE:
            raise Skip(f'implausible price {price} for "{name}"')
        items.append((name, price))
        pos = m.end()
    names = [n.casefold() for n, _ in items]
    if len(set(names)) != len(names):
        raise Skip('the same trim name twice')
    return items


def plan_for(product):
    """Return [(name, price), ...] for the product, or raise Skip."""
    existing = product.trims.count()
    if existing:
        raise Skip(f'already has {existing} trim(s); not touched')
    parsed = {}
    for lang in LANGS:
        text = getattr(product, f'slider_price_{lang}', None)
        if not ' '.join((text or '').split()):
            continue
        try:
            parsed[lang] = parse_text(text)
        except Skip as e:
            raise Skip(f'{lang}: {e}')
    if not parsed:
        raise Skip('no price text')
    first_lang, items = next(iter(parsed.items()))
    prices = [p for _, p in items]
    for lang, other in parsed.items():
        if [p for _, p in other] != prices:
            raise Skip(f'prices differ between languages ({first_lang}: {fmt_prices(prices)}; '
                       f'{lang}: {fmt_prices([p for _, p in other])})')
    return items


def fmt_price(value):
    return f'{value:,}'.replace(',', ' ')


def fmt_prices(prices):
    return ', '.join(fmt_price(p) for p in prices)


class Command(BaseCommand):
    help = 'Propose ProductTrim rows from the free-text model price. Dry run unless --apply.'

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument('--dry-run', action='store_true', help='Print the plan only (the default).')
        mode.add_argument('--apply', action='store_true', help='Create the proposed trims.')
        parser.add_argument('--slug', action='append', default=[], help='Only this model (repeatable).')
        parser.add_argument('--ids-dir', default=None,
                            help='Folder for the file of created ids (--apply). Default: the home folder.')

    def ids_file(self, folder):
        """Create the undo file before anything is written; its name is unique (never overwritten)."""
        folder = Path(folder) if folder else Path.home()
        folder.mkdir(parents=True, exist_ok=True)
        stamp = timezone.localtime().strftime('%Y%m%d-%H%M%S-%f')
        path = folder / f'import_trims_from_text_{stamp}.txt'
        fh = open(path, 'x', encoding='utf-8')
        fh.write('# ProductTrim rows created by import_trims_from_text --apply, '
                 f'{timezone.localtime().isoformat(timespec="seconds")}\n'
                 '# one line per model: <slug> <TAB> <ids>; the last line "all" lists every id.\n'
                 '# undo exactly these rows: python manage.py shell -c '
                 '"from main.models import ProductTrim; ProductTrim.objects.filter(id__in=[<ids>]).delete()"\n')
        fh.flush()
        return path, fh

    def handle(self, *args, apply=False, slug=(), ids_dir=None, **options):
        products = Product.objects.filter(is_active=True).order_by('slug')
        if slug:
            products = products.filter(slug__in=slug)
            missing = sorted(set(slug) - set(products.values_list('slug', flat=True)))
            if missing:
                raise CommandError(f'no active model with slug: {", ".join(missing)}')

        self.stdout.write(('APPLY' if apply else 'DRY RUN (nothing is written; use --apply)') + '\n')
        path = fh = None
        if apply:
            path, fh = self.ids_file(ids_dir)
            self.stdout.write(f'ids of created rows are written to: {path}\n')
        created_ids = []
        try:
            parsed_models, skipped = self.run(products, apply, fh, created_ids)
        finally:  # also on an error: the file then lists every row created before it
            if fh:
                fh.write(f'all\t{",".join(map(str, created_ids))}\n')
                fh.close()
        self.stdout.write(f'\nmodels with trims proposed: {parsed_models}, skipped: {skipped}' +
                          (f', trims created: {len(created_ids)}' if apply else ', trims created: 0 (dry run)'))
        if apply:
            self.stdout.write(f'ProductTrim ids created: {", ".join(map(str, created_ids)) or "none"}')
            self.stdout.write(f'ids file: {path}')

    def run(self, products, apply, fh, created_ids):
        """Print the plan; with apply, create each model's trims in its own transaction and record the ids
        in the file right after the commit. Returns (models with trims, skipped models)."""
        parsed_models = skipped = 0
        for product in products:
            try:
                items = plan_for(product)
            except Skip as e:
                skipped += 1
                self.stdout.write(f'SKIP   {product.slug:28} {e}')
                continue
            parsed_models += 1
            rows = [ProductTrim(product=product, name=name, price=price, order=i, is_active=True)
                    for i, (name, price) in enumerate(items, start=1)]
            self.stdout.write(f'TRIMS  {product.slug:28} ' +
                              ' | '.join(f'{r.order}. {r.name} = {fmt_price(r.price)} UZS (active)' for r in rows))
            if apply:
                with transaction.atomic():
                    locked = Product.objects.select_for_update().get(pk=product.pk)
                    if locked.trims.exists():  # created meanwhile: never add a second set
                        self.stdout.write(f'       {product.slug:28} trims appeared meanwhile; nothing added')
                        continue
                    ids = [r.pk for r in ProductTrim.objects.bulk_create(rows)]
                if None in ids:  # a backend that does not return ids: read them back
                    ids = list(ProductTrim.objects.filter(product=product).order_by('id').values_list('id', flat=True))
                created_ids.extend(ids)
                # after the commit: the file always lists rows that really exist
                fh.write(f'{product.slug}\t{",".join(map(str, ids))}\n')
                fh.flush()
                os.fsync(fh.fileno())
                self.stdout.write(f'       {product.slug:28} created ProductTrim ids: {", ".join(map(str, ids))}')
        return parsed_models, skipped
