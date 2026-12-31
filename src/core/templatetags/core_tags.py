from django import template
from django.conf import settings
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.text import capfirst

register = template.Library()


@register.filter
def device(user_agent):
    """'Chrome on macOS' from a browser's long description. A guess: a browser can call itself anything."""
    browsers = (('Edg', 'Edge'), ('OPR/', 'Opera'), ('Firefox', 'Firefox'), ('FxiOS', 'Firefox'), ('CriOS', 'Chrome'),
                ('Chrome', 'Chrome'), ('Safari', 'Safari'))
    systems = (('iPhone', 'iPhone'), ('iPad', 'iPad'), ('Android', 'Android'), ('Windows', 'Windows'),
               ('Mac OS', 'macOS'), ('CrOS', 'ChromeOS'), ('Linux', 'Linux'))
    browser = next((name for mark, name in browsers if mark in user_agent), 'Unknown browser')
    system = next((name for mark, name in systems if mark in user_agent), None)
    return f'{browser} on {system}' if system else browser


@register.simple_tag
def relative_url(value, field_name, urlencode=None):
    """Return a query string with field_name set to value, keeping the other parameters."""
    url = '?{}={}'.format(field_name, value)
    if urlencode:
        querystring = urlencode.split('&')
        filtered_querystring = filter(lambda p: p.split('=')[0] != field_name, querystring)
        encoded_querystring = '&'.join(filtered_querystring)
        url = '{}&{}'.format(url, encoded_querystring)
    return url


@register.filter
def check_null(value):
    return value or "-"


@register.filter
def startswith(value, prefix):
    return value.startswith(prefix)


@register.simple_tag
def model_verbose_name(obj):
    return obj._meta.verbose_name


@register.simple_tag
def model_verbose_name_plural(obj):
    return capfirst(obj._meta.verbose_name_plural)


@register.simple_tag
def brand_color(kind='name'):
    """BRAND_COLOR from the settings: its Tabler name, or its 'hex' value for emails, which have no Tabler."""
    return settings.BRAND_COLORS[settings.BRAND_COLOR] if kind == 'hex' else settings.BRAND_COLOR


@register.simple_tag
def icon(name, css_class=''):
    """Draw an icon from static/img/icons.svg."""
    return format_html(
        '<svg class="icon {}" aria-hidden="true"><use href="{}#{}"/></svg>', css_class, static('img/icons.svg'), name,
    )
