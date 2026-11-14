from django.db import migrations, models


def transfer(apps, schema_editor):
    booking = apps.get_model('reservations', 'Booking')
    booking.objects.filter(is_cancelled=True).update(status='cancelled')
    booking.objects.filter(is_cancelled=False).update(status='active')


def reverse_transfer(apps, schema_editor):
    booking = apps.get_model('reservations', 'Booking')
    booking.objects.update(is_cancelled=False)
    booking.objects.filter(status='cancelled').update(is_cancelled=True)


class Migration(migrations.Migration):
    dependencies = [('reservations', '0001_initial')]
    operations = [
        migrations.AddField('booking', 'status', models.CharField(
            'Статус', max_length=10, default='active',
            choices=[('active', 'Активно'), ('cancelled', 'Отменено'),
                     ('completed', 'Завершено')],
        )),
        migrations.RunPython(transfer, reverse_transfer),
        migrations.RemoveConstraint('booking', 'unique_active_booking_seat'),
        migrations.RemoveField('booking', 'is_cancelled'),
        migrations.AddConstraint('booking', models.UniqueConstraint(
            fields=('show', 'seat_number'), condition=models.Q(status='active'),
            name='unique_active_booking_seat',
        )),
    ]
