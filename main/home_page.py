# main/home_page.py
"""
Data and texts of the redesigned home page (templates/main/home.html). Read-only: every
value comes from the admin (brands, models, trims, dealers), except KNOWN_FUEL and the
brand photos in static/images/home/ (<brand>.webp, <brand>-m.webp for phones, about.webp).

* Price: the lowest active trim price, else the lowest sum written in "Цена для слайдера",
  else "price on request".
* Fuel: read from the model's own card specs / trims, else from the maker's designation in
  the name (EV, EM-i, DM), else KNOWN_FUEL (models whose admin card has no fuel yet).
  Unknown stays empty; the fuel filter appears only when it is
  known for every model, so a filter never hides a car just because a field is empty.
"""

import re
from functools import lru_cache

from django.contrib.staticfiles import finders
from django.db.models import Prefetch
from django.templatetags.static import static

from .dealer_info import dealer_card
from .models import Dealer, Product, ProductCategory, ProductTrim, REGION_CHOICES

TEXTS = {
    'uz': {
        'filters': 'Filtrlar', 'filter_title': 'Avtomobil tanlash', 'show': 'Ko‘rsatish', 'compare': 'Solishtirish',
        'compare_models': 'Modellarni solishtirish', 'compare_title': 'Avtomobillarni solishtirish', 'trim': 'Komplektatsiya',
        'difference': 'Narx farqi', 'both': 'Ikkalasini bir tashrifda ko‘rish', 'catalog_short': 'Avtomobillar',
        'see_salon': 'Salonni ko‘rish', 'book_drive': 'Test-drayvga yozilish', 'service': 'Servisga yozilish', 'pickup': 'Pikap',
        'price': 'Narxi', 'remove': 'Olib tashlash',
        'about2': 'Geely, Jetour, Soueast va JAC orasida tanlayapsizmi? Ikki modelni solishtirib, bitta ariza qoldiring. Xariddan keyin shu yerning o‘zida servisga yozilish mumkin.',
        'tagline': 'Avtosalonlar tarmog‘i', 'menu': 'Menyu', 'open_menu': 'Menyuni ochish', 'close': 'Yopish',
        'language': 'Sayt tili', 'callback': 'Qo‘ng‘iroq buyurtma qilish', 'call_me': 'Qo‘ng‘iroq kutaman',
        'call': 'Qo‘ng‘iroq', 'dealers': 'Salonlar', 'cars': 'Avtomobillar', 'news': 'Yangiliklar', 'team': 'Jamoa',
        'test_drive': 'Test-drayv', 'contact': 'Bog‘lanish', 'choose_brand': 'Markani tanlang',
        'models': 'ta model', 'from_before': '', 'from_after': 'dan', 'mln': 'mln so‘m', 'sum': 'so‘m',
        'on_request': 'Narxini so‘rang', 'all_cars': 'Barcha avtomobillar', 'by_budget': 'Budjet bo‘yicha',
        'salons_title': 'Autoliga salonlari', 'addresses': 'Manzillar', 'route': 'Yo‘nalish', 'photos': 'ta rasm',
        'catalog_title': 'Avtomobillar va narxlar', 'all_brands': 'Barcha markalar', 'budget': 'Budjet',
        'any_price': 'Istalgan narx', 'up_to_before': '', 'up_to_after': 'gacha', 'fuel': 'Dvigatel', 'any_fuel': 'Barchasi',
        'petrol': 'Benzin', 'hybrid': 'Gibrid', 'electric': 'Elektro', 'diesel': 'Dizel',
        'budget_note': 'Budjet tanlanganda narxi ko‘rsatilgan modellar chiqadi.', 'reset': 'Tozalash',
        'nothing': 'Bu shartlarga mos model topilmadi.', 'ask': 'Mavjudligini bilish', 'more': 'Batafsil',
        'show_all': 'Barcha modellarni ko‘rsatish', 'about_title': 'Autoliga avtosalonlar tarmog‘i',
        'about': 'Avtomobil tanlashdan xaridgacha, texnik xizmatdan ta’mirlashgacha yoningizdamiz. Modellarni ko‘rib chiqing, test-drayvga yoziling yoki raqamingizni qoldiring, menejer o‘zi qo‘ng‘iroq qiladi.',
        'news_title': 'Yangiliklar', 'all_news': 'Barcha yangiliklar', 'reviews_title': 'Mijozlarimiz fikrlari',
        'name': 'Ismingiz', 'region': 'Viloyat', 'choose_region': 'Viloyatni tanlang', 'phone': 'Telefon raqami',
        'message': 'Izoh (ixtiyoriy)', 'send': 'Yuborish', 'sending': 'Yuborilmoqda…',
        'agree': 'Yuborish orqali siz quyidagiga rozilik bildirasiz:', 'privacy': 'Maxfiylik siyosati', 'terms': 'Foydalanish shartlari',
        'ok': 'Rahmat! Arizangiz qabul qilindi, tez orada qo‘ng‘iroq qilamiz.',
        'bad_phone': 'Telefon raqamini to‘liq kiriting.', 'error': 'Yuborib bo‘lmadi. Qayta urinib ko‘ring yoki bizga qo‘ng‘iroq qiling.',
        'rights': 'Barcha huquqlar himoyalangan', 'model_field': 'Model',
    },
    'ru': {
        'filters': 'Фильтры', 'filter_title': 'Подбор автомобиля', 'show': 'Показать', 'compare': 'Сравнить',
        'compare_models': 'Сравнить модели', 'compare_title': 'Сравнение автомобилей', 'trim': 'Комплектация',
        'difference': 'Разница в цене', 'both': 'Посмотреть обе за один визит', 'catalog_short': 'Автомобили',
        'see_salon': 'Посмотреть салон', 'book_drive': 'Запись на тест-драйв', 'service': 'Запись на сервис', 'pickup': 'Пикап',
        'price': 'Цена', 'remove': 'Убрать',
        'about2': 'Выбираете между Geely, Jetour, Soueast и JAC? Сравните две модели и оставьте одну заявку. После покупки здесь же можно записаться на сервис.',
        'tagline': 'Сеть автосалонов', 'menu': 'Меню', 'open_menu': 'Открыть меню', 'close': 'Закрыть',
        'language': 'Язык сайта', 'callback': 'Заказать звонок', 'call_me': 'Перезвоните мне',
        'call': 'Позвонить', 'dealers': 'Салоны', 'cars': 'Автомобили', 'news': 'Новости', 'team': 'Команда',
        'test_drive': 'Тест-драйв', 'contact': 'Контакты', 'choose_brand': 'Выберите марку',
        'models': '', 'from_before': 'от ', 'from_after': '', 'mln': 'млн сум', 'sum': 'сум',
        'on_request': 'Цена по запросу', 'all_cars': 'Все автомобили', 'by_budget': 'По бюджету',
        'salons_title': 'Салоны Autoliga', 'addresses': 'Адреса', 'route': 'Маршрут', 'photos': 'фото',
        'catalog_title': 'Автомобили и цены', 'all_brands': 'Все марки', 'budget': 'Бюджет',
        'any_price': 'Любая цена', 'up_to_before': 'до ', 'up_to_after': '', 'fuel': 'Двигатель', 'any_fuel': 'Все',
        'petrol': 'Бензин', 'hybrid': 'Гибрид', 'electric': 'Электро', 'diesel': 'Дизель',
        'budget_note': 'При выборе бюджета показываем модели с указанной ценой.', 'reset': 'Сбросить',
        'nothing': 'Под эти условия моделей не нашлось.', 'ask': 'Узнать наличие', 'more': 'Подробнее',
        'show_all': 'Показать все модели', 'about_title': 'Сеть автосалонов Autoliga',
        'about': 'Мы рядом на каждом этапе: от выбора автомобиля до покупки, от техобслуживания до ремонта. Посмотрите модели, запишитесь на тест-драйв или оставьте номер, и менеджер перезвонит.',
        'news_title': 'Новости', 'all_news': 'Все новости', 'reviews_title': 'Отзывы наших клиентов',
        'name': 'Ваше имя', 'region': 'Область', 'choose_region': 'Выберите область', 'phone': 'Номер телефона',
        'message': 'Комментарий (необязательно)', 'send': 'Отправить', 'sending': 'Отправляем…',
        'agree': 'Отправляя форму, вы соглашаетесь с документом:', 'privacy': 'Политика конфиденциальности', 'terms': 'Условия использования',
        'ok': 'Спасибо! Заявка принята, скоро перезвоним.',
        'bad_phone': 'Введите номер телефона полностью.', 'error': 'Не удалось отправить. Попробуйте ещё раз или позвоните нам.',
        'rights': 'Все права защищены', 'model_field': 'Модель',
    },
    'en': {
        'filters': 'Filters', 'filter_title': 'Find a car', 'show': 'Show', 'compare': 'Compare',
        'compare_models': 'Compare models', 'compare_title': 'Compare cars', 'trim': 'Trim',
        'difference': 'Price difference', 'both': 'See both in one visit', 'catalog_short': 'Cars',
        'see_salon': 'View showroom', 'book_drive': 'Book a test drive', 'service': 'Book a service', 'pickup': 'Pickup',
        'price': 'Price', 'remove': 'Remove',
        'about2': 'Choosing between Geely, Jetour, Soueast and JAC? Compare two models and send one request. After the purchase you can book a service here too.',
        'tagline': 'Car dealership network', 'menu': 'Menu', 'open_menu': 'Open menu', 'close': 'Close',
        'language': 'Site language', 'callback': 'Request a call', 'call_me': 'Call me back',
        'call': 'Call', 'dealers': 'Showrooms', 'cars': 'Cars', 'news': 'News', 'team': 'Team',
        'test_drive': 'Test drive', 'contact': 'Contacts', 'choose_brand': 'Choose a brand',
        'models': '', 'from_before': 'from ', 'from_after': '', 'mln': 'mln UZS', 'sum': 'UZS',
        'on_request': 'Price on request', 'all_cars': 'All cars', 'by_budget': 'By budget',
        'salons_title': 'Autoliga showrooms', 'addresses': 'Addresses', 'route': 'Directions', 'photos': 'photos',
        'catalog_title': 'Cars and prices', 'all_brands': 'All brands', 'budget': 'Budget',
        'any_price': 'Any price', 'up_to_before': 'up to ', 'up_to_after': '', 'fuel': 'Engine', 'any_fuel': 'All',
        'petrol': 'Petrol', 'hybrid': 'Hybrid', 'electric': 'Electric', 'diesel': 'Diesel',
        'budget_note': 'With a budget selected, only models with a listed price are shown.', 'reset': 'Reset',
        'nothing': 'No models match these filters.', 'ask': 'Check availability', 'more': 'Details',
        'show_all': 'Show all models', 'about_title': 'Autoliga dealership network',
        'about': 'We are with you at every step: from choosing a car to buying it, from maintenance to repair. Browse the models, book a test drive or leave your number and a manager will call you back.',
        'news_title': 'News', 'all_news': 'All news', 'reviews_title': 'Customer reviews',
        'name': 'Your name', 'region': 'Region', 'choose_region': 'Select a region', 'phone': 'Phone number',
        'message': 'Comment (optional)', 'send': 'Send', 'sending': 'Sending…',
        'agree': 'By sending this form you agree to the', 'privacy': 'Privacy policy', 'terms': 'Terms of use',
        'ok': 'Thank you! Your request has been received, we will call you soon.',
        'bad_phone': 'Please enter the full phone number.', 'error': 'Could not send. Please try again or call us.',
        'rights': 'All rights reserved', 'model_field': 'Model',
    },
}

# Labels of ContactForm.region; the submitted value is always the uz one (REGION_CHOICES)
REGION_NAMES = {
    'ru': ['Город Ташкент', 'Андижанская область', 'Бухарская область', 'Ферганская область', 'Джизакская область',
           'Хорезмская область', 'Наманганская область', 'Навоийская область', 'Кашкадарьинская область',
           'Самаркандская область', 'Сырдарьинская область', 'Сурхандарьинская область', 'Ташкентская область',
           'Республика Каракалпакстан'],
    'en': ['Tashkent City', 'Andijan Region', 'Bukhara Region', 'Fergana Region', 'Jizzakh Region', 'Khorezm Region',
           'Namangan Region', 'Navoi Region', 'Kashkadarya Region', 'Samarkand Region', 'Syrdarya Region',
           'Surkhandarya Region', 'Tashkent Region', 'Republic of Karakalpakstan'],
}

HOURS_RE = re.compile(r'(\d{1,2}:\d{2})\s*[-–—]\s*(\d{1,2}:\d{2})')
BUDGET_STEP = 50_000_000
VISIBLE_CARS = 6
PRICE_RE = re.compile(r'\d{1,4}(?:[ \u00a0.,]?\d{3}){2}(?!\d)')
FUEL_WORDS = (
    ('hybrid', re.compile(r'gibrid|hybrid|гибрид|\bdht\b|\bphev\b|\bhev\b', re.I)),
    ('electric', re.compile(r'elektr|electric|электр', re.I)),
    ('petrol', re.compile(r'benzin|petrol|gasoline|бензин', re.I)),
    ('diesel', re.compile(r'dizel|diesel|дизел', re.I)),
)
FUEL_NAMES = (('hybrid', re.compile(r'\bEM-i\b|\bDM(?:-i)?\b', re.I)), ('electric', re.compile(r'\bEV\b', re.I)))


# Used only while the model's own specs in the admin don't name the fuel
KNOWN_FUEL = {
    'monjaro': 'petrol', 'emgrand': 'petrol', 'geely-ex2': 'electric', 'jetour-t1': 'petrol', 'jetour-t2': 'petrol',
    'jetour-x50': 'petrol', 'jetour-x70': 'petrol', 'jetour-dashing': 'petrol', 'soueast-s06': 'petrol',
    'soueast-s07': 'petrol', 'soueast-s09': 'petrol', 'jac-t8': 'pickup',
}


@lru_cache(maxsize=None)
def has_static(path):
    return bool(finders.find(path))


def home_photo(name):
    """{'src', 'src_m'} of static/images/home/<name>.webp; None while the file isn't there."""
    path, path_m = f'images/home/{name}.webp', f'images/home/{name}-m.webp'
    if not has_static(path):
        return None
    return {'src': static(path), 'src_m': static(path_m) if has_static(path_m) else static(path)}


def interleave(cars):
    """One car of each brand in turn, priced ones first, so the first screen shows every brand."""
    groups = {}
    for car in sorted(cars, key=lambda c: c['price'] is None):
        groups.setdefault(car['brand'], []).append(car)
    order = sorted(groups.values(), key=lambda g: g[0]['price'] is None)
    return [g[i] for i in range(max(map(len, order), default=0)) for g in order if i < len(g)]


def ru_plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return one
    return few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many


def models_label(n, lang, texts):
    if lang == 'ru':
        return f"{n} {ru_plural(n, 'модель', 'модели', 'моделей')}"
    if lang == 'en':
        return f"{n} model{'' if n == 1 else 's'}"
    return f"{n} {texts['models']}"


def text_prices(text):
    """"COMFORT (442 000 000 сум) LUXURY (512 200 000)" -> [442000000, 512200000]"""
    return [int(re.sub(r'\D', '', m)) for m in PRICE_RE.findall(text or '')]


def millions(price):
    """236600000 -> "236,6", 247000000 -> "247\""""
    return f"{price / 1_000_000:.1f}".rstrip('0').rstrip('.').replace('.', ',')


def product_prices(product):
    return sorted({t.price for t in product.active_trims if t.price}) or sorted(set(text_prices(product.slider_price)))


def product_fuel(product):
    texts = [s.value for s in product.card_specs.all()] + [product.slider_fuel_consumption]
    for trim in product.active_trims:
        texts += [trim.engine, trim.fuel_consumption]
    joined = ' | '.join(t for t in texts if t)
    for key, pattern in FUEL_WORDS:
        if pattern.search(joined):
            return key
    for key, pattern in FUEL_NAMES:
        if pattern.search(product.title or ''):
            return key
    return KNOWN_FUEL.get(product.slug, '')


def home_catalog(lang):
    """{'brands': [...], 'cars': [...], 'budgets': [...], 'fuels': [...]} for the home page."""
    t = TEXTS.get(lang, TEXTS['uz'])
    trims = Prefetch('trims', queryset=ProductTrim.objects.filter(is_active=True), to_attr='active_trims')
    products = (Product.objects.filter(is_active=True, category__is_active=True)
                .select_related('category').prefetch_related(trims, 'card_specs')
                .order_by('-is_featured', '-slider_order', 'category__order', 'order', 'title'))
    cars, by_brand = [], {}
    for product in products:
        prices = product_prices(product)
        low = prices[0] if prices else None
        fuel = product_fuel(product)
        car = {
            'title': product.display_name, 'slug': product.slug, 'url': product.get_absolute_url(),
            'brand': product.category.slug, 'image': product.card_image or product.main_image,
            'alt': product.image_alt, 'fuel': fuel, 'fuel_label': t.get(fuel, ''), 'price': low,
            'price_text': f"{low:,}".replace(',', ' ') if low else '', 'price_from': len(prices) > 1,
            'trims': [{'name': tr.name, 'price': tr.price} for tr in product.active_trims if tr.price],
        }
        cars.append(car)
        by_brand.setdefault(product.category_id, []).append(car)

    brands = []
    for category in ProductCategory.objects.filter(is_active=True, pk__in=by_brand).order_by('order', 'name'):
        own = by_brand[category.pk]
        prices = [c['price'] for c in own if c['price']]
        brands.append({
            'name': category.name, 'slug': category.slug, 'url': category.get_absolute_url(), 'icon': category.icon,
            'image': own[0]['image'], 'count_label': models_label(len(own), lang, t),
            'price_mln': millions(min(prices)) if prices else '', 'photo': home_photo(category.slug),
        })

    cars = interleave(cars)
    priced = [c['price'] for c in cars if c['price']]
    budgets = []
    if priced:
        step = -(-min(priced) // BUDGET_STEP) * BUDGET_STEP
        while True:
            budgets.append({'value': step, 'mln': millions(step)})
            if step >= max(priced):
                break
            step += BUDGET_STEP
    fuels = []
    if cars and all(c['fuel'] for c in cars):
        fuels = [{'key': k, 'label': t[k]} for k in ('petrol', 'hybrid', 'electric', 'diesel') if any(c['fuel'] == k for c in cars)]
    return {'brands': brands, 'cars': cars, 'budgets': budgets, 'fuels': fuels if len(fuels) > 1 else [], 'visible': VISIBLE_CARS}


def home_dealers(lang):
    dealers = []
    for dealer in Dealer.objects.filter(is_active=True).prefetch_related('images').order_by('order', 'name'):
        card = dealer_card(dealer, lang)
        images = list(dealer.images.all())
        hours = HOURS_RE.findall(card.get('working_hours') or '')
        card['hours'] = f'{hours[0][0]} – {hours[0][1]}' if len(hours) == 1 else card.get('working_hours')
        card['short_name'] = re.sub(r'^\s*(autoliga|автолига)\s+', '', card['name'], flags=re.I)
        card.update(photo=images[0].image if images else None, photo_count=len(images))
        dealers.append(card)
    return dealers


def home_regions(lang):
    values = [value for value, _label in REGION_CHOICES]
    return list(zip(values, REGION_NAMES.get(lang, values)))
