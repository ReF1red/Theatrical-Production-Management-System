import pytest
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.urls import resolve, reverse

from reservations.forms import BookingForm
from reservations.models import Booking
from reservations.views import BookingDetailView

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(('method', 'route', 'args'), [
    ('get', 'reservations:bookings', []),
    ('get', 'reservations:booking_detail', [1]),
    ('get', 'reservations:booking_create', []),
    ('post', 'reservations:booking_create', []),
    ('get', 'reservations:booking_edit', [1]),
    ('post', 'reservations:booking_cancel', [1]),
    ('get', 'users:profile', []),
    ('get', 'users:profile_edit', []),
    ('get', 'users:password_change', []),
])
def test_guest_redirected_to_login(client, method, route, args):
    url = reverse(route, args=args)
    response = getattr(client, method)(url)
    assert response.status_code == 302
    assert response.url == f"{reverse('users:login')}?next={url}"


def test_two_users_see_only_own_bookings(
    owner_client, own_booking, other_user, other_booking,
):
    url = reverse('reservations:bookings')
    response = owner_client.get(url, {'user': other_user.pk, 'status': 'all'})
    assert [row['booking'] for row in response.context['bookings']] == [
        own_booking,
    ]
    assert response.context['stats']['count'] == 1
    assert 'user' not in response.context['filter_form'].fields

    detail = reverse('reservations:booking_detail', args=[own_booking.pk])
    assert resolve(detail).func.view_class is BookingDetailView
    assert owner_client.get(detail).context['booking'] == own_booking
    owner_client.force_login(other_user)
    response = owner_client.get(url)
    assert [row['booking'] for row in response.context['bookings']] == [
        other_booking,
    ]


@pytest.mark.parametrize(('method', 'action'), [
    ('get', 'detail'), ('get', 'edit'), ('post', 'edit'), ('post', 'cancel'),
])
def test_foreign_booking_unavailable(
    owner_client, other_booking, ticket, method, action,
):
    url = reverse(f'reservations:booking_{action}', args=[other_booking.pk])
    response = getattr(owner_client, method)(url, ticket | {'price': '999'})
    assert response.status_code == 404
    other_booking.refresh_from_db()
    assert other_booking.price == 1500
    assert other_booking.status == Booking.Status.ACTIVE


def test_manager_group_permissions_are_applied_and_revoked(
    owner_client, owner, other_booking, ticket,
):
    call_command('setup_booking_managers', verbosity=0)
    call_command('setup_booking_managers', verbosity=0)
    group = Group.objects.get(name='Менеджеры бронирований')
    assert set(group.permissions.values_list('codename', flat=True)) == {
        'view_booking', 'change_booking', 'cancel_booking',
    }
    urls = {
        action: reverse(f'reservations:booking_{action}',
                        args=[other_booking.pk])
        for action in ('detail', 'edit', 'cancel')
    }
    owner.groups.add(group)
    response = owner_client.get(urls['detail'])
    assert response.status_code == 200 and response.context['is_manager']
    assert response.context['can_edit'] and response.context['can_cancel']

    response = owner_client.post(urls['edit'], ticket | {
        'seat_number': other_booking.seat_number, 'price': '1700',
    })
    assert response.url == urls['detail']
    other_booking.refresh_from_db()
    assert other_booking.price == 1700

    owner.groups.remove(group)
    permission = Permission.objects.get(
        content_type__app_label='reservations', codename='cancel_booking',
    )
    owner.user_permissions.add(permission)
    assert owner_client.get(urls['detail']).status_code == 404
    response = owner_client.post(urls['cancel'])
    assert response.url == reverse('reservations:bookings')
    other_booking.refresh_from_db()
    assert other_booking.status == Booking.Status.CANCELLED

    owner.user_permissions.remove(permission)
    assert owner_client.post(urls['cancel']).status_code == 404


@pytest.mark.parametrize('status', Booking.Status.values)
def test_booking_model_relations_and_seat_conflicts(
    owner, own_booking, orm_show, ticket, status,
):
    own_booking.status = status
    own_booking.save()
    assert own_booking.user == owner and own_booking.show == orm_show
    assert str(own_booking) == f'Бронь #{own_booking.pk}, место 2'
    assert list(Booking.objects.for_date(orm_show.datetime.date())) == [
        own_booking,
    ]
    assert {
        Booking.Status.ACTIVE: Booking.objects.active,
        Booking.Status.COMPLETED: Booking.objects.completed,
        Booking.Status.CANCELLED: Booking.objects.cancelled,
    }[status]().get() == own_booking
    assert BookingForm(ticket, instance=own_booking).is_valid()
    assert BookingForm(ticket).is_valid() == (status != Booking.Status.ACTIVE)
