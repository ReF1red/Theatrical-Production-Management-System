from datetime import date, datetime, timedelta

import pytest
from django.utils import timezone

from models import Production, Show
from performances.models import Show as ORMShow
from repertoire.models import Production as ORMProduction
from reservations.models import Booking


@pytest.fixture
def production():
    return Production(1, "Гамлет", "У. Шекспир", "трагедия", date(2027, 1, 20))


@pytest.fixture
def show(production):
    return Show(1, production, datetime(2027, 1, 20, 19), "Большой зал", 120)


@pytest.fixture
def owner(django_user_model):
    return django_user_model.objects.create_user(
        username='owner', email='owner@example.com',
    )


@pytest.fixture
def other_user(django_user_model):
    return django_user_model.objects.create_user(
        username='viewer', email='viewer@example.com',
    )


@pytest.fixture
def owner_client(client, owner):
    client.force_login(owner)
    return client


@pytest.fixture
def orm_show(db):
    production = ORMProduction.objects.create(
        title='Премьера', author='Автор', genre='Драма',
        premiere_date=timezone.localdate(),
    )
    return ORMShow.objects.create(
        production=production, datetime=timezone.now() + timedelta(days=2),
        hall='Малый зал', capacity=15,
    )


@pytest.fixture
def ticket(orm_show):
    return {
        'show': orm_show.pk, 'seat_number': 2, 'zone': 1,
        'category': 'полный', 'price': '1500',
    }


@pytest.fixture
def own_booking(owner, orm_show, ticket):
    return Booking.objects.create(user=owner, **(ticket | {'show': orm_show}))


@pytest.fixture
def other_booking(other_user, orm_show, ticket):
    return Booking.objects.create(
        user=other_user, **(ticket | {'show': orm_show, 'seat_number': 3}),
    )
