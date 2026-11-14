from django.db import migrations, models
from django.db.models.lookups import GreaterThanOrEqual


class Migration(migrations.Migration):

    dependencies = [
        ('performances', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='show',
            options={'ordering': ('datetime', 'pk'), 'verbose_name': 'показ', 'verbose_name_plural': 'Показы'},
        ),
        migrations.AddField(
            model_name='show',
            name='is_large',
            field=models.GeneratedField(verbose_name='Большой зал', db_persist=True, expression=models.Case(models.When(GreaterThanOrEqual(models.F('capacity'), models.Value(100)),
                        then=models.Value(True)), default=models.Value(False), output_field=models.BooleanField()), output_field=models.BooleanField()),
        ),
    ]
