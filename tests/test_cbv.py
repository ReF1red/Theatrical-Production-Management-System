from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError

from reservations.models import Booking
from reservations.views import BookingListView
from theatre.utils import DataMixin

pytestmark = pytest.mark.django_db


def test_owner_assigned_by_server_and_preserved(
    owner_client, owner, other_user, ticket,
):
    response = owner_client.post('/bookings/new/', ticket | {
        'user': other_user.pk,
    })
    booking = Booking.objects.get()
    assert booking.user == owner
    assert response.url == f'/bookings/{booking.pk}/'

    response = owner_client.post(f'/bookings/{booking.pk}/edit/', ticket | {
        'price': '1700', 'user': other_user.pk,
    })
    assert response.status_code == 302
    booking.refresh_from_db()
    assert booking.user == owner
    assert booking.price == 1700


def test_mixin_pagination_preserves_filters(
    owner_client, orm_show, owner, monkeypatch,
):
    monkeypatch.setattr(DataMixin, 'paginate_by', 2)
    for seat in range(1, 6):
        Booking.objects.create(
            show=orm_show, user=owner, seat_number=seat, zone=1,
            category='полный', price=seat * 100,
        )
    url = f'/bookings/?show={orm_show.pk}&status=active&sort=-price'
    response = owner_client.get(url)
    assert response.context['page_obj'].paginator.num_pages == 3
    assert response.context['page_obj'].paginator.count == 5
    assert [item['booking'].price for item in
            response.context['bookings']] == [500, 400]
    page = owner_client.get(url + '&page=2')
    assert [item['booking'].price for item in
            page.context['bookings']] == [300, 200]
    assert f'show={orm_show.pk}' in page.context['page_query']
    assert 'status=active' in page.context['page_query']
    assert owner_client.get(url + '&page=999').context['page_obj'].number == 3
    assert owner_client.get(url + '&page=bad').context['page_obj'].number == 1


def test_empty_list_can_be_disabled(owner_client, monkeypatch):
    monkeypatch.setattr(BookingListView, 'allow_empty', False)
    assert owner_client.get('/bookings/').status_code == 404
    monkeypatch.setattr(BookingListView, 'allow_empty', True)
    response = owner_client.get('/bookings/')
    assert response.status_code == 200
    assert not response.context['bookings']


def test_titles_do_not_leak_between_views(owner_client, ticket, monkeypatch):
    owner_client.post('/bookings/new/', ticket)
    booking = Booking.objects.get()
    monkeypatch.setattr(BookingListView, 'title_page', 'Проверка заголовка')
    expected = {
        '/': 'Главная',
        '/bookings/': 'Проверка заголовка',
        '/bookings/new/': 'Новое бронирование',
        f'/bookings/{booking.pk}/': f'Бронь #{booking.pk}',
        f'/bookings/{booking.pk}/edit/': 'Редактирование брони',
        f'/productions/{booking.show.production_id}/': 'Премьера',
    }
    for url, title in expected.items():
        response = owner_client.get(url)
        assert response.context['title'] == title
        assert f'<title>{title} · Театр</title>' in response.content.decode()
        if url.startswith('/bookings/'):
            assert response.context['section'] == 'bookings'
    assert BookingListView.extra_context == {'section': 'bookings'}


@pytest.mark.parametrize('error', [
    ValidationError('Не удалось сохранить учебную бронь.'),
    IntegrityError('Конфликт сохранения'),
])
def test_save_error_returns_bound_form(owner_client, ticket, error):
    with patch('reservations.models.Booking.save', side_effect=error):
        response = owner_client.post('/bookings/new/', ticket)
    assert response.status_code == 200
    assert response.context['form'].non_field_errors()
    assert response.context['form'].data['seat_number'] == '2'
    assert not Booking.objects.exists()


def test_database_error_during_template_rendering(client, orm_show):
    with patch('django.db.models.query.QuerySet.__iter__',
               side_effect=DatabaseError):
        response = client.get('/')
    assert response.status_code == 503
    assert 'Не удалось загрузить данные' in response.content.decode()
