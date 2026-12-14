from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.migrations.recorder import MigrationRecorder


class Command(BaseCommand):
    help = 'Подключить существующие таблицы auth_user к новой модели.'

    @transaction.atomic
    def handle(self, *args, **options):
        recorder = MigrationRecorder(connection)
        applied = recorder.applied_migrations()
        if ('users', '0001_initial') in applied:
            self.stdout.write('Модель уже подключена.')
            return

        with connection.cursor() as cursor:
            tables = connection.introspection.table_names(cursor)
            if 'auth_user' not in tables:
                self.stdout.write('Для новой базы достаточно migrate.')
                return
            if (connection.vendor != 'sqlite'
                    or ('auth', '0012_alter_user_first_name_max_length')
                    not in applied):
                raise CommandError('Структура прежней базы не поддерживается.')

            user = get_user_model()
            models = [user] + [
                field.remote_field.through
                for field in user._meta.local_many_to_many
            ]
            for model in models:
                table = model._meta.db_table
                expected = {field.column for field in model._meta.local_fields}
                if table not in tables:
                    raise CommandError(f'Отсутствует таблица {table}.')
                columns = {
                    column.name for column in
                    connection.introspection.get_table_description(
                        cursor, table,
                    )
                }
                if columns != expected:
                    raise CommandError(f'Не совпадают поля таблицы {table}.')

        recorder.record_applied('users', '0001_initial')
        self.stdout.write(
            self.style.SUCCESS('Таблицы пользователей сохранены.'),
        )
