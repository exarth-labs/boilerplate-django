"""Numbers and chart shapes for the dashboard. Every number is read from the database."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from src.apps.whisper.models import EmailNotification

DAYS = 30


def percent(part, whole):
    return round(100 * part / whole) if whole else 0


def user_stats():
    User = get_user_model()
    today = timezone.localdate()
    days = [today - timedelta(days=back) for back in range(2 * DAYS - 1, -1, -1)]
    totals = User.objects.aggregate(
        total=Count('pk'),
        active=Count('pk', filter=Q(is_active=True)),
        staff=Count('pk', filter=Q(is_staff=True)),
    )
    per_day = dict(
        User.objects.filter(date_joined__gte=timezone.now() - timedelta(days=2 * DAYS + 1))
        .annotate(day=TruncDate('date_joined')).values_list('day').annotate(Count('pk')).order_by('day')
    )
    counts = [per_day.get(day, 0) for day in days]
    before, now = counts[:DAYS], counts[DAYS:]
    running = totals['total'] - sum(now)
    growth = [running := running + count for count in now]
    return {
        **totals,
        'active_percent': percent(totals['active'], totals['total']),
        'new': sum(now),
        'new_percent': percent(sum(now), totals['total']),
        'change': percent(sum(now) - sum(before), sum(before)) if sum(before) else None,
        'today': now[-1],
        'week': sum(now[-7:]),
        'groups': Group.objects.count(),
        'first_day': days[DAYS],
        'last_day': today,
        'chart': bar_chart(days[DAYS:], now),
        'growth_line': line(growth),
        'recent': User.objects.order_by('-date_joined')[:6],
    }


def email_stats():
    return EmailNotification.objects.aggregate(
        sent=Count('pk', filter=Q(status='sent')),
        failed=Count('pk', filter=Q(status__in=('failed', 'retry'))),
    )


def bar_chart(days, counts, step=20, width=12, height=200):
    """One column for each day, on a scale that ends at an even number above the highest day."""
    top = max(2, max(counts) + max(counts) % 2)
    return {
        'top': top,
        'middle': top // 2,
        'bars': [{
            'day': day,
            'count': count,
            'column': number * step,
            'x': number * step + (step - width) // 2,
            'y': height - round(height * count / top),
            'height': round(height * count / top),
        } for number, (day, count) in enumerate(zip(days, counts))],
    }


def line(values, width=300, height=60):
    """SVG points from left to right. The lowest value is near the bottom, the highest near the top."""
    low, span = min(values), (max(values) - min(values)) or 1
    return ' '.join(
        f'{round(number * width / (len(values) - 1))},{round(height - 4 - (height - 8) * (value - low) / span)}'
        for number, value in enumerate(values)
    )
