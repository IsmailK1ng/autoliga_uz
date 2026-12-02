from django.db import models
from django.core.validators import RegexValidator
from django.contrib.auth.models import User
from django.utils.text import slugify
from unidecode import unidecode
from ckeditor.fields import RichTextField
from django.utils import timezone
from datetime import timedelta
from django.utils.translation import gettext_lazy as _
from django.urls import reverse

# ========== ОБЩИЕ CHOICES ==========

REGION_CHOICES = [
    ('Toshkent shahri', 'Toshkent shahri'),
    ('Andijon viloyati', 'Andijon viloyati'),
    ('Buxoro viloyati', 'Buxoro viloyati'),
    ('Fargʻona viloyati', 'Fargʻona viloyati'),
    ('Jizzax viloyati', 'Jizzax viloyati'),
    ('Xorazm viloyati', 'Xorazm viloyati'),
    ('Namangan viloyati', 'Namangan viloyati'),
    ('Navoiy viloyati', 'Navoiy viloyati'),
    ('Qashqadaryo viloyati', 'Qashqadaryo viloyati'),
    ('Samarqand viloyati', 'Samarqand viloyati'),
    ('Sirdaryo viloyati', 'Sirdaryo viloyati'),
    ('Surxondaryo viloyati', 'Surxondaryo viloyati'),
    ('Toshkent viloyati', 'Toshkent viloyati'),
    ('Qoraqalpogʻiston Respublikasi', 'Qoraqalpogʻiston Respublikasi'),
]

STATUS_CHOICES = [
    ('new', 'Новая'),
    ('in_process', 'В процессе'),
    ('done', 'Обработана'),
]

PRIORITY_CHOICES = [
    ('high', 'Высокий'),
    ('medium', 'Средний'),
    ('low', 'Низкий'),
]

# ========== 01. КОНТЕНТ - НОВОСТИ ==========

class News(models.Model):
    """Новости компании"""
    title = models.CharField("Заголовок", max_length=255)
    desc = models.TextField("Краткое описание для карточки", max_length=200, help_text="Отображается в превью новости")
    slug = models.SlugField("URL", max_length=255, unique=True, blank=True, help_text="Генерируется автоматически из заголовка")
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Автор")
    author_photo = models.ImageField("Фото автора", upload_to="authors/", blank=True, null=True)
    preview_image = models.ImageField("Главное фото", upload_to="news/previews/", blank=True, null=True)
    preview_image_alt = models.CharField(
        "Alt главного фото",
        max_length=255,
        blank=True,
        help_text="Описание фото для Google и незрячих. Пусто — используется заголовок новости"
    )
    related_products = models.ManyToManyField(
        'Product',
        blank=True,
        related_name='news_items',
        verbose_name="Модели в новости",
        help_text="Карточка модели с ценой внизу новости (ссылка на страницу модели)"
    )
    is_active = models.BooleanField("Активна", default=True, help_text="Показывать новость на сайте")
    order = models.PositiveIntegerField("Порядок", default=0, help_text="Чем больше число, тем выше в списке")
    seo_title = models.CharField(
        "SEO-заголовок",
        max_length=65,
        blank=True,
        help_text="Если поле пустое, используется заголовок новости"
    )
    seo_description = models.CharField(
        "SEO-описание",
        max_length=160,
        blank=True,
        help_text="Если поле пустое, описание формируется автоматически"
    )



    created_at = models.DateField("Дата публикации", help_text="Введите дату публикации вручную")
    updated_at = models.DateTimeField("Дата обновления", auto_now=True)






    class Meta:
        verbose_name = " - Новость"
        verbose_name_plural = "Контент - Новости"
        ordering = ['-order', '-created_at']

    def __str__(self):
        # ✅ Улучшенный вывод для истории версий
        return f"{self.created_at.strftime('%d.%m.%Y')} — {self.title[:50]}"

    def save(self, *args, **kwargs):
        """Автогенерация slug из title при сохранении"""
        if not self.slug:
            title_for_slug = (
                getattr(self, 'title_uz', None) or
                getattr(self, 'title_ru', None) or
                self.title or
                "novost"
            )

            base_slug = slugify(unidecode(title_for_slug))
            slug = base_slug
            counter = 1

            while News.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)



class NewsBlock(models.Model):
    """Гибкие блоки внутри новости"""
    BLOCK_TYPES = [
        ('text', 'Текст'),
        ('image', 'Изображение'),
        ('youtube', 'YouTube видео'),
        ('video', 'Видео файл'),
    ]

    news = models.ForeignKey(
        News,
        on_delete=models.CASCADE,
        related_name="blocks",
        verbose_name="Новость"
    )
    block_type = models.CharField("Тип блока", max_length=10, choices=BLOCK_TYPES)

    title = models.CharField(
        "Заголовок (необязательно)",
        max_length=500,
        blank=True,
        null=True,
        help_text="Заголовок H3 перед текстовым блоком"
    )

    text = RichTextField("Текст", blank=True, null=True, config_name='default')
    image = models.ImageField("Фото", upload_to="news/images/", blank=True, null=True)
    alt_text = models.CharField(
        "Alt-текст фото",
        max_length=255,
        blank=True,
        help_text="Только для блока «Изображение». Пусто — заголовок блока или новости"
    )
    youtube_url = models.URLField("YouTube ссылка", blank=True, null=True)
    video_file = models.FileField("Видео файл", upload_to="news/videos/", blank=True, null=True)
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        ordering = ['order']
        verbose_name = "Блок новости"
        verbose_name_plural = "Блоки новостей"

    def __str__(self):
        # ✅ Улучшенный вывод
        type_display = self.get_block_type_display()
        if self.title:
            return f"{self.news.title[:30]} — {type_display}: {self.title[:30]}"
        return f"{self.news.title[:30]} — {type_display}"

# ========== 02. КОНТЕНТ - ПРОДУКТЫ ==========

class FeatureIcon(models.Model):
    """Иконки для характеристик"""
    name = models.CharField("Название", max_length=100, unique=True)
    icon = models.FileField("Иконка", upload_to="features/icons/")
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Контент - Иконка"
        verbose_name_plural = "Контент - Иконки"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

class ProductCategory(models.Model):
    """Динамические категории продуктов"""
    name = models.CharField("Название", max_length=100)
    slug = models.SlugField("URL", max_length=100, unique=True)
    description = models.TextField("Описание", blank=True, null=True)
    hero_image = models.ImageField(
        "Фоновое изображение",
        upload_to="categories/heroes/",
        blank=True,
        null=True,
        help_text="Изображение для страницы категории"
    )

    seo_title = models.CharField(
        "SEO-заголовок",
        max_length=65,
        blank=True,
        help_text="Если поле пустое, используется название марки"
    )
    seo_description = models.CharField(
        "SEO-описание",
        max_length=160,
        blank=True,
        help_text="Если поле пустое, используется описание марки"
    )




    icon = models.FileField(
        "Иконка",
        upload_to="categories/icons/",
        blank=True,
        null=True
    )
    brand_text = RichTextField(
        "Текст страницы бренда",
        blank=True,
        null=True,
        config_name='default',
        help_text="Текст о бренде на странице /brand/<slug>/. Пусто — блок не показывается."
    )
    order = models.PositiveIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Активна", default=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата обновления", auto_now=True, null=True)



    class Meta:
        verbose_name = "Контент - Марка"
        verbose_name_plural = "Контент - Марка автомобиля"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            from unidecode import unidecode

            name_for_slug = (
                getattr(self, 'name_uz', None) or
                getattr(self, 'name_ru', None) or
                self.name or
                "category"
            )

            base_slug = slugify(unidecode(name_for_slug))
            slug = base_slug
            counter = 1

            while ProductCategory.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)

    def get_products_count(self):
        """Количество активных продуктов в категории"""
        return self.products.filter(is_active=True).count()

    def get_absolute_url(self):
        return reverse('brand', kwargs={'slug': self.slug})


class BrandFAQ(models.Model):
    """FAQ на странице бренда (/brand/<slug>/) + FAQPage schema"""
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.CASCADE,
        related_name='faqs',
        verbose_name="Марка"
    )
    question = models.CharField("Вопрос", max_length=255)
    answer = RichTextField("Ответ", config_name='default')
    order = models.PositiveIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Вопрос-ответ (FAQ)"
        verbose_name_plural = "Вопросы и ответы (FAQ)"
        ordering = ['order', 'id']

    def __str__(self):
        return self.question


class Product(models.Model):
    """Автомобили"""

    # Основные поля
    title = models.CharField("Название модели", max_length=255)
    slug = models.SlugField("URL", max_length=255, unique=True)

    seo_title = models.CharField(
        "SEO-заголовок",
        max_length=65,
        blank=True,
        help_text="Если поле пустое, используется марка и название модели"
    )
    seo_description = models.CharField(
        "SEO-описание",
        max_length=160,
        blank=True,
        help_text="Если поле пустое, описание формируется автоматически"
    )

    # ✅ ИСПРАВЛЕНО: ForeignKey вместо ManyToMany
    category = models.ForeignKey(
        ProductCategory,
        verbose_name="Категория",
        related_name="products",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Выберите категорию автомобиля"
    )

    main_image = models.ImageField("Главное изображение", upload_to="products/main/")
    alt_text = models.CharField(
        "Alt-текст фото",
        max_length=255,
        blank=True,
        help_text="Описание фото модели для Google и незрячих (главное фото, карточка, слайдер). Пусто — «{Бренд} {Модель}»"
    )
    card_image = models.ImageField(
        "Изображение для карточки",
        upload_to="products/cards/",
        blank=True,
        null=True
    )

    # ========== ПОЛЯ ДЛЯ СЛАЙДЕРА ==========
    slider_image = models.ImageField(
        "Изображение для слайдера",
        upload_to="products/slider/",
        blank=True,
        null=True,
        help_text="Рекомендуемый размер: 420x210px. Если не указано, используется main_image"
    )
    slider_year = models.CharField(
        "Год для слайдера",
        max_length=4,
        default="2025",
        help_text="Отображается в слайдере"
    )
    slider_price = models.CharField(
        "Цена для слайдера",
        max_length=100,
        blank=True,
        null=True,
        help_text="Например: '434 000 000 sum'"
    )
    slider_power = models.CharField(
        "Мощность для слайдера",
        max_length=50,
        blank=True,
        null=True,
        help_text="Например: '185 o.k.'"
    )
    slider_fuel_consumption = models.CharField(
        "Расход топлива для слайдера",
        max_length=50,
        blank=True,
        null=True,
        help_text="Например: '17 L/100km'"
    )
    slider_order = models.PositiveIntegerField(
        "Порядок в слайдере",
        default=0,
        help_text="Чем больше число, тем раньше появится в слайдере"
    )
    # ========================================

    is_active = models.BooleanField("Активен", default=True)
    is_featured = models.BooleanField(
        "Показывать на главной",
        default=False,
        help_text="Продукт будет добавлен в главный слайдер"
    )
    order = models.PositiveIntegerField("Порядок", default=0)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата обновления", auto_now=True)

    class Meta:
        verbose_name = "Контент - Автомобиль"
        verbose_name_plural = "Контент - Автомобили"
        ordering = ['order', 'title']

    def __str__(self):
        if self.category:
            return f"{self.title} ({self.category.name})"
        return self.title

    def get_slider_data(self):
        """Возвращает данные для слайдера в формате JSON"""
        return {
            'year': self.slider_year,
            'title': self.title,
            'price': self.slider_price or 'Запросить цену',
            'power': self.slider_power or '—',
            'mpg': self.slider_fuel_consumption or '—',
            'image': (self.slider_image or self.main_image).url if (self.slider_image or self.main_image) else None,
            'link': f'/products/{self.slug}/',
        }

    def get_absolute_url(self):
        return reverse('product_detail', args=[self.slug])

    @property
    def image_alt(self):
        """alt for the model's own images (task 12): admin alt_text, else "{Brand} {Model}"."""
        return ' '.join((self.alt_text or '').split()) or self.display_name

    @property
    def display_name(self):
        """Brand + title for headings and alt text; the brand is not repeated
        when the title already starts with it (case-insensitive, whole word)."""
        brand = (self.category.name or '').strip() if self.category else ''
        title = (self.title or '').strip()
        if not brand:
            return title
        lowered_title, lowered_brand = title.lower(), brand.lower()
        if lowered_title == lowered_brand or lowered_title.startswith(lowered_brand + ' '):
            return title
        return f"{brand} {title}"


class ProductTrim(models.Model):
    """Avtomobil komplektatsiyalari va narxlari"""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='trims',
        verbose_name="Автомобиль"
    )
    name = models.CharField(
        "Комплектация",
        max_length=100,
        help_text="Masalan: Comfort, Premium yoki Luxury"
    )
    price = models.PositiveBigIntegerField(
        "Цена (UZS)",
        blank=True,
        null=True,
        help_text="Narxni faqat raqam bilan kiriting"
    )
    engine = models.CharField(
        "Двигатель",
        max_length=100,
        blank=True
    )
    power = models.CharField(
        "Мощность",
        max_length=100,
        blank=True
    )
    transmission = models.CharField(
        "Коробка передач",
        max_length=100,
        blank=True
    )
    fuel_consumption = models.CharField(
        "Расход топлива",
        max_length=100,
        blank=True
    )
    dimensions = models.CharField(
        "Габариты",
        max_length=100,
        blank=True
    )
    order = models.PositiveIntegerField(
        "Порядок",
        default=0
    )
    is_active = models.BooleanField(
        "Активна",
        default=True
    )

    class Meta:
        verbose_name = "Комплектация автомобиля"
        verbose_name_plural = "Комплектации автомобилей"
        ordering = ['order', 'name']
    @property
    def formatted_price(self):
        if self.price is None:
            return ""
        return f"{self.price:,}".replace(",", " ")
    def __str__(self):
        return f"{self.product.title} — {self.name}"


class ParameterCategory(models.Model):
    """
    Категории параметров: — ДИНАМИК.
    c помощью функции modeltranslation автоматически создаются поля name_uz, name_ru, name_en.
    """
    name = models.CharField("Nomi", max_length=255)
    slug = models.SlugField(
        "«Слуг (кодекс)»",
        max_length=100,
        unique=True,
        help_text="«Например: двигатель, вес, кабина. Только латинские буквы и тире»."
    )
    order = models.PositiveIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Категория параметра"
        verbose_name_plural = "Категории параметров"
        ordering = ['order', 'name']
        
    def __str__(self):
        return self.name
    def save(self, *args, **kwargs):
        # Функция импорта позволяет преобразовывать кириллические или другие символы, не относящиеся к ASCII, в символы ASCII (unidecode) и конвертировать их в URL-совместимый "slug" (slugify).

       # Автоматическая генерация Slug (аналогично ProductCategory)
        if not self.slug:
            from django.utils.text import slugify
            from unidecode import unidecode
            name_for_slug = (
                getattr(self, 'name_uz', None) or
                getattr(self, 'name_ru', None) or
                self.name or
                "param-category"
            )
            base_slug = slugify(unidecode(name_for_slug))
            slug = base_slug
            counter = 1
            while ParameterCategory.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
            # Результат: Если пользователь не указывает URL-адрес вручную, автоматически генерируется безопасный, ASCII-код и уникальный URL-адрес на основе имени объекта.
        super().save(*args, **kwargs)

class ProductParameter(models.Model):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='parameters',
        verbose_name='Продукт'
    )
    category = models.ForeignKey(
        ParameterCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='parameters',
        verbose_name='Категория параметра'
    )
    text = models.CharField("Параметр", max_length=500)
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Параметр"
        verbose_name_plural = "Параметры машины"
        ordering = ['category__order', 'order']

    def __str__(self):
        category_name = self.category.name if self.category else "Без категории"
        return f"{category_name}: {self.text}"


class ProductFeature(models.Model):
    """Характеристики с иконками"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='features')
    icon = models.ForeignKey(FeatureIcon, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField("Название", max_length=100)
    order = models.PositiveIntegerField("Порядок", default=0, blank=True)

    class Meta:
        verbose_name = "Характеристика"
        verbose_name_plural = "Характеристики с иконками"
        ordering = ['order']

    def save(self, *args, **kwargs):
        # Если order не задан (0 или пустой), ставим следующий по порядку
        if not self.order and self.product_id:
            max_order = ProductFeature.objects.filter(
                product=self.product
            ).exclude(pk=self.pk).aggregate(
                models.Max('order')
            )['order__max'] or 0
            self.order = max_order + 1
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class ProductCardSpec(models.Model):
    """Характеристики для карточки"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='card_specs')
    icon = models.ForeignKey(FeatureIcon, on_delete=models.SET_NULL, null=True, blank=True)
    value = models.CharField("Значение", max_length=100)
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Характеристика карточки"
        verbose_name_plural = "Характеристики карточки"
        ordering = ['order']

    def __str__(self):
        return self.value


class ProductGallery(models.Model):
    """Галерея продукта"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='gallery')
    image = models.ImageField("Изображение", upload_to="products/gallery/")
    alt_text = models.CharField(
        "Alt-текст фото",
        max_length=255,
        blank=True,
        help_text="Что на фото (например, салон, вид сзади). Пусто — «{Бренд} {Модель}, фото N»"
    )
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Фото галереи"
        verbose_name_plural = "Галерея"
        ordering = ['order']

    def __str__(self):
        return f"Фото {self.order + 1}"

# ========== 04. ЗАЯВКИ ==========

class ContactForm(models.Model):
    """Общие заявки с сайта"""
    name = models.CharField("Имя", max_length=255)
    region = models.CharField("Регион", max_length=100, choices=REGION_CHOICES)
    phone = models.CharField("Телефон", max_length=50)

    product = models.CharField(
        "Модель техники",
        max_length=200,
        blank=True,
        null=True,
        help_text="Какую модель автомобиля интересует клиента"
    )

    referer = models.URLField(
        "Referer (откуда пришёл)",
        max_length=500,
        blank=True,
        null=True,
        help_text="URL страницы, с которой отправлена заявка"
    )

    utm_data = models.TextField(
        "UTM метки",
        blank=True,
        null=True,
        help_text="UTM метки в JSON формате"
    )

    visitor_uid = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="amoCRM Visitor UID"
    )

    created_at = models.DateTimeField("Дата", auto_now_add=True)
    message = models.TextField("Сообщение", blank=True, default='')
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default='new')
    priority = models.CharField("Приоритет", max_length=10, choices=PRIORITY_CHOICES, default='medium')
    manager = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='uz_contacts',
        verbose_name='Менеджер'
    )
    admin_comment = models.TextField("Комментарий", blank=True, null=True)

    # Поля amoCRM (уже есть ниже)
    amocrm_status = models.CharField(
        "Статус amoCRM",
        max_length=20,
        choices=[
            ('pending', 'Ожидает отправки'),
            ('sent', 'Успешно отправлено'),
            ('failed', 'Ошибка отправки'),
        ],
        default='pending',
        db_index=True,
        help_text="Статус отправки в amoCRM"
    )

    amocrm_lead_id = models.CharField(
        "ID лида в amoCRM",
        max_length=50,
        blank=True,
        null=True,
        help_text="ID лида после успешной отправки"
    )

    amocrm_sent_at = models.DateTimeField(
        "Дата отправки в amoCRM",
        blank=True,
        null=True
    )

    amocrm_error = models.TextField(
        "Ошибка amoCRM",
        blank=True,
        null=True,
        help_text="Текст последней ошибки при отправке"
    )

    class Meta:
        verbose_name = "Заявки - Общая заявка"
        verbose_name_plural = "Заявки - Общие заявки"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.phone} ({self.created_at.strftime('%d.%m.%Y')})"

# ========== 05. ВАКАНСИИ ==========

class Vacancy(models.Model):
    """Вакансии компании"""
    title = models.CharField("Название", max_length=255)
    slug = models.SlugField("URL", max_length=255, unique=True)
    short_description = models.TextField("Описание", max_length=500, blank=True)
    contact_info = models.TextField("Контакты", default='Присылайте резюме на info@autoliga.uz')
    is_active = models.BooleanField("Активна", default=True)
    order = models.PositiveIntegerField("Порядок", default=0)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата обновления", auto_now=True)

    class Meta:
        verbose_name = "Вакансии - Вакансия"
        verbose_name_plural = "Вакансии - Вакансии"
        ordering = ['order', '-created_at']

    def __str__(self):
        # ✅ Улучшенный вывод для истории версий
        status = "✅ Активна" if self.is_active else "❌ Неактивна"
        return f"{self.title} — {status}"

    def get_applications_count(self):
        return self.applications.count()

class VacancyResponsibility(models.Model):
    """Обязанности вакансии"""
    vacancy = models.ForeignKey(Vacancy, on_delete=models.CASCADE, related_name='responsibilities')
    title = models.CharField("Заголовок", max_length=255, blank=True)
    text = models.TextField("Описание")
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Обязанность"
        verbose_name_plural = "Обязанности"
        ordering = ['order']

    def __str__(self):
        return self.title or self.text[:50]

class VacancyRequirement(models.Model):
    """Требования к кандидату"""
    vacancy = models.ForeignKey(Vacancy, on_delete=models.CASCADE, related_name='requirements')
    text = models.CharField("Требование", max_length=500)
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Требование"
        verbose_name_plural = "Требования"
        ordering = ['order']

    def __str__(self):
        return self.text[:50]

class VacancyCondition(models.Model):
    """Условия работы"""
    vacancy = models.ForeignKey(Vacancy, on_delete=models.CASCADE, related_name='conditions')
    text = models.CharField("Условие", max_length=500)
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Условие"
        verbose_name_plural = "Условия"
        ordering = ['order']

    def __str__(self):
        return self.text[:50]

class VacancyIdealCandidate(models.Model):
    """Портрет идеального кандидата"""
    vacancy = models.ForeignKey(Vacancy, on_delete=models.CASCADE, related_name='ideal_candidates')
    text = models.CharField("Качество", max_length=500)
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Портрет кандидата"
        verbose_name_plural = "Портрет кандидата"
        ordering = ['order']

    def __str__(self):
        return self.text[:50]

class JobApplication(models.Model):
    """Заявки на вакансии"""
    vacancy = models.ForeignKey(
        Vacancy,
        on_delete=models.CASCADE,
        related_name='applications',
        verbose_name='Вакансия'
    )
    region = models.CharField("Регион", max_length=100, choices=REGION_CHOICES)
    resume = models.FileField("Резюме", upload_to='resumes/%Y/%m/')
    applicant_name = models.CharField("ФИО", max_length=255, blank=True)
    applicant_phone = models.CharField("Телефон", max_length=50, blank=True)
    applicant_email = models.EmailField("Email", blank=True)
    created_at = models.DateTimeField("Дата", auto_now_add=True)
    is_processed = models.BooleanField("Рассмотрено", default=False)
    admin_comment = models.TextField("Комментарий HR", blank=True, null=True)

    class Meta:
        verbose_name = "Заявки - Заявка на вакансию"
        verbose_name_plural = "Заявки - Заявки на вакансии"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.vacancy.title} - {self.region}"

    def get_file_size(self):
        """Размер файла резюме в MB"""
        return round(self.resume.size / (1024 * 1024), 2) if self.resume else 0

# ========== amoCRM ТОКЕНЫ ==========

class AmoCRMToken(models.Model):
    """Хранение токенов доступа к amoCRM API"""
    access_token = models.TextField("Access Token")
    refresh_token = models.TextField("Refresh Token")
    expires_at = models.DateTimeField("Истекает")
    updated_at = models.DateTimeField("Последнее обновление", auto_now=True)

    class Meta:
        verbose_name = "amoCRM Токен"
        verbose_name_plural = "amoCRM Токены"

    def __str__(self):
        from django.utils import timezone
        if self.expires_at and self.expires_at > timezone.now():
            return f"✅ Токен валиден до {self.expires_at.strftime('%d.%m.%Y %H:%M')}"
        else:
            return f"❌ Токен истёк или не настроен"

    def save(self, *args, **kwargs):
        # Всегда только 1 запись в таблице
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_instance(cls):
        """Получить единственный экземпляр токена"""
        obj, created = cls.objects.get_or_create(
            pk=1,
            defaults={
                'access_token': '',
                'refresh_token': '',
                'expires_at': timezone.now() - timedelta(days=1)  # ← В ПРОШЛОМ!
            }
        )
        return obj

    def is_expired(self):
        """Проверка: токен истёк или скоро истечёт?"""

        if not self.access_token or not self.refresh_token:
            return True

        # Обновляем за 1 час до истечения
        return timezone.now() + timedelta(hours=1) >= self.expires_at\

# ========== 07. DILERLAR ==========

DEALER_REGION_CHOICES = [
    ('qoraqalpogiston', "Qoraqalpog'iston Respublikasi"),
    ('xorazm', 'Xorazm viloyati'),
    ('buxoro', 'Buxoro viloyati'),
    ('navoiy', 'Navoiy viloyati'),
    ('samarqand', 'Samarqand viloyati'),
    ('qashqadaryo', 'Qashqadaryo viloyati'),
    ('surxondaryo', 'Surxondaryo viloyati'),
    ('jizzax', 'Jizzax viloyati'),
    ('sirdaryo', 'Sirdaryo viloyati'),
    ('toshkent-viloyati', 'Toshkent viloyati'),
    ('toshkent-shahri', 'Toshkent shahri'),
    ('namangan', 'Namangan viloyati'),
    ('andijon', 'Andijon viloyati'),
    ('fargona', "Farg'ona viloyati"),
]

class Dealer(models.Model):
    """Rasmiy diler markazlari"""
    name = models.CharField("Nomi", max_length=255)
    region = models.CharField("Viloyat", max_length=50, choices=DEALER_REGION_CHOICES)
    address = models.CharField("Manzil", max_length=500, blank=True)
    phone = models.CharField("Telefon", max_length=100, blank=True)
    working_hours = models.CharField("Ish vaqti", max_length=100, blank=True, help_text="Masalan: Du-Yak 9:00 - 18:00")
    instagram = models.URLField("Instagram", blank=True, null=True)
    telegram = models.URLField("Telegram", blank=True, null=True)
    facebook = models.URLField("Facebook", blank=True, null=True)
    youtube = models.URLField("YouTube", blank=True, null=True)
    logo = models.ImageField("Logo", upload_to="dealers/logos/", blank=True, null=True)
    latitude = models.DecimalField(
        "Kenglik (Latitude)", max_digits=9, decimal_places=6,
        blank=True, null=True,
        help_text="Google Maps dan oling. Misol: 41.299496"
    )
    longitude = models.DecimalField(
        "Uzunlik (Longitude)", max_digits=9, decimal_places=6,
        blank=True, null=True,
        help_text="Google Maps dan oling. Misol: 69.240073"
    )
    description = models.TextField(
        "Tavsif", blank=True,
        help_text="Diler markazi haqida qisqacha ma'lumot"
    )

    seo_title = models.CharField(
        "SEO sarlavha",
        max_length=65,
        blank=True,
        help_text="Masalan: Geely Yunusobod — rasmiy diler | AUTOLIGA"
    )
    seo_description = models.CharField(
        "SEO tavsif",
        max_length=160,
        blank=True,
        help_text="Google qidiruv natijasi uchun filial tavsifi"
    )

    is_active = models.BooleanField("Faol", default=True)
    order = models.PositiveIntegerField("Tartib", default=0)
    # Page address /dealers/<slug>/, entered by hand. Empty: the page stays /dealers/<id>/.
    # At least one letter: an all-digit slug would be taken for an id by dealers/<int:pk>/.
    slug = models.SlugField(
        "Slug (URL)", max_length=100, unique=True, null=True, blank=True,
        validators=[RegexValidator(
            r'^(?=[a-z0-9-]*[a-z])[a-z0-9]+(?:-[a-z0-9]+)*$',
            "Faqat kichik lotin harflari, raqamlar va chiziqcha (-), kamida bitta harf. Masalan: jetour-yunusobod",
        )],
        help_text="Sahifa manzili /dealers/<slug>/. Masalan: jetour-yunusobod. Bo'sh bo'lsa: /dealers/<id>/. "
                  "O'zgartirilsa eski manzil yangisiga 301 bilan yo'naltiriladi.",
    )
    updated_at = models.DateTimeField("Yangilangan", auto_now=True, null=True)

    class Meta:
        verbose_name = " - Diler"
        verbose_name_plural = "Dilerlar - Diler markazlari"
        ordering = ['order', 'name']

    def __str__(self):
        return f"{self.name} ({self.get_region_display()})"

    def clean(self):
        # empty -> NULL: several dealers without a slug do not clash on unique
        self.slug = (self.slug or '').strip() or None

    def save(self, *args, **kwargs):
        self.slug = (self.slug or '').strip() or None
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        from django.urls import reverse
        if self.slug:
            return reverse('dealer_detail', kwargs={'slug': self.slug})
        return reverse('dealer_detail', kwargs={'pk': self.pk})


class DealerImage(models.Model):
    """Diler markazi fotogalereyasi"""
    dealer = models.ForeignKey(
        Dealer,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name="Diler markazi"
    )
    image = models.ImageField(
        "Rasm",
        upload_to="dealers/gallery/%Y/",
        help_text="Salon rasmi. Tavsiya: 1200x800px"
    )
    caption = models.CharField("Sarlavha", max_length=255, blank=True)
    order = models.PositiveIntegerField("Tartib", default=0)

    class Meta:
        verbose_name = "Diler rasmi"
        verbose_name_plural = "Diler rasmlari"
        ordering = ['order']

    def __str__(self):
        return f"{self.dealer.name} — rasm #{self.order}"


# ========== 08. ОТЗЫВЫ КЛИЕНТОВ ==========

REVIEW_STATUS_CHOICES = [
    ('pending', 'На модерации'),
    ('approved', 'Одобрен'),
    ('rejected', 'Отклонён'),
]

class Review(models.Model):
    """Отзывы клиентов на сайте"""
    name = models.CharField("Имя клиента", max_length=150)
    rating = models.PositiveSmallIntegerField(
        "Оценка",
        default=5,
        help_text="От 1 до 5"
    )
    text = models.TextField("Текст отзыва", max_length=2000)
    avatar = models.ImageField(
        "Фото аватара",
        upload_to="reviews/avatars/%Y/%m/",
        blank=True,
        null=True,
        help_text="Максимум 5 МБ, JPG/PNG"
    )
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=REVIEW_STATUS_CHOICES,
        default='pending',
        db_index=True
    )
    is_verified = models.BooleanField(
        "Проверен",
        default=False,
        help_text="Отображать значок «Проверено» рядом с именем"
    )
    admin_comment = models.TextField(
        "Комментарий модератора",
        blank=True,
        null=True,
        help_text="Внутренний комментарий, не показывается на сайте"
    )
    ip_address = models.GenericIPAddressField(
        "IP адрес",
        blank=True,
        null=True,
        help_text="IP адрес отправителя"
    )
    created_at = models.DateTimeField("Дата отправки", auto_now_add=True)
    moderated_at = models.DateTimeField("Дата модерации", blank=True, null=True)

    class Meta:
        verbose_name = "Отзыв клиента"
        verbose_name_plural = "Отзывы клиентов"
        ordering = ['-created_at']

    def __str__(self):
        status_icon = {'pending': '🕐', 'approved': '✅', 'rejected': '❌'}.get(self.status, '')
        return f"{status_icon} {self.name} — {'★' * self.rating} ({self.created_at.strftime('%d.%m.%Y')})"


# ========== Bot telegram   ==========
class TelegramUser(models.Model):
    """Telegram botdan kelgan foydalanuvchilar"""

    telegram_id = models.BigIntegerField(
        "Telegram ID",
        unique=True,
        db_index=True
    )
    username = models.CharField(
        "Username",
        max_length=100,
        blank=True,
        null=True
    )
    first_name = models.CharField(
        "Ismi",
        max_length=150,
        blank=True,
        null=True
    )
    age = models.IntegerField("Yosh", blank=True, null=True)

    phone = models.CharField(
        "Telefon",
        max_length=20,
        blank=True,
        null=True
    )
    region = models.CharField(
        "Viloyat",
        max_length=200,
        blank=True,
        null=True
    )
    language = models.CharField(
        "Til",
        max_length=10,
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(
        "Ro'yxatdan o'tgan sana",
        auto_now_add=True
    )

    class Meta:
        verbose_name = "Telegram foydalanuvchi"
        verbose_name_plural = "Telegram foydalanuvchilar"
        ordering = ['-created_at']

    def __str__(self):
        return f"@{self.username or self.telegram_id} - {self.phone or '-'}"


# ========== 09. ТЕСТ-ДРАЙВ ==========

TEST_DRIVE_STATUS_CHOICES = [
    ('new', 'Новая'),
    ('confirmed', 'Подтверждена'),
    ('completed', 'Завершена'),
    ('cancelled', 'Отменена'),
]

TIME_SLOT_CHOICES = [
    ('10:00', '10:00'),
    ('10:30', '10:30'),
    ('11:00', '11:00'),
    ('11:30', '11:30'),
    ('12:00', '12:00'),
    ('12:30', '12:30'),
    ('13:00', '13:00'),
    ('13:30', '13:30'),
    ('14:00', '14:00'),
    ('14:30', '14:30'),
    ('15:00', '15:00'),
    ('15:30', '15:30'),
    ('16:00', '16:00'),
    ('16:30', '16:30'),
    ('17:00', '17:00'),
]

class TestDriveRequest(models.Model):
    """Заявки на тест-драйв"""
    name = models.CharField("ФИО", max_length=255)
    phone = models.CharField("Телефон", max_length=50)
    dealer = models.ForeignKey(
        Dealer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Дилерский центр",
        related_name='test_drive_requests'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Модель автомобиля",
        related_name='test_drive_requests'
    )
    preferred_date = models.DateField("Желаемая дата")
    preferred_time = models.CharField(
        "Желаемое время",
        max_length=5,
        choices=TIME_SLOT_CHOICES
    )
    agree_terms = models.BooleanField("Согласие на обработку данных", default=False)

    status = models.CharField(
        "Статус",
        max_length=20,
        choices=TEST_DRIVE_STATUS_CHOICES,
        default='new',
        db_index=True
    )
    admin_comment = models.TextField("Комментарий менеджера", blank=True, null=True)
    ip_address = models.GenericIPAddressField("IP адрес", blank=True, null=True)

    referer = models.URLField("Referer", max_length=500, blank=True, null=True)
    utm_data = models.TextField("UTM метки", blank=True, null=True)
    visitor_uid = models.CharField("amoCRM Visitor UID", max_length=100, blank=True, null=True)

    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата обновления", auto_now=True)

    class Meta:
        verbose_name = "Заявки - Тест-драйв"
        verbose_name_plural = "Заявки - Тест-драйвы"
        ordering = ['-created_at']

    def __str__(self):
        product_name = self.product.title if self.product else "—"
        dealer_name = self.dealer.name if self.dealer else "—"
        return f"{self.name} — {product_name} @ {dealer_name} ({self.preferred_date} {self.preferred_time})"


# ========== 10. КОМАНДА — МЕНЕДЖЕРЫ ФИЛИАЛОВ ==========

class BranchManager(models.Model):
    """Менеджеры филиалов (дилерских центров)"""
    full_name = models.CharField("ФИО", max_length=255)
    position = models.CharField(
        "Должность",
        max_length=100,
        help_text="Например: Старший менеджер, Руководитель филиала"
    )
    photo = models.ImageField(
        "Фото",
        upload_to="team/managers/%Y/",
        help_text="Рекомендуемый размер: 400x400px, квадратное фото"
    )
    dealer = models.ForeignKey(
        Dealer,
        on_delete=models.CASCADE,
        verbose_name="Филиал (дилерский центр)",
        related_name='managers'
    )
    phone = models.CharField("Телефон", max_length=50, blank=True)
    is_active = models.BooleanField("Активен", default=True)
    order = models.PositiveIntegerField("Порядок", default=0)
    created_at = models.DateTimeField("Дата добавления", auto_now_add=True)

    class Meta:
        verbose_name = "Команда - Менеджер"
        verbose_name_plural = "Команда - Менеджеры филиалов"
        ordering = ['dealer__order', 'order', 'full_name']

    def __str__(self):
        return f"{self.full_name} — {self.position} ({self.dealer.name})"

    @property
    def photo_alt(self):
        """alt for the manager photo (task 12): "{Name}, {position}"."""
        return ', '.join(part for part in (' '.join((self.full_name or '').split()), ' '.join((self.position or '').split())) if part)


# ========== SEO - РЕДИРЕКТЫ 301 (task 13) ==========

class Redirect(models.Model):
    """301 со старого адреса. Срабатывает только если по старому адресу страницы нет (404).
    Смена slug модели, бренда или новости создаёт запись автоматически (main/redirects.py)."""
    old_path = models.CharField(
        "Старый адрес",
        max_length=500,
        unique=True,
        help_text="Путь без домена и языка, например /products/soueast/. Версии /ru/ и /en/ и параметры (?utm_...) работают автоматически."
    )
    target_product = models.ForeignKey(
        'Product', on_delete=models.CASCADE, null=True, blank=True,
        related_name='redirects', verbose_name="Модель (цель)"
    )
    target_brand = models.ForeignKey(
        'ProductCategory', on_delete=models.CASCADE, null=True, blank=True,
        related_name='redirects', verbose_name="Бренд (цель)"
    )
    target_news = models.ForeignKey(
        'News', on_delete=models.CASCADE, null=True, blank=True,
        related_name='redirects', verbose_name="Новость (цель)"
    )
    target_url = models.CharField(
        "Адрес (цель)",
        max_length=500,
        blank=True,
        help_text="Если цель не модель/бренд/новость: путь на сайте (/dealers/) или полный адрес другого сайта."
    )
    is_active = models.BooleanField("Активен", default=True)
    is_automatic = models.BooleanField("Создан автоматически (смена slug)", default=False, editable=False)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    class Meta:
        verbose_name = "SEO - Редирект 301"
        verbose_name_plural = "SEO - Редиректы 301"
        ordering = ['-created_at']

    def __str__(self):
        from .redirects import target_location
        location, _internal = target_location(self)
        return f"{self.old_path} → {location or '—'}"

    def clean(self):
        from .redirects import validate
        validate(self)

    def save(self, *args, **kwargs):
        from .redirects import after_save, collapse, normalize_path, points_to_itself
        self.old_path = normalize_path(self.old_path)
        collapse(self)
        if points_to_itself(self):
            raise ValueError(f"Redirect {self.old_path} points to itself")
        super().save(*args, **kwargs)
        after_save(self)
