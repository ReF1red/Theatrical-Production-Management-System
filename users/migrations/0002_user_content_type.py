from django.db import migrations


def rename_content_type(apps, schema_editor, source, target):
    content_type = apps.get_model('contenttypes', 'ContentType')
    types = content_type.objects.using(schema_editor.connection.alias)
    if not types.filter(app_label=target, model='user').exists():
        types.filter(app_label=source, model='user').update(app_label=target)


def move_to_users(apps, schema_editor):
    rename_content_type(apps, schema_editor, 'auth', 'users')


def move_to_auth(apps, schema_editor):
    rename_content_type(apps, schema_editor, 'users', 'auth')


class Migration(migrations.Migration):
    dependencies = [
        ('users', '0001_initial'),
        ('contenttypes', '0002_remove_content_type_name'),
    ]
    operations = [migrations.RunPython(move_to_users, move_to_auth)]
