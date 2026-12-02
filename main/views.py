# main/views.py

from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import translation
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAdminUser
from django.http import Http404, HttpResponsePermanentRedirect, HttpResponseRedirect
from django.core.validators import slug_re
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.utils.html import strip_tags
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.throttling import AnonRateThrottle
from .models import ( TelegramUser,
    News, ContactForm, JobApplication, Vacancy, Product, ProductCategory, ProductTrim,
    Dealer, DealerImage, Review, TestDriveRequest, BranchManager
)
from .serializers import (
    NewsSerializer, ContactFormSerializer, JobApplicationSerializer,
    ProductCardSerializer, ProductDetailSerializer, ProductCategorySerializer,
    ReviewListSerializer, ReviewCreateSerializer, TestDriveSerializer,
    VacancySerializer
)
from django.utils import timezone
import logging
import json
from django.db.models import Prefetch, prefetch_related_objects
from .dealer_info import dealer_card, group_by_region, map_embed_url
from .images import image_info
from .language import object_languages
from .redirects import find_redirect
from .seo import brand_seo, min_trim_price, news_body_text, news_description, price_label, product_seo, visible_faqs
from .structured_data import faq_page
from seo import fallback as seo_fallback


logger = logging.getLogger('django')



def current_year(request):
    return {'current_year': timezone.now().year}

# === FRONTEND views === 



HERO_XL_LIMIT = 12


def hero_xl_slides(lang):
    """Desktop hero slider (>= 1200px): the same "show on home" models and order as the
    old slider, with brand, active trims and image data; empty fields stay empty."""
    from django.core.files.storage import default_storage
    from .images import load_meta

    products = (Product.objects.filter(is_active=True, is_featured=True)
                .select_related('category')
                .prefetch_related(Prefetch('trims', queryset=ProductTrim.objects.filter(is_active=True).order_by('order', 'name'),
                                           to_attr='active_trims'))
                .order_by('-slider_order', '-created_at')[:HERO_XL_LIMIT])
    slides = []
    for product in products:
        localized = lambda field: (getattr(product, f'{field}_{lang}', None) or getattr(product, field, None) or '').strip()
        trims = [trim for trim in product.active_trims if trim.price]
        picture = product.slider_image or product.main_image
        info = image_info(picture)
        thumb = ''
        if info:
            meta = load_meta(picture.name)
            small = (meta or {}).get('variants', {}).get('480')
            thumb = default_storage.url(small) if small else info['medium']
        slides.append({
            'slug': product.slug,
            'title': localized('title'),
            'brand': product.category.name if product.category else '',
            'brand_slug': product.category.slug if product.category else '',
            'year': (product.slider_year or '').strip(),
            'power': localized('slider_power'),
            'fuel': localized('slider_fuel_consumption'),
            'price': localized('slider_price'),
            'trims': [{'name': trim.name, 'price': trim.formatted_price} for trim in trims],
            'min_price': f"{min(trim.price for trim in trims):,}".replace(',', ' ') if trims else '',
            'url': product.get_absolute_url(),
            'image': info,
            'thumb': thumb,
            'alt': product.image_alt,
        })
    brands = {}
    for slide in slides:
        if slide['brand_slug']:
            brands.setdefault(slide['brand_slug'], {'slug': slide['brand_slug'], 'name': slide['brand'], 'count': 0})['count'] += 1
    return {'slides': slides, 'brands': list(brands.values())}


def index(request):
    """Главная страница с динамическим слайдером"""
    try:
        from django.utils.translation import get_language
        current_lang = get_language()
        
        news_list = News.objects.filter(
            is_active=True
        ).select_related('author').order_by('-order', '-created_at')[:8]
        
        featured_products = Product.objects.filter(
            is_active=True,
            is_featured=True
        ).order_by('-slider_order', '-created_at')[:10]
        
        productCategory = ProductCategory.objects.filter(
            is_active=True
        ).prefetch_related(
            Prefetch(
                'products',
                queryset=Product.objects.filter(
                    is_active=True
                ).select_related('category'),  # category: image alt "{Brand} {Model}" without extra queries
                to_attr='active_products'  #  cache'ga oladi
            )
        )





        slider_data = []
        for product in featured_products:
            title = getattr(product, f'title_{current_lang}', None) or product.title
            price = getattr(product, f'slider_price_{current_lang}', None) or product.slider_price or 'Narx so\'rang'
            power = getattr(product, f'slider_power_{current_lang}', None) or product.slider_power or '—'
            fuel = getattr(product, f'slider_fuel_consumption_{current_lang}', None) or product.slider_fuel_consumption or '—'
            
            slider_item = {
                'year': product.slider_year,
                'title': title,
                'alt': product.image_alt,  # task 12: admin alt_text, else "{Brand} {Model}"
                'price': price,
                'power': power,
                'mpg': fuel,
                'image': None,
                'link': f'/products/{product.slug}/',
            }
            
            picture = product.slider_image or product.main_image
            if picture:
                # task 11: ~960px WebP copy when it exists; the original stays the fallback
                info = image_info(picture)
                slider_item['image'] = info['medium'] if info else picture.url
                slider_item['fallback'] = picture.url
            
            slider_data.append(slider_item)
        
        # Менеджеры для секции "Наша команда"
        team_managers = BranchManager.objects.filter(
            is_active=True
        ).select_related('dealer').order_by('order', 'id')

        context = {
            'news_list': news_list,
            # rendered raw inside a <div>: escape <, > and & (JSON.parse restores them)
            'slider_products': json.dumps(slider_data, ensure_ascii=False)
                .replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026'),
            'featured_count': len(slider_data),
            'productCategory': productCategory,
            'team_managers': team_managers,
            'hero_xl': hero_xl_slides(current_lang),  # desktop hero slider (>= 1200px), separate from slider_products
        }
        
        return render(request, 'main/index.html', context)
    
    except Exception as e:
        logger.error(f"Ошибка на главной странице: {str(e)}", exc_info=True)
        return render(request, 'main/index.html', {'slider_products': '[]', 'news_list': []})





def about(request):
    return render(request, 'main/about.html')





def contact(request):
    return render(request, 'main/contact.html')


def services(request):
    return render(request, 'main/services.html')


# def product_detail(request, product_id):
#     return render(request, 'main/product_detail.html', {'product_id': product_id})
def product_detail(request, product_id):
    """
    product_id — bu aslida slug yoki id?
    URL dan tekshirib olamiz, ikkalasini qo'llab-quvvatlaymiz
    """
    # Slug bilan ishlash (SEO uchun to'g'ri)
    product = get_object_or_404(
        Product.objects.select_related('category').prefetch_related(
    'card_specs__icon',
    'parameters',
    'features__icon',
    'gallery',
    Prefetch(
        'trims',
        queryset=ProductTrim.objects.filter(is_active=True),
        to_attr='active_trims'
    ),
),
        slug=product_id,      # ← slug bilan qidiramiz
        is_active=True
    )

    # O'xshash mahsulotlar — internal linking uchun (SEO ga foydali)
    related_products = Product.objects.filter(
        category=product.category,
        is_active=True
    ).exclude(pk=product.pk).order_by('order')[:4]

    # Title / description / H1 by the TZ patterns (main/seo.py)
    seo = product_seo(product, getattr(request, 'LANGUAGE_CODE', 'uz'))

    return render(request, 'main/product_detail.html', {
        'product': product,                      # ← SEO uchun asosiy
        'related_products': related_products,    # ← internal linking
        'seo': seo,                              # ← title, description, h1
        # FAQ of the model (seo.FAQItem) in this language: visible block + FAQPage JSON-LD
        'product_faqs': seo_fallback.read(lambda: visible_faqs(product.faq_items.filter(is_active=True)), []),
        'price_from': min_trim_price(product) or 0,  # view_model dataLayer event (UZS)
        # task 14: a model without a title in this language is noindex,follow here
        'page_translated': translation.get_language() in object_languages(product),
        'product_id': product_id,                # ← eski kod uchun (agar JS ishlatsa)
    })


def lizing(request):
    return render(request, 'main/lizing.html')


def news(request):
    """Страница со всеми новостями"""
    try:
        news_list = News.objects.filter(
            is_active=True
        ).select_related('author').order_by('-order', '-created_at')
        
        return render(request, 'main/news.html', {'news_list': news_list})
    
    except Exception as e:
        logger.error(f"Ошибка на странице новостей: {str(e)}", exc_info=True)
        return render(request, 'main/news.html', {'news_list': []})


def dealers(request):
    """Task 10: every active dealer as server HTML (grouped by region); the map
    script reads the same data from dealers_json."""
    language = getattr(request, 'LANGUAGE_CODE', 'uz')
    cards = [dealer_card(d, language) for d in Dealer.objects.filter(is_active=True).order_by('order', 'name')]
    return render(request, 'main/dealers.html', {
        'dealer_groups': group_by_region(cards),
        'dealers_json': json.dumps(cards, ensure_ascii=False),
    })


def team(request):
    """Страница команды — менеджеры по филиалам"""
    dealers_with_managers = Dealer.objects.filter(
        is_active=True,
        managers__is_active=True
    ).prefetch_related('managers').distinct().order_by('order', 'name')
    return render(request, 'main/team.html', {
        'dealers': dealers_with_managers,
    })


def dealer_detail(request, pk=None, slug=None):
    """Diler markazi batafsil sahifasi: /dealers/<slug>/, or /dealers/<id>/ for a dealer without a slug.
    The id URL of a dealer that has a slug answers 301 to the slug URL in the same language, with the
    query string (one hop)."""
    lookup = {'slug': slug} if slug is not None else {'pk': pk}
    dealer = get_object_or_404(Dealer, is_active=True, **lookup)
    if slug is None and dealer.slug:
        location = dealer.get_absolute_url()  # reverse() keeps the /ru/ or /en/ prefix of this request
        query = request.META.get('QUERY_STRING', '')
        return HttpResponsePermanentRedirect(f'{location}?{query}' if query else location)
    prefetch_related_objects([dealer], 'images', 'managers')  # the same queries the page always ran
    images = dealer.images.all().order_by('order')
    managers = dealer.managers.filter(is_active=True).order_by('order', 'full_name')

    return render(request, 'main/dealer_detail.html', {
        'dealer': dealer,
        'card': dealer_card(dealer, getattr(request, 'LANGUAGE_CODE', 'uz')),
        'page_translated': translation.get_language() in object_languages(dealer),  # task 14
        'map_embed_url': map_embed_url(dealer),
        'images': images,
        'managers': managers,
    })


def test_drive(request):
    """Страница записи на тест-драйв. Model and dealer options are server HTML
    (task 10); ?model=<slug> (link from the model page) preselects the model."""
    products = Product.objects.filter(is_active=True).select_related('category').order_by('order', 'title')
    dealers = Dealer.objects.filter(is_active=True).order_by('order', 'name')

    return render(request, 'main/test_drive.html', {
        'products': products,
        'dealers': [dealer_card(d, getattr(request, 'LANGUAGE_CODE', 'uz')) for d in dealers],
        'selected_model': request.GET.get('model', ''),
    })


def jobs(request):
    """Страница с вакансиями"""
    try:
        vacancies = Vacancy.objects.filter(is_active=True).prefetch_related(
            'responsibilities', 
            'requirements', 
            'ideal_candidates',
            'conditions'
        ).order_by('order', '-created_at')
        
        serializer = VacancySerializer(vacancies, many=True, context={'request': request})
        vacancies_data = serializer.data
        
        return render(request, 'main/jobs.html', {
            'vacancies': vacancies,
            'vacancies_data': vacancies_data
        })
    
    except Exception as e:
        logger.error(f"Ошибка на странице вакансий: {str(e)}", exc_info=True)
        return render(request, 'main/jobs.html', {'vacancies': [], 'vacancies_data': []})


def news_detail(request, slug):
    """Детальная страница новости"""
    try:
        related_qs = (
            Product.objects.filter(is_active=True)
            .select_related('category')
            .prefetch_related(
                'card_specs__icon',
                Prefetch('trims', queryset=ProductTrim.objects.filter(is_active=True), to_attr='active_trims'),
            )
            .order_by('order', 'title')
        )
        news = get_object_or_404(
            News.objects.prefetch_related('blocks', Prefetch('related_products', queryset=related_qs)),
            slug=slug,
            is_active=True
        )

        language = getattr(request, 'LANGUAGE_CODE', 'uz')
        blocks = list(news.blocks.all())

        # Task 9: the body is the text blocks of this language; without it the
        # page is noindex,follow and gets no hreflang for that language.
        body_text = news_body_text(blocks)
        hreflang_languages = [
            code for code, _name in settings.LANGUAGES
            if (getattr(news, f'title_{code}', '') or '').strip() and news_body_text(blocks, code)
        ]

        related_products = list(news.related_products.all())
        for product in related_products:
            product.price_label = price_label(product, language)

        # "Boshqa yangiliklar": up to 4 other news that have a title in this language
        other_news = [
            item for item in News.objects.filter(is_active=True).exclude(pk=news.pk).order_by('-order', '-created_at')[:12]
            if (item.title or '').strip()
        ][:4]
        breadcrumbs = {
            'uz': {
                'home': 'Bosh sahifa',
                'news': 'Autoliga yangiliklar',
                'current': news.title_uz if hasattr(news, 'title_uz') else news.title
            },
            'ru': {
                'home': 'Главная',
                'news': 'Новости Autoliga',
                'current': news.title_ru if hasattr(news, 'title_ru') else news.title
            },
            'en': {
                'home': 'Home',
                'news': 'Autoliga News',
                'current': news.title_en if hasattr(news, 'title_en') else news.title
            }
        }
        
        return render(request, 'main/news_detail.html', {
            'news': news,
            'blocks': blocks,
            'breadcrumbs': breadcrumbs.get(language, breadcrumbs['uz']),
            'has_body': bool(body_text),
            # task 14: title and body text in this language, else noindex,follow (same rule as hreflang)
            'page_translated': translation.get_language() in hreflang_languages,
            'news_description': news_description(news, body_text),
            'show_updated': news.updated_at and timezone.localtime(news.updated_at).date() > news.created_at,
            'hreflang_languages': hreflang_languages,
            'related_products': related_products,
            'other_news': other_news,
        })

    except Http404:
        # Unknown or inactive news must be a real 404, not a redirect to /news/
        raise
    except Exception as e:
        logger.error(f"Ошибка на странице новости {slug}: {str(e)}", exc_info=True)
        return redirect('news')


def page_not_found(request, exception=None):
    """Custom 404 page (task 15): real 404 status, menu, main links and model search."""
    popular_products = Product.objects.filter(is_active=True).select_related('category').order_by(
        '-is_featured', 'order', 'title'
    )[:6]
    return render(request, '404.html', {'popular_products': popular_products}, status=404)


@csrf_exempt  # old cached pages post a stale token; switching the language is harmless
def set_language_get(request):
    """Language switch (task 14).

    GET  /set-language/?language=uz&next=/ru/products/x/   (switcher O'zbek link during the cookie transition)
    POST /set-language/  language=..  (old switcher form in cached HTML; the page comes from the Referer)

    Sets the django_language cookie and sends ONE 302 to the same page in the chosen
    language (whatever language `next` / the Referer was in). Only local paths are used.
    """
    from urllib.parse import urlsplit
    from django.utils.http import url_has_allowed_host_and_scheme
    from .redirects import LANG_PREFIX_RE

    language = request.GET.get('language') or request.POST.get('language')
    codes = [code for code, _name in settings.LANGUAGES]
    if language not in codes:
        return redirect('/')

    target = request.GET.get('next') or request.POST.get('next') or request.META.get('HTTP_REFERER') or '/'
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        target = '/'
    parts = urlsplit(target)
    path = parts.path if parts.path.startswith('/') and not parts.path.startswith('//') else '/'
    path = LANG_PREFIX_RE.sub('', path) or '/'
    prefix = '' if language == settings.LANGUAGE_CODE else f'/{language}'
    location = prefix + path + (f'?{parts.query}' if parts.query else '')

    response = HttpResponseRedirect(location)
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME, language,
        max_age=settings.LANGUAGE_COOKIE_AGE, path='/', samesite='Lax', secure=settings.LANGUAGE_COOKIE_SECURE,
    )
    response['Cache-Control'] = 'private, no-store, max-age=0'
    response['X-Accel-Expires'] = '0'  # nginx / Engintron: never cache (Set-Cookie)
    return response


# === API ViewSets ===

class NewsViewSet(viewsets.ModelViewSet):
    """API endpoint для CRUD операций с новостями"""
    serializer_class = NewsSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        return News.objects.select_related('author').prefetch_related('blocks').order_by('-created_at')


from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.decorators import permission_classes

class ContactFormViewSet(viewsets.ModelViewSet):
    serializer_class = ContactFormSerializer
    
    # ✅ ИСПРАВЛЕНО: Разные права для разных методов
    def get_permissions(self):
        if self.action in ['create']:
            # POST требует CSRF в headers
            return [AllowAny()]
        else:
            # GET/PUT/DELETE только для админов
            return [IsAdminUser()]
    
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'priority', 'region', 'amocrm_status'] 
    search_fields = ['name', 'phone']
    ordering_fields = ['created_at', 'priority']
    
    
    def create(self, request, *args, **kwargs):
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            
            contact_form = serializer.save()
            
            # Отправляем в amoCRM
            try:
                from main.services.amocrm.lead_sender import LeadSender
                LeadSender.send_lead(contact_form)
                contact_form.refresh_from_db()
            except Exception as amocrm_error:
                logger.error(
                    f"Ошибка amoCRM для лида #{contact_form.id}: {str(amocrm_error)}", 
                    exc_info=True
                )
            
            # Отправляем в Telegram (ПОСЛЕ amoCRM)
            try:
                from main.services.telegram import TelegramNotificationSender
                TelegramNotificationSender.send_lead_notification(contact_form)
            except Exception as telegram_error:
                logger.error(
                    f"Ошибка Telegram для лида #{contact_form.id}: {str(telegram_error)}", 
                    exc_info=True
                )
            
            return Response({
                'success': True,
                'message': 'Xabar yuborildi!'
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            logger.error(f"Критическая ошибка создания формы: {str(e)}", exc_info=True)
            return Response({
                'success': False,
                'message': 'Xatolik yuz berdi.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    

class JobApplicationViewSet(viewsets.ModelViewSet):
    """API endpoint для приема заявок на вакансии"""
    serializer_class = JobApplicationSerializer
    
    def get_queryset(self):
        """✅ Оптимизация: загружаем вакансию сразу"""
        return JobApplication.objects.select_related('vacancy').order_by('-created_at')
    
    def get_permissions(self):
        if self.action == 'create':
            return [AllowAny()]
        else:
            return [IsAdminUser()]
    
    def create(self, request, *args, **kwargs):
        """Создание новой заявки с резюме"""
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            self.perform_create(serializer)
            
            return Response({
                'success': True,
                'message': 'Rezyume muvaffaqiyatli yuborildi! Tez orada siz bilan bog\'lanamiz.',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)
        
        except Exception as e:
            logger.error(f"Ошибка создания заявки на вакансию: {str(e)}", exc_info=True)
            return Response({
                'success': False, 
                'message': 'Xatolik yuz berdi'
            }, status=500)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def unprocessed(self, request):
        """Получить необработанные заявки"""
        try:
            unprocessed = self.get_queryset().filter(is_processed=False)
            serializer = self.get_serializer(unprocessed, many=True)
            return Response({
                'count': unprocessed.count(),
                'results': serializer.data
            })
        except Exception as e:
            logger.error(f"Ошибка получения необработанных заявок: {str(e)}", exc_info=True)
            return Response({'error': 'Internal error'}, status=500)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def mark_processed(self, request, pk=None):
        """Отметить заявку как обработанную"""
        try:
            application = self.get_object()
            application.is_processed = True
            application.save()
            return Response({
                'status': 'processed',
                'message': f'Ariza #{application.id} ko\'rib chiqilgan deb belgilandi'
            })
        except Exception as e:
            logger.error(f"Ошибка обновления заявки #{pk}: {str(e)}", exc_info=True)
            return Response({'error': 'Internal error'}, status=500)


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """API для продуктов"""
    permission_classes = [AllowAny]
    lookup_field = 'slug'
    
    def get_queryset(self):
        try:
            queryset = Product.objects.filter(is_active=True).select_related(
                'category'  # ✅ ИСПРАВЛЕНО: select_related вместо prefetch_related
            ).prefetch_related(
                'card_specs__icon',
                'parameters',
                'features__icon',
                'gallery'
            ).order_by('order', 'title')
            
            # ?brand= is an alias for ?category= (used by /brand/<slug>/)
            category_slug = (
                self.request.query_params.get('brand')
                or self.request.query_params.get('category')
            )
            if category_slug:
                queryset = queryset.filter(
                    category__slug=category_slug,  # ✅ ИСПРАВЛЕНО
                    category__is_active=True
                )
            
            return queryset
        except Exception as e:
            logger.error(f"Ошибка получения продуктов: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ProductDetailSerializer
        return ProductCardSerializer


def brand_detail(request, slug):
    """Brand landing page /brand/<slug>/ (task 8): models, comparison table, FAQ."""
    brand = get_object_or_404(ProductCategory, slug=slug, is_active=True)
    language = getattr(request, 'LANGUAGE_CODE', 'uz')

    products = list(
        brand.products.filter(is_active=True)
        .select_related('category')
        .prefetch_related(
            'card_specs__icon',
            Prefetch('trims', queryset=ProductTrim.objects.filter(is_active=True), to_attr='active_trims'),
        )
        .order_by('order', 'title')
    )
    for product in products:
        product.price_label = price_label(product, language)

    # Only FAQ items that exist in this language (no fallback to another language)
    faqs = [f for f in brand.faqs.filter(is_active=True) if (f.question or '').strip() and (f.answer or '').strip()]
    faq_jsonld = ''
    if faqs:
        # same serialization as before the shared builder: the brand page stays byte-identical
        faq_jsonld = json.dumps(faq_page(
            [(' '.join(f.question.split()), ' '.join(strip_tags(f.answer).split())) for f in faqs]
        ), ensure_ascii=False).replace('</', '<\\/')

    return render(request, 'main/brand_detail.html', {
        'brand': brand,
        'brand_name': brand.name or brand.name_uz,
        'products': products,
        'faqs': faqs,
        'faq_jsonld': faq_jsonld,
        'seo': brand_seo(brand, products, language),
        'page_translated': translation.get_language() in object_languages(brand),  # task 14
    })


def products(request):
    """Страница со списком продуктов по категориям"""
    try:
        # ?brand= is an alias for ?category=
        category_slug = request.GET.get('brand') or request.GET.get('category')
        search_query = request.GET.get('q', '').strip()[:100]

        # Brand listings live on /brand/<slug>/ (task 8): 301, keep other params (utm_*, ...)
        if category_slug and not search_query:
            if not slug_re.fullmatch(category_slug):
                raise Http404('Unknown brand')
            params = request.GET.copy()
            params.pop('category', None)
            params.pop('brand', None)
            url = reverse('brand', kwargs={'slug': category_slug})
            # Old brand slug (task 13): go straight to the brand's current page, one hop
            if not ProductCategory.objects.filter(slug=category_slug, is_active=True).exists():
                # Unknown brand (no redirect rule): a real 404 here, not a 301 to a 404 (task 15)
                target = find_redirect(request, url)
                if not target:
                    raise Http404('Unknown brand')
                url = target.split('?')[0]
            return HttpResponsePermanentRedirect(f"{url}?{params.urlencode()}" if params else url)

        if category_slug:
            category = get_object_or_404(ProductCategory, slug=category_slug, is_active=True)
            language = getattr(request, 'LANGUAGE_CODE', 'uz')
            
            category_info = {
    'id': category.id,
    'title': getattr(category, f'name_{language}', None) or category.name,
    'slogan': getattr(category, f'description_{language}', None) or category.description or '',
    'hero_image': category.hero_image.url if category.hero_image else 'images/default_hero.png',
    'breadcrumb': getattr(category, f'name_{language}', None) or category.name,
    'seo_title': getattr(category, f'seo_title_{language}', None) or category.seo_title or '',
    'seo_description': getattr(category, f'seo_description_{language}', None) or category.seo_description or '',
}
        else:
            # No brand selected: catalog of all models (task 4)
            category_info = {}
            category_slug = None

        # Server-rendered cards, same filter as ProductViewSet; JS re-renders them
        products_qs = Product.objects.filter(is_active=True).select_related('category').prefetch_related(
            'card_specs__icon'
        ).order_by('order', 'title')
        if category_slug:
            products_qs = products_qs.filter(category__slug=category_slug, category__is_active=True)

        # ?q= model search (used by the 404 page); result pages are noindex
        if search_query:
            products_qs = products_qs.filter(title__icontains=search_query)

        # Получаем все категории для навигации
        all_categories = ProductCategory.objects.filter(is_active=True).order_by('order')

        return render(request, 'main/products.html', {
            'category_slug': category_slug,
            'category_info': category_info,
            'all_categories': all_categories,
            'products': products_qs,
            'search_query': search_query,
        })
    except Http404:
        # Unknown ?brand= / ?category= must stay a real 404, not an empty 200 page
        raise
    except Exception as e:
        logger.error(f"Ошибка на странице продуктов: {str(e)}", exc_info=True)
        return render(request, 'main/products.html', {
            'category_slug': None,
            'category_info': {},
            'all_categories': [],
            'products': [],
            'search_query': '',
        })

@api_view(['POST'])
@permission_classes([AllowAny])
def log_js_error(request):
    """Логирование JS ошибок с фронтенда"""
    try:
        error_data = request.data
        
        message = error_data.get('message', 'Unknown error')
        source = error_data.get('source', 'Unknown source')
        lineno = error_data.get('lineno', 0)
        url = error_data.get('url', 'Unknown URL')
        
        logger.error(
            f"JavaScript Error: {message} | "
            f"Source: {source}:{lineno} | "
            f"Page: {url}",
            extra={'js_error': error_data}
        )
        
        return Response({'status': 'logged'})
    
    except Exception as e:
        logger.error(f"Ошибка логирования JS ошибки: {str(e)}", exc_info=True)
        return Response({'status': 'error'}, status=500)
    
class ProductCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """API для категорий продуктов"""
    serializer_class = ProductCategorySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return ProductCategory.objects.filter(is_active=True).order_by('order')


class ReviewCreateThrottle(AnonRateThrottle):
    """1 review per hour per IP (settings REST_FRAMEWORK DEFAULT_THROTTLE_RATES['review_create'] = '1/hour')"""
    scope = 'review_create'

    THROTTLE_MESSAGES = {
        'uz': "Siz allaqachon sharh qoldirgansiz. {wait} dan keyin qayta urinib ko'ring.",
        'ru': "Вы уже оставили отзыв. Попробуйте снова через {wait}.",
        'en': "You have already left a review. Please try again in {wait}.",
    }

    def get_cache_key(self, request, view):
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded:
            ip = x_forwarded.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return self.cache_format % {
            'scope': self.scope,
            'ident': ip,
        }

    def wait(self):
        return super().wait()

    def throttle_failure(self):
        return False


class ReviewViewSet(viewsets.GenericViewSet):
    """API для отзывов клиентов"""
    permission_classes = [AllowAny]

    def get_serializer_class(self):
        if self.action == 'create':
            return ReviewCreateSerializer
        return ReviewListSerializer

    def get_throttles(self):
        # Throttle create ichida qo'lda tekshiriladi (3 tilda xabar uchun)
        return []

    def get_queryset(self):
        return Review.objects.filter(status='approved').order_by('-created_at')

    def list(self, request, *args, **kwargs):
        """GET: список одобренных отзывов с пагинацией"""
        from rest_framework.pagination import PageNumberPagination

        class ReviewPagination(PageNumberPagination):
            page_size = 4
            page_size_query_param = 'page_size'
            max_page_size = 20

        paginator = ReviewPagination()
        queryset = self.get_queryset()
        page = paginator.paginate_queryset(queryset, request)
        serializer = self.get_serializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def create(self, request, *args, **kwargs):
        """POST: создание нового отзыва (с reCAPTCHA + rate limit)"""
        # Throttle tekshirish
        throttle = ReviewCreateThrottle()
        if not throttle.allow_request(request, self):
            wait = throttle.wait()
            lang = getattr(request, 'LANGUAGE_CODE', 'uz')
            if lang not in ReviewCreateThrottle.THROTTLE_MESSAGES:
                lang = 'uz'
            # Kutish vaqtini formatlaymiz
            if wait is not None:
                hours = int(wait // 3600)
                minutes = int((wait % 3600) // 60)
                if hours > 0:
                    wait_str = f"{hours} soat {minutes} minut" if lang == 'uz' else \
                               f"{hours} ч {minutes} мин" if lang == 'ru' else \
                               f"{hours}h {minutes}m"
                else:
                    wait_str = f"{minutes} minut" if lang == 'uz' else \
                               f"{minutes} мин" if lang == 'ru' else \
                               f"{minutes}m"
            else:
                wait_str = "1 soat" if lang == 'uz' else \
                           "1 час" if lang == 'ru' else "1 hour"
            message = ReviewCreateThrottle.THROTTLE_MESSAGES[lang].format(wait=wait_str)
            return Response({
                'success': False,
                'message': message,
            }, status=status.HTTP_429_TOO_MANY_REQUESTS)

        success = Response({
            'success': True,
            'message': 'Спасибо! Ваш отзыв отправлен на проверку. После модерации он появится на сайте.'
        }, status=status.HTTP_201_CREATED)

        # Honeypot: the form's hidden "website" field is empty for people. A bot that fills it
        # gets the normal success answer, so it learns nothing, but no review is saved.
        if str(request.data.get('website', '')).strip():
            logger.warning('Review honeypot filled: review not saved')
            return success

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success


class TestDriveViewSet(viewsets.GenericViewSet):
    """API для заявок на тест-драйв"""
    serializer_class = TestDriveSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return TestDriveRequest.objects.all().order_by('-created_at')

    def create(self, request, *args, **kwargs):
        """POST: создание заявки на тест-драйв"""
        # Kunlik limit: 1 telefon raqamdan 2 ta test-drayv
        phone = request.data.get('phone', '')
        if phone:
            today = timezone.now().date()
            today_count = TestDriveRequest.objects.filter(
                phone=phone, created_at__date=today
            ).count()
            if today_count >= 2:
                return Response({
                    'success': False,
                    'message': 'Kuniga 2 tadan ortiq test-drayv ariza yuborib bo\'lmaydi.',
                }, status=status.HTTP_429_TOO_MANY_REQUESTS)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        test_drive_obj = serializer.save()

        # Отправка в Telegram
        try:
            from main.services.telegram import TelegramNotificationSender
            TelegramNotificationSender.send_test_drive_notification(test_drive_obj)
        except Exception as e:
            logger.error(f"Ошибка Telegram для тест-драйва #{test_drive_obj.id}: {e}", exc_info=True)

        return Response({
            'success': True,
            'message': 'OK',
        }, status=status.HTTP_201_CREATED)


# ========== BOT API ==========

from rest_framework.views import APIView
from rest_framework.permissions import BasePermission
from django.core.cache import cache


class IsBotAuthenticated(BasePermission):
    """Bot API token tekshirish.
    Header: Authorization: Bearer <BOT_API_TOKEN>
    """
    def has_permission(self, request, view):
        token = settings.BOT_API_TOKEN
        if not token:
            # Token sozlanmagan — development da ruxsat berish
            return settings.DEBUG
        auth = request.META.get('HTTP_AUTHORIZATION', '')
        return auth == f'Bearer {token}'


# ========== BOT VIEWS ========== (REMOVED - now using BotService from main.services.bot_service)
 






 