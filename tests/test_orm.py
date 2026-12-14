from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db.models import ProtectedError
from django.test import Client, override_settings
from django.test.utils import CaptureQueriesContext
from django.db import connection

from performances.models import Show
from repertoire.models import Actor, Production, Role
from reservations.models import Booking
from reservations.queries import booking_statistics

SOURCE = Path(__file__).resolve().parents[1] / 'data/theatre.sqlite'


@pytest.fixture
def orm_data(db, owner_client, owner):
    before = SOURCE.read_bytes()
    with override_settings(DATA_SOURCE='orm'):
        call_command('import_pr7', source=SOURCE, stdout=StringIO())
        assert SOURCE.read_bytes() == before
        Booking.objects.update(user=owner)
        yield owner_client


@pytest.mark.parametrize('url', [
    '/', '/productions/', '/productions/1/', '/shows/', '/shows/1/',
    '/bookings/', '/bookings/1/', '/statistics/',
    '/shows/available/?date=2026-10-20',
])
def test_orm_pages_without_sqlite_repository(orm_data, url):
    with patch('homepage.data.load_sqlite', side_effect=AssertionError), patch(
        'homepage.data.connect', side_effect=AssertionError,
    ):
        response = orm_data.get(url)
    assert response.status_code == 200
    assert 'Вишнёвый сад' in response.content.decode()


def test_import_ids_links_and_repeat_protection(orm_data):
    assert [model.objects.count() for model in
            (Production, Actor, Role, Show, Booking)] == [2, 3, 2, 2, 1]
    booking = Booking.objects.get(pk=1)
    assert booking.show_id == 1
    assert booking.show.production_id == 1
    assert booking.price == Decimal('1800.00')
    assert booking.show.datetime.hour == 16  # 19:00 МСК.
    with pytest.raises(CommandError, match='пустые'):
        call_command('import_pr7', source=SOURCE, stdout=StringIO())
    assert Booking.objects.count() == 1


def test_booking_detail_loads_relations_in_one_query(orm_data):
    with CaptureQueriesContext(connection) as queries:
        response = orm_data.get('/bookings/1/')
    assert response.status_code == 200
    booking_queries = [
        query['sql'] for query in queries
        if 'FROM "reservations_booking"' in query['sql']
    ]
    assert len(booking_queries) == 1
    assert 'JOIN' in booking_queries[0]


def test_crud_constraints_and_cancelled_seat(orm_data):
    show = Show.objects.get(pk=1)
    booking = Booking.objects.create(
        show=show, seat_number=20, zone=1, category='полный', price=2250,
    )
    booking.price = 2000
    booking.save()
    assert Booking.objects.get(pk=booking.pk).price == 2000
    with pytest.raises(ValidationError):
        Booking.objects.create(
            show=show, seat_number=20, zone=1, category='полный', price=100,
        )
    with pytest.raises(ValidationError):
        Booking.objects.create(
            show=show, seat_number=121, zone=1, category='полный', price=100,
        )
    booking.cancel()
    replacement = Booking.objects.create(
        show=show, seat_number=20, zone=1, category='полный', price=100,
    )
    assert Show.objects.with_availability().get(pk=1).available == 118
    replacement.delete()
    booking.delete()
    assert Show.objects.with_availability().get(pk=1).available == 119
    with pytest.raises(ProtectedError):
        show.delete()


def test_statistics_cancel_and_empty_groups(orm_data):
    assert booking_statistics()['revenue'] == 1800
    Booking.objects.get(pk=1).cancel()
    stats = booking_statistics()
    assert stats['count'] == 0 and stats['revenue'] == 0
    assert stats['cancelled_count'] == 1
    response = orm_data.get('/statistics/')
    assert len(response.context['productions']) == 2
    assert all(item.booking_count == 0
               for item in response.context['productions'])
    assert orm_data.get('/shows/1/').context['available'] == 120


@pytest.mark.parametrize('url', [
    '/bookings/?status=x', '/bookings/?date=abc', '/bookings/?show=-1',
    '/bookings/?show=999999999999999999999999', '/bookings/?sort=show__x',
    '/productions/?sort=bad', '/statistics/?threshold=-1',
    '/shows/available/?date=2026-99-99',
])
def test_orm_bad_parameters(orm_data, url):
    assert orm_data.get(url).status_code == 400


@pytest.mark.parametrize('url', [
    '/bookings/999/', '/shows/999/', '/productions/999/',
])
def test_orm_missing_objects(orm_data, url):
    assert orm_data.get(url).status_code == 404


def test_filters_search_sort_and_pagination(orm_data, owner):
    show = Show.objects.get(pk=1)
    for seat in range(30, 51):
        Booking.objects.create(show=show, user=owner,
                               seat_number=seat, zone=1,
                               category='полный', price=1000 + seat)
    url = ('/bookings/?status=active&show=1&date=2026-10-20'
           '&q=Вишнёвый&sort=price')
    response = orm_data.get(url)
    assert response.context['page_obj'].paginator.count == 22
    assert len(response.context['bookings']) == 10
    assert response.context['bookings'][0]['booking'].price == 1030
    html = response.content.decode()
    assert 'status=active' in html and 'sort=price' in html
    assert 'page=2' in html
    second = orm_data.get(url + '&page=2')
    assert second.context['page_obj'].number == 2
    assert len(second.context['bookings']) == 10
    last = orm_data.get(url + '&page=999')
    assert last.context['page_obj'].number == 3
    invalid = orm_data.get(url + '&page=abc')
    assert invalid.context['page_obj'].number == 1
    empty = orm_data.get('/bookings/?status=cancelled')
    assert not empty.context['bookings']
    titles = orm_data.get('/productions/?q=Гоголь').context['productions']
    assert [item.title for item in titles] == ['Ревизор']
    genre = orm_data.get('/productions/?genre=комедия').context['productions']
    assert [item.title for item in genre] == ['Ревизор']


def test_empty_database(db, owner_client):
    for url in ('/', '/productions/', '/shows/', '/bookings/', '/statistics/'):
        assert owner_client.get(url).status_code == 200
    assert booking_statistics()['average_price'] == 0


def test_transfer_rolls_back_on_late_error(db):
    with patch('reservations.models.Booking.save', side_effect=ValueError):
        with pytest.raises(CommandError):
            call_command('import_pr7', source=SOURCE, stdout=StringIO())
    assert not Production.objects.exists()
    assert not Show.objects.exists()


def test_pr10_statuses_slug_and_generated_field(orm_data):
    booking = Booking.objects.get(pk=1)
    booking.status = Booking.Status.COMPLETED
    booking.save()
    assert Booking.objects.completed().count() == 1
    assert not Booking.objects.active().exists()
    assert Booking.objects.for_date('2026-10-20').count() == 1
    assert Show.objects.with_availability().get(pk=1).available == 120
    assert booking_statistics()['completed_count'] == 1
    assert booking_statistics()['revenue'] == 0
    response = orm_data.get('/bookings/?status=completed')
    assert len(response.context['bookings']) == 1
    production = Production.objects.get(pk=1)
    assert production.slug.startswith('vishnevyy-sad-')
    assert orm_data.get(production.get_absolute_url()).status_code == 200
    assert orm_data.get('/productions/unknown-slug/').status_code == 404
    show = Show.objects.get(pk=1)
    assert show.is_large is True
    show.capacity = 80
    show.save()
    show.refresh_from_db()
    assert show.is_large is False


def test_pr10_admin(orm_data, django_user_model):
    user = django_user_model.objects.create_superuser(
        username='admin-test', password='test-password',
    )
    assert Client().get('/admin/').status_code == 302
    orm_data.force_login(user)
    for url in ('/admin/', '/admin/repertoire/production/',
                '/admin/repertoire/actor/', '/admin/repertoire/role/',
                '/admin/performances/show/1/change/',
                '/admin/reservations/booking/?q=Вишнёвый&status=active'):
        response = orm_data.get(url)
        assert response.status_code == 200
    response = orm_data.post('/admin/reservations/booking/add/', {
        'show': 1, 'seat_number': 121, 'zone': 1, 'category': 'полный',
        'price': 100, 'status': 'active', '_save': 'Сохранить',
    })
    assert response.status_code == 200
    assert 'Место вне вместимости' in response.content.decode()
    assert Booking.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_pr10_data_migration():
    from datetime import date, datetime
    from django.db.migrations.executor import MigrationExecutor
    from django.utils import timezone

    executor = MigrationExecutor(connection)
    leaves = executor.loader.graph.leaf_nodes()
    old = [('reservations', '0001_initial')]
    executor.migrate(old)
    try:
        state = executor.loader.project_state(old).apps
        old_booking = state.get_model('reservations', 'Booking')
        production = Production.objects.create(
            title='Миграция', author='Автор', genre='драма',
            premiere_date=date(2026, 1, 1),
        )
        show = Show.objects.create(
            production=production, datetime=timezone.make_aware(
                datetime(2026, 1, 1, 19)), hall='Тест', capacity=10,
        )
        for seat, cancelled in ((1, False), (2, True)):
            old_booking.objects.create(
                show_id=show.pk, seat_number=seat, zone=1,
                category='полный', price=100, is_cancelled=cancelled,
            )
        executor = MigrationExecutor(connection)
        executor.migrate(leaves)
        assert list(Booking.objects.order_by('seat_number').values_list(
            'status', flat=True,
        )) == ['active', 'cancelled']
    finally:
        MigrationExecutor(connection).migrate(leaves)


def test_pr10_inline_duplicate_seats(orm_data):
    from django.forms.models import inlineformset_factory
    from performances.admin import BookingInlineFormSet

    factory = inlineformset_factory(
        Show, Booking, formset=BookingInlineFormSet,
        fields=('seat_number', 'zone', 'category', 'price', 'status'),
        extra=2,
    )
    data = {'bookings-TOTAL_FORMS': '2', 'bookings-INITIAL_FORMS': '0'}
    for i in range(2):
        for key, value in {'seat_number': 20, 'zone': 1, 'category': 'полный',
                           'price': 100, 'status': 'active'}.items():
            data[f'bookings-{i}-{key}'] = value
    formset = factory(data=data, instance=Show.objects.get(pk=1))
    assert not formset.is_valid()
    assert 'одного места' in str(formset.non_form_errors())
