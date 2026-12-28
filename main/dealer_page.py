# main/dealer_page.py
"""Texts and the map of the showroom pages (dealers.html, dealer_detail.html). The dealers come from the admin."""

from .dealer_info import region_label
from .home_page import TEXTS as HOME_TEXTS
from .uz_map import ARAL_PATH, HEIGHT, PATHS, WIDTH, project

TEXTS = {
    'uz': {
        'home': 'Bosh sahifa', 'crumbs': 'Sahifa yo‘li', 'dealers_h1': 'Autoliga rasmiy dilerlari', 'dealers_crumb': 'Dilerlar',
        'dealers_lead': 'Eng yaqin salonni tanlang, manzilni oching yoki qo‘ng‘iroq qiling.',
        'map_label': 'O‘zbekiston xaritasida Autoliga salonlari', 'no_dealers': 'Hozircha diler markazlari yo‘q.',
        'gallery': 'Fotogalereya', 'about_us': 'Biz haqimizda', 'our_team': 'Bizning jamoa', 'on_map': 'Xaritada',
        'all_dealers': 'Barcha dilerlar', 'prev': 'Oldingi rasm', 'next': 'Keyingi rasm',
    },
    'ru': {
        'home': 'Главная', 'crumbs': 'Навигация', 'dealers_h1': 'Официальные дилеры Autoliga', 'dealers_crumb': 'Дилеры',
        'dealers_lead': 'Выберите ближайший салон, откройте маршрут или позвоните.',
        'map_label': 'Салоны Autoliga на карте Узбекистана', 'no_dealers': 'Дилерских центров пока нет.',
        'gallery': 'Фотогалерея', 'about_us': 'О нас', 'our_team': 'Наша команда', 'on_map': 'На карте',
        'all_dealers': 'Все дилеры', 'prev': 'Предыдущее фото', 'next': 'Следующее фото',
    },
    'en': {
        'home': 'Home', 'crumbs': 'Breadcrumb', 'dealers_h1': 'Autoliga official dealers', 'dealers_crumb': 'Dealers',
        'dealers_lead': 'Choose the nearest showroom, get directions or call.',
        'map_label': 'Autoliga showrooms on the map of Uzbekistan', 'no_dealers': 'There are no dealer centers yet.',
        'gallery': 'Photo gallery', 'about_us': 'About us', 'our_team': 'Our team', 'on_map': 'On the map',
        'all_dealers': 'All dealers', 'prev': 'Previous photo', 'next': 'Next photo',
    },
}
# About how wide each map is drawn, in CSS px: pins and names are sized so that they look the same in both
DESKTOP_PX, PHONE_PX = 680, 350
ZOOM_ASPECT = 1.25


def page_texts(lang):
    lang = lang if lang in TEXTS else 'uz'
    return {**HOME_TEXTS[lang], **TEXTS[lang]}


def zoom_box(points):
    """(x, y, width, height) around the pins for phones: the whole country would leave them too small to tap."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    width = max(max(xs) - min(xs) + 190, (max(ys) - min(ys) + 130) * ZOOM_ASPECT, 320)
    height = width / ZOOM_ASPECT
    if width >= WIDTH or height >= HEIGHT:
        return 0, 0, WIDTH, HEIGHT
    x = min(max((min(xs) + max(xs) - width) / 2, 0), WIDTH - width)
    y = min(max((min(ys) + max(ys) - height) / 2, 0), HEIGHT - height)
    return x, y, width, height


def _overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def draw_view(css_class, box, px, pins):
    """One drawing. A name goes right of its pin, else left; without room on both sides only the pin stays."""
    x0, y0, width, height = box
    scale = width / px
    spots = [((p['x'] - x0) / scale, (p['y'] - y0) / scale) for p in pins]
    taken = [(x - 12, y - 30, x + 12, y) for x, y in spots]
    out = []
    for i, (pin, (x, y)) in enumerate(zip(pins, spots)):
        size, side = len(pin['name']) * 8.4 + 6, ''
        for name, left in (('right', x + 15), ('left', x - 15 - size)):
            label = (left, y - 26, left + size, y - 6)
            if left >= 0 and left + size <= px and not any(_overlap(label, t) for j, t in enumerate(taken) if j != i):
                side = name
                taken.append(label)
                break
        out.append({**pin, 'side': side})
    return {'css': css_class, 'box': ' '.join(f'{v:.1f}' for v in box), 'scale': f'{scale:.3f}', 'pins': out}


def dealers_map(cards, lang):
    """Regions (those with a dealer marked) and the pins; None when no dealer has coordinates."""
    pins = []
    for card in cards:
        if card['lat'] is None or card['lng'] is None:
            continue
        x, y = project(card['lng'], card['lat'])
        if 0 <= x <= WIDTH and 0 <= y <= HEIGHT:   # mistyped coordinates must not break the drawing
            pins.append({'id': card['id'], 'name': card['short_name'], 'x': round(x, 1), 'y': round(y, 1)})
    if not pins:
        return None
    active = {card['region'] for card in cards}
    return {
        'regions': [{'key': key, 'path': path, 'name': region_label(key, lang), 'active': key in active} for key, path in PATHS.items()],
        'aral': ARAL_PATH,
        'views': [draw_view('d-map--full', (0, 0, WIDTH, HEIGHT), DESKTOP_PX, pins),
                  draw_view('d-map--zoom', zoom_box([(p['x'], p['y']) for p in pins]), PHONE_PX, pins)],
    }
