from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = 'Создать группу менеджеров бронирований и назначить права.'

    @transaction.atomic
    def handle(self, *args, **options):
        permissions = list(Permission.objects.filter(
            content_type__app_label='reservations',
            content_type__model='booking',
            codename__in=('view_booking', 'change_booking', 'cancel_booking'),
        ))
        if len(permissions) != 3:
            raise CommandError('Сначала выполните migrate.')
        group, _ = Group.objects.get_or_create(name='Менеджеры бронирований')
        group.permissions.add(*permissions)
        self.stdout.write(self.style.SUCCESS(group.name))
