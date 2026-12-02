from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver
from django.core.cache import cache


LANGUAGES = ('uz', 'ru', 'en')


def _clear_bot_cache(model_name, instance=None):
    """Bot API cache ni tozalash вЂ” model o'zgarganda avtomatik chaqiriladi."""
    if model_name == 'ProductCategory':
        for lang in LANGUAGES:
            cache.delete(f'bot:brands:{lang}')
            # Brand o'zgarganda unga tegishli cars cache ham eskiradi
            cache.delete(f'bot:cars:{instance.id}:{lang}') if instance else None

    elif model_name == 'Product':
        for lang in LANGUAGES:
            if instance and instance.category_id:
                cache.delete(f'bot:cars:{instance.category_id}:{lang}')
            cache.delete(f'bot:car:{instance.id}:{lang}') if instance else None

    elif model_name == 'Dealer':
        for lang in LANGUAGES:
            cache.delete(f'bot:dealers:{lang}')


@receiver(post_save, sender='main.ProductCategory')
@receiver(post_delete, sender='main.ProductCategory')
def clear_brand_cache(sender, instance, **kwargs):
    _clear_bot_cache('ProductCategory', instance)


@receiver(post_save, sender='main.Product')
@receiver(post_delete, sender='main.Product')
def clear_product_cache(sender, instance, **kwargs):
    _clear_bot_cache('Product', instance)


@receiver(post_save, sender='main.Dealer')
@receiver(post_delete, sender='main.Dealer')
def clear_dealer_cache(sender, instance, **kwargs):
    _clear_bot_cache('Dealer', instance)


# ========== Slug history -> 301 (SEO task 13) ==========

@receiver(pre_save, sender='main.Product')
@receiver(pre_save, sender='main.ProductCategory')
@receiver(pre_save, sender='main.News')
@receiver(pre_save, sender='main.Dealer')
def remember_old_slug(sender, instance, **kwargs):
    instance._old_slug = None
    if instance.pk:
        old = sender.objects.filter(pk=instance.pk).values_list('slug', flat=True).first()
        if old and old != instance.slug:
            instance._old_slug = old


@receiver(post_save, sender='main.Product')
@receiver(post_save, sender='main.ProductCategory')
@receiver(post_save, sender='main.News')
@receiver(post_save, sender='main.Dealer')
def save_slug_history(sender, instance, created, **kwargs):
    old_slug = getattr(instance, '_old_slug', None)
    if old_slug and not created and not kwargs.get('raw'):
        from main.redirects import record_slug_change
        record_slug_change(instance, old_slug)
        instance._old_slug = None


# ========== WebP copies of uploaded images (SEO task 11) ==========

@receiver(post_save, sender='main.Product')
@receiver(post_save, sender='main.ProductGallery')
@receiver(post_save, sender='main.News')
@receiver(post_save, sender='main.NewsBlock')
def make_responsive_copies(sender, instance, **kwargs):
    """480/960/1600 WebP copies for new or replaced images; existing current copies are skipped.
    Errors are logged, never raised (an admin save must not fail because of a picture)."""
    if kwargs.get('raw'):
        return
    from main.images import generate_for_instance
    generate_for_instance(instance)
