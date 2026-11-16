from datetime import timedelta
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.utils import timezone
from PIL import Image

from performances.models import Show
from repertoire.models import Production
from reservations.models import Booking

pytestmark = pytest.mark.django_db


@pytest.fixture
def show():
    now = timezone.now()
    production = Production.objects.create(
        title='Премьера', author='Автор', genre='Драма',
        premiere_date=timezone.localdate(),
    )
    return Show.objects.create(
        production=production, datetime=now + timedelta(days=2),
        hall='Малый зал', capacity=15,
    )


@pytest.fixture
def ticket(show):
    return {
        'show': show.pk, 'seat_number': 2, 'zone': 1,
        'category': 'полный', 'price': '1500',
    }


def test_booking_lifecycle(client, show, ticket):
    url = '/bookings/new/'
    assert client.get(url).status_code == 200
    response = client.post(url, ticket)
    booking = Booking.objects.get()
    detail = f'/bookings/{booking.pk}/'
    assert response.url == detail
    assert show.bookings.active().count() == 1

    assert 'уже занято' in str(client.post(url, ticket).context['form'].errors)
    assert Booking.objects.count() == 1
    response = client.post(f'{detail}edit/', ticket | {'price': '1600'})
    assert response.url == detail
    booking.refresh_from_db()
    assert booking.price == 1600

    assert client.get(f'{detail}cancel/').status_code == 405
    assert Booking.objects.active().filter(pk=booking.pk).exists()
    assert client.post(f'{detail}cancel/').url == detail
    assert Booking.objects.cancelled().filter(pk=booking.pk).exists()
    assert Show.objects.with_availability().get(pk=show.pk).available == 15
    assert client.post(url, ticket).status_code == 302
    assert client.get(f'{detail}edit/').status_code == 404


def test_booking_edit_conflict_and_missing_booking(client, ticket):
    client.post('/bookings/new/', ticket)
    response = client.post('/bookings/new/', ticket | {'seat_number': 3})
    edit_url = f'{response.url}edit/'
    form = client.post(edit_url, ticket).context['form']
    assert 'уже занято' in str(form.non_field_errors())
    assert list(Booking.objects.order_by('seat_number').values_list(
        'seat_number', flat=True,
    )) == [2, 3]
    assert client.get('/bookings/999999/edit/').status_code == 404


def test_booking_errors_and_csrf(client, show, ticket):
    url = '/bookings/new/'
    response = Client(enforce_csrf_checks=True).post(url, ticket)
    assert response.status_code == 403
    form = client.post(url, ticket | {'seat_number': 16}).context['form']
    error = str(form.errors['seat_number'])
    assert 'вместимости' in error
    form = client.post(url, ticket | {'price': ''}).context['form']
    assert 'price' in form.errors
    show.datetime = timezone.now() - timedelta(days=1)
    show.save()
    form = client.post(url, ticket).context['form']
    assert 'уже начался' in str(form.errors['show'])
    assert not Booking.objects.exists()


def test_filter_errors_rendered(client):
    response = client.get('/bookings/', {'date': 'abc', 'sort': 'oops'})
    assert response.status_code == 400
    assert set(response.context['filter_form'].errors) == {'date', 'sort'}


def poster(name, color):
    image = BytesIO()
    Image.new('RGB', (16, 16), color).save(image, 'PNG')
    return SimpleUploadedFile(name, image.getvalue(), 'image/png')


def test_poster_upload_from_site_and_admin(
    client, admin_client, show, settings, tmp_path,
):
    settings.MEDIA_ROOT = tmp_path
    production = show.production
    url = f'/productions/{production.pk}/poster/'
    assert client.get(url).status_code == 302
    response = admin_client.post(url, {'poster': poster('first.png', 'red')})
    assert response.url == production.get_absolute_url()
    production.refresh_from_db()
    assert production.poster.name == 'posters/first.png'
    assert (tmp_path / production.poster.name).is_file()
    assert production.poster.url in client.get(
        production.get_absolute_url(),
    ).content.decode()
    invalid = SimpleUploadedFile('broken.png', b'bad', 'image/png')
    assert 'poster' in admin_client.post(url, {'poster': invalid}).context[
        'form'
    ].errors

    response = admin_client.post(
        f'/admin/repertoire/production/{production.pk}/change/', {
            'title': production.title, 'author': production.author,
            'genre': production.genre,
            'premiere_date': production.premiere_date,
            'roles-TOTAL_FORMS': 0, 'roles-INITIAL_FORMS': 0,
            'poster': poster('second.png', 'blue'),
        },
    )
    assert response.status_code == 302
    production.refresh_from_db()
    assert production.poster.name == 'posters/second.png'
