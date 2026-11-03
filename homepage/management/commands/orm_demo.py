from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from repertoire.models import Actor


class Command(BaseCommand):
    help = 'Проверить CRUD на временном актёре с откатом изменений.'

    @transaction.atomic
    def handle(self, *args, **options):
        actor = Actor.objects.create(name='Проверка ORM', gender='м', age=30)
        found = Actor.objects.get(pk=actor.pk)
        found.age = 31
        found.save(update_fields=('age',))
        found.refresh_from_db()
        if found.age != 31:
            raise CommandError('Изменение возраста не сохранилось.')
        pk = found.pk
        found.delete()
        if Actor.objects.filter(pk=pk).exists():
            raise CommandError('Объект не удалён.')
        transaction.set_rollback(True)
        self.stdout.write(self.style.SUCCESS('CREATE READ UPDATE DELETE: OK'))
