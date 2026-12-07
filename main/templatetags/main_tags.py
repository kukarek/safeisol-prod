from django import template
from django.contrib.staticfiles import finders

register = template.Library()


@register.filter
def webp(path):
    """Подставляет .webp-версию картинки, если она сгенерирована.

    PNG-фотографии весят в 5-10 раз больше WebP. Рядом с каждым тяжёлым
    PNG лежит одноимённый .webp; если его нет, возвращаем исходный путь,
    поэтому фильтр безопасен для любых картинок.
    """
    if not isinstance(path, str) or not path:
        return path
    low = path.lower()
    if low.endswith(".webp"):
        return path
    if low.endswith(".png"):
        candidate = path[:-4] + ".webp"
        try:
            if finders.find(f"main/media/{candidate}"):
                return candidate
        except Exception:
            return path
    return path


@register.inclusion_tag('main/header.html')
def header(cat_selected=None):
    """
    Renders the header template with the selected category.
    If a category is selected, it is passed to the template context.
    """
    if cat_selected:
        return {'cat_selected': cat_selected}
    else:
        return {}

@register.inclusion_tag('main/footer.html')
def footer():
    """
    Renders the footer template.
    This template does not require any specific context data.
    """
    return {}

@register.inclusion_tag('main/carousel.html')
def carousel():
    """
    Renders the carousel template.
    This template does not require any specific context data.
    """
    return {}

