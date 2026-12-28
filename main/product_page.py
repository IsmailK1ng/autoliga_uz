# main/product_page.py
"""
Data and texts of the model page (templates/main/product_detail.html). Read-only: every value
comes from the admin. Empty fields never reach the page, so there are no rows of dashes.

* Price: the active trims, else "NAME (PRICE)" pairs written in "Цена для слайдера", else that text as is.
* Key facts: the model's features; without them, power and consumption of the slider (the year is in the H1).
"""

import re

from .home_page import TEXTS as HOME_TEXTS, product_fuel, product_prices, text_prices

TEXTS = {
    'uz': {
        'home': 'Bosh sahifa', 'crumbs': 'Sahifa yo‘li', 'get_price': 'Narxini bilish', 'trims_title': 'Komplektatsiyalar va narxlar',
        'spec': 'Xususiyat', 'engine': 'Dvigatel', 'power': 'Quvvat', 'transmission': 'Transmissiya',
        'fuel_consumption': 'Yoqilg‘i sarfi', 'dimensions': 'Gabaritlar', 'params': 'Parametrlar',
        'other_params': 'Boshqa parametrlar', 'gallery': 'Galereya', 'similar': 'O‘xshash modellar',
        'prev': 'Oldingi rasm', 'next': 'Keyingi rasm',
    },
    'ru': {
        'home': 'Главная', 'crumbs': 'Навигация', 'get_price': 'Узнать цену', 'trims_title': 'Комплектации и цены',
        'spec': 'Характеристика', 'engine': 'Двигатель', 'power': 'Мощность', 'transmission': 'Коробка передач',
        'fuel_consumption': 'Расход топлива', 'dimensions': 'Габариты', 'params': 'Параметры',
        'other_params': 'Другие параметры', 'gallery': 'Галерея', 'similar': 'Похожие модели',
        'prev': 'Предыдущее фото', 'next': 'Следующее фото',
    },
    'en': {
        'home': 'Home', 'crumbs': 'Breadcrumb', 'get_price': 'Get a quote', 'trims_title': 'Trims and prices',
        'spec': 'Specification', 'engine': 'Engine', 'power': 'Power', 'transmission': 'Transmission',
        'fuel_consumption': 'Fuel consumption', 'dimensions': 'Dimensions', 'params': 'Specifications',
        'other_params': 'Other specifications', 'gallery': 'Gallery', 'similar': 'Similar models',
        'prev': 'Previous photo', 'next': 'Next photo',
    },
}
TRIM_FIELDS = ('engine', 'power', 'transmission', 'fuel_consumption', 'dimensions')
OFFER_RE = re.compile(r'([^()]+)\(([^()]+)\)')


def page_texts(lang):
    lang = lang if lang in TEXTS else 'uz'
    return {**HOME_TEXTS[lang], **TEXTS[lang]}


def money(price, t):
    return f"{price:,}".replace(',', '\u00a0') + f"\u00a0{t['sum']}"


def price_label(product, t):
    """"246 500 000 so‘m", "362 800 000 so‘mdan" (several prices), the admin's own text or ''."""
    prices = product_prices(product)
    if not prices:
        return (product.slider_price or '').strip()
    label = money(prices[0], t)
    return f"{t['from_before']}{label}{t['from_after']}" if len(prices) > 1 else label


def offers(product, t):
    """[{'name', 'price', 'trim'}]: the active trims, else the pairs of slider_price."""
    if product.active_trims:
        return [{'name': trim.name, 'price': money(trim.price, t) if trim.price else t['on_request'], 'trim': trim}
                for trim in product.active_trims]
    found = []
    for name, text in OFFER_RE.findall(product.slider_price or ''):
        prices = text_prices(text)
        if prices:
            found.append({'name': name.strip(' ,;/'), 'price': money(prices[0], t), 'trim': None})
    return found


def trim_rows(product_offers, t):
    """Table rows after the price; a field empty in every trim gives no row."""
    rows = []
    for field in TRIM_FIELDS:
        values = [(getattr(o['trim'], field) or '').strip() if o['trim'] else '' for o in product_offers]
        if any(values):
            rows.append({'label': t[field], 'values': [v or '—' for v in values]})
    return rows


def facts(product, t):
    found = [{'text': f.name, 'label': '', 'icon': f.icon.icon if f.icon else None} for f in product.features.all() if f.name][:8]
    if found:
        return found
    slider = (('power', product.slider_power), ('fuel_consumption', product.slider_fuel_consumption))
    return [{'text': value, 'label': t[key], 'icon': None} for key, value in slider if value]


def split_spec(text):
    """"Quvvati: 122 o.k." -> label and value; any other text stays whole."""
    label, sep, value = (text or '').strip().partition(': ')
    if sep and value.strip() and len(label) <= 60:
        return {'label': label.strip(), 'value': value.strip()}
    return {'label': '', 'value': (text or '').strip()}


def spec_groups(product, t):
    groups = {}
    for parameter in product.parameters.all():
        name = parameter.category.name if parameter.category else t['other_params']
        spec = split_spec(parameter.text)
        if spec['value']:
            groups.setdefault(name, []).append(spec)
    return [{'name': name, 'specs': specs} for name, specs in groups.items()]


def related_card(product, t):
    fuel = product_fuel(product)
    return {
        'title': product.display_name, 'url': product.get_absolute_url(), 'image': product.card_image or product.main_image,
        'alt': product.image_alt, 'fuel': fuel, 'fuel_label': t.get(fuel, ''), 'price': price_label(product, t),
    }


def product_page(product, related, t):
    product_offers = offers(product, t)
    return {
        'price': price_label(product, t), 'offers': product_offers, 'trim_rows': trim_rows(product_offers, t),
        'facts': facts(product, t), 'spec_groups': spec_groups(product, t),
        'gallery': [g for g in product.gallery.all() if g.image],
        'related': [related_card(p, t) for p in related],
    }
