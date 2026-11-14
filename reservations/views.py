from datetime import date

from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from homepage.data import orm_view
from homepage.presentation import ZONE_NAMES
from performances.models import Show

from . import legacy_views
from .models import Booking
from .queries import booking_statistics

ORDERING = {
    'newest': ('-pk',), 'oldest': ('pk',),
    'date': ('show__datetime', 'pk'), 'price': ('price', 'pk'),
    '-price': ('-price', 'pk'),
    'production': ('show__production__title', 'pk'),
}


@orm_view(legacy_views.bookings)
def bookings(request):
    status = request.GET.get('status', 'all')
    sort = request.GET.get('sort', 'newest')
    query = request.GET.get('q', '').strip()
    selected_date = request.GET.get('date', '')
    show_id = request.GET.get('show', '')
    items = Booking.objects.select_related('show__production')
    try:
        if (status not in {'all', 'active', 'cancelled', 'completed'}
                or sort not in ORDERING):
            raise ValueError
        if len(query) > 256:
            raise ValueError
        if status == 'active':
            items = items.active()
        elif status == 'cancelled':
            items = items.cancelled()
        elif status == 'completed':
            items = items.completed()
        if selected_date:
            parsed = date.fromisoformat(selected_date)
            if parsed.isoformat() != selected_date:
                raise ValueError
            items = items.for_date(parsed)
        if show_id:
            if not show_id.isascii() or not show_id.isdigit():
                raise ValueError
            number = int(show_id)
            if not 1 <= number <= 2**63 - 1:
                raise ValueError
            items = items.filter(show_id=number)
    except ValueError:
        return render(request, '400.html', status=400)
    if query:
        items = items.filter(show__production__title__icontains=query)
    page_obj = Paginator(items.order_by(*ORDERING[sort]), 10).get_page(
        request.GET.get('page'),
    )
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'reservations/booking_list.html', {
        'title': 'Бронирования', 'section': 'bookings',
        'stats': booking_statistics(),
        'bookings': [{'booking': item, 'zone': ZONE_NAMES[item.zone]}
                     for item in page_obj],
        'page_obj': page_obj, 'page_query': params.urlencode(),
        'status': status, 'sort': sort, 'q': query,
        'selected_date': selected_date, 'selected_show': show_id,
        'shows': Show.objects.select_related('production'),
    })


@orm_view(legacy_views.booking_detail)
def booking_detail(request, booking_id):
    booking = get_object_or_404(
        Booking.objects.select_related('show__production'), pk=booking_id,
    )
    return render(request, 'reservations/booking_detail.html', {
        'title': f'Бронь #{booking.pk}', 'section': 'bookings',
        'booking': booking, 'zone': ZONE_NAMES[booking.zone],
        'details': {'hall': booking.show.hall},
    })
