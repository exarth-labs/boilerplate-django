from django import template

register = template.Library()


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


@register.simple_tag
def model_verbose_name(obj):
    return obj._meta.verbose_name


@register.simple_tag
def model_app_name(obj):
    return obj._meta.app_label.capitalize()
