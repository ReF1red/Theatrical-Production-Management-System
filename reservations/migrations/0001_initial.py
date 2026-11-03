
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('performances', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Booking',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('seat_number', models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)], verbose_name='Место')),
                ('zone', models.PositiveSmallIntegerField(choices=[(1, 'Партер'), (2, 'Бельэтаж'), (3, 'Балкон')], verbose_name='Зона')),
                ('category', models.CharField(choices=[('полный', 'Полный'), ('льготный', 'Льготный')], max_length=10, verbose_name='Категория')),
                ('price', models.DecimalField(decimal_places=2, max_digits=12, validators=[django.core.validators.MinValueValidator(0)], verbose_name='Цена')),
                ('is_cancelled', models.BooleanField(default=False, verbose_name='Отменено')),
                ('show', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='bookings', to='performances.show', verbose_name='Показ')),
            ],
            options={
                'ordering': ('-pk',),
                'constraints': [models.UniqueConstraint(condition=models.Q(('is_cancelled', False)), fields=('show', 'seat_number'), name='unique_active_booking_seat'), models.CheckConstraint(condition=models.Q(('seat_number__gt', 0)), name='positive_seat'), models.CheckConstraint(condition=models.Q(('price__gte', 0)), name='nonnegative_price'), models.CheckConstraint(condition=models.Q(('zone__in', (1, 2, 3))), name='booking_zone_valid'), models.CheckConstraint(condition=models.Q(('category__in', ('полный', 'льготный'))), name='booking_category_valid')],
            },
        ),
    ]
