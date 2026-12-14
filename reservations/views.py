from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from homepage.data import orm_view
from homepage.presentation import ZONE_NAMES
from theatre.utils import DataMixin

from . import legacy_views
from .forms import ORDERING, BookingFilterForm, BookingForm
from .models import Booking
from .queries import booking_statistics


def booking_scope(user, action='view'):
    bookings = Booking.objects.all()
    if user.has_perm(f'reservations.{action}_booking'):
        return bookings
    return bookings.filter(user=user)


@method_decorator(orm_view(legacy_views.bookings), name='dispatch')
class BookingListView(LoginRequiredMixin, DataMixin, ListView):
    model = Booking
    template_name = 'reservations/booking_list.html'
    context_object_name = 'bookings'
    title_page = 'Бронирования'
    extra_context = {'section': 'bookings'}
    ordering = ('-pk',)
    allow_empty = True

    def get_queryset(self):
        self.filter_form = BookingFilterForm(
            self.request.GET if self.request.GET else None,
        )
        self.valid_filters = (
            not self.filter_form.is_bound or self.filter_form.is_valid()
        )
        self.filters = (
            self.filter_form.cleaned_data
            if self.filter_form.is_bound and self.valid_filters else {}
        )
        self.visible_bookings = booking_scope(self.request.user)
        items = self.visible_bookings.select_related('show__production')
        status = self.filters.get('status') or Booking.Status.ACTIVE
        if status == Booking.Status.ACTIVE:
            items = items.active()
        elif status == Booking.Status.CANCELLED:
            items = items.cancelled()
        elif status == Booking.Status.COMPLETED:
            items = items.completed()
        if self.filters.get('date'):
            items = items.for_date(self.filters['date'])
        if self.filters.get('show'):
            items = items.filter(show=self.filters['show'])
        if self.filters.get('q'):
            items = items.filter(
                show__production__title__icontains=self.filters['q'],
            )
        if not self.valid_filters:
            return items.none()
        return items.order_by(*self.get_ordering())

    def get_ordering(self):
        sort = self.filters.get('sort')
        return ORDERING[sort] if sort else self.ordering

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop('page', None)
        context[self.context_object_name] = [
            {'booking': item, 'zone': ZONE_NAMES[item.zone]}
            for item in context[self.context_object_name]
        ]
        return self.get_mixin_context(
            context, stats=booking_statistics(self.visible_bookings),
            filter_form=self.filter_form,
            page_query=params.urlencode(),
        )

    def render_to_response(self, context, **response_kwargs):
        response_kwargs['status'] = 200 if self.valid_filters else 400
        return super().render_to_response(context, **response_kwargs)


@method_decorator(orm_view(legacy_views.booking_detail), name='dispatch')
class BookingDetailView(LoginRequiredMixin, DataMixin, DetailView):
    model = Booking
    template_name = 'reservations/booking_detail.html'
    context_object_name = 'booking'
    pk_url_kwarg = 'booking_id'
    extra_context = {'section': 'bookings'}

    def get_queryset(self):
        return booking_scope(self.request.user).select_related(
            'show__production',
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        is_owner = self.object.user_id == user.pk
        return self.get_mixin_context(
            context, title=f'Бронь #{self.object.pk}',
            zone=ZONE_NAMES[self.object.zone],
            details={'hall': self.object.show.hall},
            can_edit=is_owner or user.has_perm('reservations.change_booking'),
            can_cancel=(
                is_owner or user.has_perm('reservations.cancel_booking')
            ),
        )


class BookingFormMixin:
    model = Booking
    form_class = BookingForm
    template_name = 'reservations/booking_form.html'
    context_object_name = 'booking'
    http_method_names = ['get', 'head', 'post']

    def dispatch(self, request, *args, **kwargs):
        if settings.DATA_SOURCE != 'orm':
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except ValidationError as error:
            form.add_error(None, error)
        except IntegrityError:
            form.add_error(None, 'Не удалось сохранить бронь.')
        return self.form_invalid(form)

    def get_success_url(self):
        return reverse(
            'reservations:booking_detail',
            kwargs={'booking_id': self.object.pk},
        )


class BookingCreateView(
    BookingFormMixin, LoginRequiredMixin, DataMixin, CreateView,
):
    title_page = 'Новое бронирование'
    extra_context = {'section': 'bookings'}

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class BookingUpdateView(
    BookingFormMixin, LoginRequiredMixin, DataMixin, UpdateView,
):
    title_page = 'Редактирование брони'
    extra_context = {'section': 'bookings'}
    pk_url_kwarg = 'booking_id'

    def get_queryset(self):
        return booking_scope(self.request.user, 'change').active()

    def get_success_url(self):
        if (self.object.user_id != self.request.user.pk
                and not self.request.user.has_perm(
                    'reservations.view_booking',
                )):
            return reverse('reservations:bookings')
        return super().get_success_url()


@require_POST
@login_required
def booking_cancel(request, booking_id):
    if settings.DATA_SOURCE != 'orm':
        raise Http404
    booking = get_object_or_404(
        booking_scope(request.user, 'cancel'), pk=booking_id,
    )
    if booking.status == Booking.Status.ACTIVE:
        booking.cancel()
    if (booking.user_id != request.user.pk
            and not request.user.has_perm('reservations.view_booking')):
        return redirect('reservations:bookings')
    return redirect('reservations:booking_detail', booking_id=booking.pk)
