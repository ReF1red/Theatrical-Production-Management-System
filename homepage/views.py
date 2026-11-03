from django.db.models import Count, Q, Sum
from django.shortcuts import render
from django.utils import timezone

from performances.models import Show
from repertoire.models import Production
from reservations.models import Booking
from reservations.queries import booking_statistics

from . import legacy_views
from .data import orm_view


@orm_view(legacy_views.index)
def index(request):
    return render(request, 'homepage/index.html', {
        'title': 'Главная', 'section': 'home',
        'counters': {
            'productions': Production.objects.count(),
            'shows': Show.objects.count(),
            'active': Booking.objects.exclude(is_cancelled=True).count(),
        },
        'upcoming': Show.objects.select_related('production').filter(
            datetime__date__gte=timezone.localdate(),
        )[:3],
        'productions': Production.objects.all()[:2],
    })


@orm_view(legacy_views.statistics)
def statistics(request):
    try:
        threshold = int(request.GET.get('threshold', '0'))
        if not 0 <= threshold <= 1_000_000:
            raise ValueError
    except ValueError:
        return render(request, 'homepage/statistics.html', {
            'error': 'Введите порог от 0 до 1000000.',
            'title': 'Статистика', 'section': 'statistics',
        }, status=400)
    active = Q(shows__bookings__is_cancelled=False)
    productions = Production.objects.annotate(
        show_count=Count('shows', distinct=True),
        booking_count=Count('shows__bookings', filter=active),
        revenue=Sum('shows__bookings__price', filter=active, default=0),
    ).order_by('-booking_count', 'pk')
    halls = Show.objects.order_by().values('hall').annotate(
        show_count=Count('pk', distinct=True),
        booking_count=Count('bookings',
                            filter=Q(bookings__is_cancelled=False)),
        revenue=Sum('bookings__price',
                    filter=Q(bookings__is_cancelled=False), default=0),
    ).order_by('hall')
    return render(request, 'homepage/statistics.html', {
        'title': 'Статистика', 'section': 'statistics',
        'stats': booking_statistics(), 'productions': productions,
        'halls': halls, 'popular': productions.filter(
            booking_count__gt=threshold,
        ), 'threshold': threshold,
    })


def page_not_found(request, exception):
    return legacy_views.page_not_found(request, exception)
