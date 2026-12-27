"""
Django settings for myproject project.
"""

from pathlib import Path
from decouple import config
from django.utils.translation import gettext_lazy as _
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = str(config('ALLOWED_HOSTS', default='127.0.0.1,localhost')).split(',')



# ============ SITE CONTACTS ============
SITE_CONTACTS = {
    'phone': '+998785557377',
    'phone_display': '+998 78 555 73 77',
    'email': 'info@autoliga.uz',
    # Organization sameAs in JSON-LD (task 7); the same profiles as the footer icons
    'social': [
        'https://www.instagram.com/autoliga.uz/',
        'https://t.me/avtoligauz',
        'https://youtube.com/@autoligauz',
    ],
}

# ============ SEO ============
# Year used in model/brand titles and H1 ("Jetour T1 2026"); change once a year.
SEO_YEAR = 2026

# ============ ANALYTICS ============
# Google Analytics 4 (gtag.js). Rendered only when DEBUG is False
# (main.context_processors.seo -> main/includes/analytics.html).
# GA_MEASUREMENT_ID= (empty) in .env switches it off.
GA_MEASUREMENT_ID = config('GA_MEASUREMENT_ID', default='G-VHDEDRT6PE')
# GA_DIRECT_ENABLED=False turns off only the direct gtag.js snippet above (e.g. once
# GA is configured inside GTM); GTM stays.
GA_DIRECT_ENABLED = config('GA_DIRECT_ENABLED', default=True, cast=bool)
# Google Tag Manager container (main/includes/gtm_head.html + gtm_body.html), same DEBUG rule.
GTM_CONTAINER_ID = config('GTM_CONTAINER_ID', default='GTM-K2LCFZJG')



# ============ ПРИЛОЖЕНИЯ ============

INSTALLED_APPS = [
    'modeltranslation',
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'ckeditor',
    
    # Third party
    'rest_framework',
    'drf_spectacular',
    'nested_admin',
    'django_filters',
    'corsheaders',
    'reversion',
    'sorl.thumbnail',
    # Приложения проектов
    'main',
    'seo',                  # SEO section of the admin: page meta-data + FAQ

    'captcha', 

    'django.contrib.sitemaps',

]

# CAPTCHA sozlamalari
CAPTCHA_LENGTH = 6
CAPTCHA_FONT_SIZE = 30
CAPTCHA_IMAGE_SIZE = (120, 40)
CAPTCHA_NOISE_FUNCTIONS = ('captcha.helpers.noise_arcs', 'captcha.helpers.noise_dots')

# ============ GOOGLE RECAPTCHA (removed from the site) ============
# The review form no longer loads reCAPTCHA and always sends recaptcha_token "no-recaptcha".
# Keep this EMPTY: ReviewCreateSerializer verifies the token with Google when it is set,
# and Google rejects "no-recaptcha", so every review would fail with 400.
RECAPTCHA_SECRET_KEY = config('RECAPTCHA_SECRET_KEY', default='')

# ============ REST FRAMEWORK ============

REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/minute',
        'review_create': '1/hour',
    },
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
}

# ============ ЯЗЫКОВЫЕ НАСТРОЙКИ ============

LANGUAGE_CODE = 'uz'

USE_I18N = True
USE_L10N = True
USE_TZ = True

LANGUAGES = [
    ('uz', _("O'zbek")),
    ('ru', _("Русский")),
    ('en', _("English")),
]

MODELTRANSLATION_DEFAULT_LANGUAGE = 'uz' 
MODELTRANSLATION_LANGUAGES = ('uz', 'ru', 'en')
MODELTRANSLATION_FALLBACK_LANGUAGES = {
    'default': (),
}

USE_THOUSAND_SEPARATOR = True
NUMBER_GROUPING = 3

# ============ JAZZMIN НАСТРОЙКИ ============

JAZZMIN_SETTINGS = {
    "site_header": "Autoliga Admin",
    "site_brand": "Autoliga",
    "site_logo": "images/logo/autoliga-logo.png",
    "welcome_sign": "Добро пожаловать в админку Autoliga",
    "search_model": ["auth.User"],
    "copyright": "Autoliga",
    "show_sidebar": True,
    "navigation_expanded": False,
    "show_ui_builder": False,
    "custom_css": "css/custom_admin.css",
    "language_chooser": False,
    "show_language_switcher": False,
    
    "topmenu_links": [
        {"name": "Сайт UZ", "url": "https://autoliga.uz", "new_window": True},
    ],
    
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.Group": "fas fa-users",
        
        "main": "fas fa-globe",
        "main.Product": "fas fa-truck",
        "main.FeatureIcon": "fas fa-icons",
        "main.BecomeADealerPage": "fas fa-file-contract",
        "main.ContactForm": "fas fa-envelope",
        "main.BecomeADealerApplication": "fas fa-handshake",
        "main.Vacancy": "fas fa-briefcase",
        "main.JobApplication": "fas fa-file-pdf",
        "main.Dealer": "fas fa-store",
        "main.DealerService": "fas fa-cogs",
        "main.Review": "fas fa-comments",

        "seo": "fas fa-search",
        "seo.PageSEO": "fas fa-file-alt",
        "seo.FAQItem": "fas fa-question-circle",
    },

    "order_with_respect_to": [
        "main",
        "seo",
        "auth",
    ],
    
    "custom_links": {
        "main": [{
            "name": "Автолига.uz",
            "url": "https://autoliga.uz",
            "icon": "fas fa-flag",
            "new_window": True
        }]
    },
    
    "hide_models": [],
    "usermenu_links": [
        {"model": "auth.user"}
    ],
}

JAZZMIN_UI_TWEAKS = {
    "navbar": "navbar-dark",
    "sidebar": "sidebar-dark-primary",
    "brand_small_text": False,
}

# ============ MIDDLEWARE ============

MIDDLEWARE = [
    'myproject.middleware.NonWWWRedirectMiddleware',      # 0. www -> non-www (eng birinchi)

    'myproject.middleware.RequestSizeLimitMiddleware',   # 1. Katta requestlarni erta bloklash
    'myproject.middleware.RateLimitMiddleware',           # 2. Rate limit + IP auto-block
    'django.middleware.security.SecurityMiddleware',
    'myproject.middleware.SecurityHeadersMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'main.language.SiteLanguageMiddleware',               # language from the URL prefix only (task 14); before Common so its slash 301 stays one hop (task 15)
    'django.middleware.common.CommonMiddleware',
    'main.redirects.RedirectFallbackMiddleware',          # 301 for old URLs, only on 404 (task 13)
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'myproject.middleware.AdminBruteForceMiddleware',     # Auth keyin (login natijasini bilish uchun)
    'myproject.middleware.RefreshUserPermissionsMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'reversion.middleware.RevisionMiddleware',
   
]

# ============ RATE LIMIT RULES ============
RATE_LIMIT_RULES = {
    '/api/bot/': {'limit': 60, 'window': 60},       # Bot API: 60/min
    '/api/': {'limit': 100, 'window': 60},           # Public API: 100/min
    # Admin login: only sent forms count, opening or refreshing the page never does (one office = one IP).
    # Wrong passwords: AdminBruteForceMiddleware, 5 in a row -> 15 min.
    '/admin/login/': {'limit': 30, 'window': 300, 'methods': ('POST',)},
}

ROOT_URLCONF = 'myproject.urls'

# ============ TEMPLATES ============

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / 'templates',  
            BASE_DIR / 'main' / 'templates',
            BASE_DIR / 'locale',
        ],
        'APP_DIRS': True,  
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',
                'main.context_processors.site_contacts',
                'main.context_processors.seo',
                'main.context_processors.site_menu',
            ],
        },
    },
]

WSGI_APPLICATION = 'myproject.wsgi.application'

# ============ DATABASE ============

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
        'CONN_MAX_AGE': 0,
    }
}

# ============ CACHE ============
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'autoliga-cache',
        'TIMEOUT': 300,
    }
}

# Bot API token authentication
BOT_API_TOKEN = config('BOT_API_TOKEN', default='')

# ============ ВАЛИДАЦИЯ ПАРОЛЕЙ ============

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ============ ЛОКАЛИЗАЦИЯ ============

TIME_ZONE = config('TIME_ZONE', default='Asia/Tashkent')

# ============ СТАТИЧЕСКИЕ ФАЙЛЫ ============

STATIC_URL = '/static/'
STATIC_ROOT = (
    BASE_DIR / 'staticfiles' 
    if DEBUG else '/home/autolig1/public_html/static'
)
STATICFILES_DIRS = []

# Static URLs carry ?v=<content hash> (DEBUG off) so a changed CSS/JS file gets a new URL despite
# the host's 30-day cache. Hash read from STATIC_ROOT: deploy = collectstatic, then restart.
# "default" is Django's default (media uploads), unchanged.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "myproject.storage.VersionedStaticFilesStorage"},
}


MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media' if DEBUG else '/home/autolig1/public_html/media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'






if DEBUG:
    CSRF_TRUSTED_ORIGINS = [
        'http://127.0.0.1:8000',
        'http://localhost:8000',
    ]

    CORS_ALLOWED_ORIGINS = [
        'http://127.0.0.1:8000',
        'http://localhost:8000',
    ]

    CORS_ALLOW_ALL_ORIGINS = True

else:
    CSRF_TRUSTED_ORIGINS = [
        'https://autoliga.uz',
        'https://www.autoliga.uz',
    ]

    CORS_ALLOWED_ORIGINS = [
        'https://autoliga.uz',
        'https://www.autoliga.uz',
    ]

    CORS_ALLOW_ALL_ORIGINS = False

    ALLOWED_HOSTS = [
        'autoliga.uz',
        'www.autoliga.uz',
        'api.autoliga.uz',
    ]

    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

    # HSTS — brauzer faqat HTTPS
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

    # Cookie xavfsizligi
    SESSION_COOKIE_HTTPONLY = True
    CSRF_COOKIE_HTTPONLY = False    
    SESSION_COOKIE_SAMESITE = 'Lax'
    CSRF_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_AGE = 86400

    # Referrer Policy
    SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

    # Permissions Policy
    PERMISSIONS_POLICY = {
        'camera': [],
        'microphone': [],
        'geolocation': [],
        'payment': [],
        'usb': [],
        'magnetometer': [],
        'gyroscope': [],
        'accelerometer': [],
    }
# ============ ЯЗЫКОВЫЕ COOKIES ============

LANGUAGE_COOKIE_NAME = 'django_language'
LANGUAGE_COOKIE_AGE = 365 * 24 * 60 * 60
LANGUAGE_COOKIE_PATH = '/'
LANGUAGE_COOKIE_DOMAIN = None
LANGUAGE_COOKIE_SECURE = not DEBUG
LANGUAGE_COOKIE_HTTPONLY = False
LANGUAGE_COOKIE_SAMESITE = 'Lax'

# ============ CKEDITOR ============

CKEDITOR_CONFIGS = {
    'default': {
        'toolbar': 'Custom',
        'toolbar_Custom': [
            ['Bold', 'Italic', 'Underline'],
            ['NumberedList', 'BulletedList'],
            ['Link', 'Unlink'],
            ['RemoveFormat', 'Source']
        ],
        'height': 300,
        'width': '100%',
        'removePlugins': 'elementspath',
        'resize_enabled': False,
        'forcePasteAsPlainText': False,
        'allowedContent': True,
        'extraAllowedContent': 'ul li ol strong p',
    },
}

CKEDITOR_UPLOAD_PATH = "uploads/"

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {funcName} {lineno} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'errors_file': {
            'level': 'ERROR',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'errors.log',
            'maxBytes': 1024 * 1024 * 10,
            'backupCount': 5,
            'formatter': 'verbose',
            'encoding': 'utf-8',
        },
        'amocrm_file': {
            'level': 'ERROR',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'amocrm.log',
            'maxBytes': 1024 * 1024 * 10,  
            'backupCount': 5,
            'formatter': 'verbose',
            'encoding': 'utf-8',
        },
        'console': {
            'level': 'WARNING',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'security_file': {
            'level': 'WARNING',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'security.log',
            'maxBytes': 1024 * 1024 * 5,   # 5 MB
            'backupCount': 3,
            'formatter': 'verbose',
            'encoding': 'utf-8',
        },
    },
    'root': {
        'handlers': ['errors_file', 'console'],
        'level': 'WARNING',  
    },
    'loggers': {
        'django': {
            'handlers': ['errors_file'],
            'level': 'ERROR',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['errors_file'],
            'level': 'ERROR',
            'propagate': False,
        },
        'django.db.backends': {
            'handlers': ['errors_file'],
            'level': 'ERROR',
            'propagate': False,
        },
        'amocrm': {
            'handlers': ['amocrm_file'],
            'level': 'ERROR',
            'propagate': False,
        },
        'main': { 
            'handlers': ['errors_file'],
            'level': 'WARNING',
            'propagate': False,
        },
        'myproject': {
            'handlers': ['errors_file'],
            'level': 'WARNING',
            'propagate': False,
        },
        'security': {
            'handlers': ['security_file'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
}

os.makedirs(BASE_DIR / 'logs', exist_ok=True)

SILENCED_SYSTEM_CHECKS = ['ckeditor.W001']


#ЭТИ СТРОКИ для корректной работы за nginx/reverse proxy
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True
USE_X_FORWARDED_PORT = True