from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from homepage.data import orm_view
from homepage.presentation import ZONE_NAMES
from . import legacy_views
from .forms import ORDERING, BookingFilterForm, BookingForm
from .models import Booking
from .queries import booking_statistics


@orm_view(legacy_views.bookings)
def bookings(request):
    form = BookingFilterForm(request.GET if request.GET else None)
    items = Booking.objects.select_related('show__production')
    valid = not form.is_bound or form.is_valid()
    filters = form.cleaned_data if form.is_bound and valid else {}
    status = filters.get('status')
    if status == Booking.Status.ACTIVE:
        items = items.active()
    elif status == Booking.Status.CANCELLED:
        items = items.cancelled()
    elif status == Booking.Status.COMPLETED:
        items = items.completed()
    if filters.get('date'):
        items = items.for_date(filters['date'])
    if filters.get('show'):
        items = items.filter(show=filters['show'])
    if filters.get('q'):
        items = items.filter(show__production__title__icontains=filters['q'])
    if not valid:
        items = items.none()
    sort = filters.get('sort') or 'newest'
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
        'filter_form': form,
    }, status=200 if valid else 400)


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


def _booking_form(request, booking=None):
    form = BookingForm(
        request.POST if request.method == 'POST' else None, instance=booking,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            saved = form.save()
        except ValidationError as error:
            form.add_error(None, error)
        except IntegrityError:
            form.add_error(None, 'Не удалось сохранить бронь.')
        else:
            return redirect('reservations:booking_detail', booking_id=saved.pk)
    title = 'Редактирование брони' if booking else 'Новое бронирование'
    return render(request, 'reservations/booking_form.html', {
        'title': title, 'section': 'bookings', 'form': form,
    })


@require_http_methods(['GET', 'HEAD', 'POST'])
def booking_create(request):
    if settings.DATA_SOURCE != 'orm':
        raise Http404
    return _booking_form(request)


@require_http_methods(['GET', 'HEAD', 'POST'])
def booking_edit(request, booking_id):
    if settings.DATA_SOURCE != 'orm':
        raise Http404
    booking = get_object_or_404(Booking.objects.active(), pk=booking_id)
    return _booking_form(request, booking)


@require_POST
def booking_cancel(request, booking_id):
    if settings.DATA_SOURCE != 'orm':
        raise Http404
    booking = get_object_or_404(Booking, pk=booking_id)
    if booking.status == Booking.Status.ACTIVE:
        booking.cancel()
    return redirect('reservations:booking_detail', booking_id=booking.pk)
