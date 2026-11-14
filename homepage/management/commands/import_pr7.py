from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from db.database import connect
from db.repository import load_project
from performances.models import Show
from repertoire.models import Actor, Production, Role
from reservations.models import Booking


class Command(BaseCommand):
    help = 'Перенести данные ПР7 в пустую базу Django ORM.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--source', type=Path, default=settings.SQLITE_PATH,
        )

    @transaction.atomic
    def handle(self, *args, **options):
        source = options['source'].resolve()
        target = Path(settings.DATABASES['default']['NAME']).resolve()
        if source == target:
            raise CommandError('Исходная база и база ORM должны различаться.')
        models = (Production, Actor, Role, Show, Booking)
        if any(model.objects.exists() for model in models):
            raise CommandError('Перенос разрешён только в пустые таблицы ORM.')
        try:
            with connect(source, readonly=True) as conn:
                data = load_project(conn)
            groups = (data.productions, data.actors, data.roles,
                      data.shows, data.bookings)
            for model, items in zip(models, groups):
                for item in items:
                    values = item.to_data()
                    if model is Show:
                        value = item.datetime
                        values['datetime'] = (
                            timezone.make_aware(value)
                            if timezone.is_naive(value) else value
                        )
                    if model is Booking:
                        values['price'] = Decimal(str(item.price))
                        cancelled = values.pop('is_cancelled')
                        values['status'] = ('cancelled' if cancelled
                                            else 'active')
                    obj = model(**values)
                    obj.full_clean()
                    obj.save(force_insert=True)
                self.stdout.write(f'{model.__name__}: {len(items)}')
        except Exception as error:
            raise CommandError(f'Перенос отменён: {error}') from error
        self.stdout.write(self.style.SUCCESS('Данные перенесены.'))
