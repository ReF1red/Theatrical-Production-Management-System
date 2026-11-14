from django.db import migrations

from repertoire.slug_utils import production_slug


def fill_slugs(apps, schema_editor):
    production = apps.get_model('repertoire', 'Production')
    for item in production.objects.filter(slug__isnull=True):
        item.slug = production_slug(item.title, item.pk)
        item.save(update_fields=('slug',))


class Migration(migrations.Migration):
    dependencies = [
        ('repertoire', '0002_alter_actor_options_alter_role_options_and_more'),
    ]
    operations = [migrations.RunPython(fill_slugs, migrations.RunPython.noop)]
