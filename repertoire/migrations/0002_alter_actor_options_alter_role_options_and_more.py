from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('repertoire', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='actor',
            options={'ordering': ('name', 'pk'), 'verbose_name': 'актёр', 'verbose_name_plural': 'Актёры'},
        ),
        migrations.AlterModelOptions(
            name='role',
            options={'ordering': ('pk',), 'verbose_name': 'роль', 'verbose_name_plural': 'Роли'},
        ),
        migrations.AddField(
            model_name='production',
            name='slug',
            field=models.SlugField(blank=True, editable=False, max_length=180, null=True, unique=True, verbose_name='Адрес'),
        ),
    ]
