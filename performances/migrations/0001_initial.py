
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('repertoire', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Show',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('datetime', models.DateTimeField(verbose_name='Дата и время')),
                ('hall', models.CharField(max_length=256, verbose_name='Зал')),
                ('capacity', models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)], verbose_name='Вместимость')),
                ('production', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='shows', to='repertoire.production', verbose_name='Постановка')),
            ],
            options={
                'ordering': ('datetime', 'pk'),
                'constraints': [models.UniqueConstraint(fields=('hall', 'datetime'), name='unique_hall_datetime'), models.CheckConstraint(condition=models.Q(('capacity__gt', 0)), name='positive_capacity')],
            },
        ),
    ]
