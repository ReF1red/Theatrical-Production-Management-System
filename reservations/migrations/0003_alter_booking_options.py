from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('reservations', '0002_booking_status'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='booking',
            options={'ordering': ('-pk',), 'verbose_name': 'бронирование', 'verbose_name_plural': 'Бронирования'},
        ),
    ]
