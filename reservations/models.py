from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class BookingQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=self.model.Status.ACTIVE)

    def cancelled(self):
        return self.filter(status=self.model.Status.CANCELLED)

    def completed(self):
        return self.filter(status=self.model.Status.COMPLETED)

    def for_date(self, value):
        return self.filter(show__datetime__date=value)


class Booking(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Активно'
        CANCELLED = 'cancelled', 'Отменено'
        COMPLETED = 'completed', 'Завершено'

    objects = BookingQuerySet.as_manager()
    show = models.ForeignKey(
        'performances.Show', on_delete=models.PROTECT,
        related_name='bookings', verbose_name='Показ',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='bookings',
        verbose_name='Пользователь',
    )
    seat_number = models.PositiveIntegerField(
        'Место', validators=[MinValueValidator(1)],
    )
    zone = models.PositiveSmallIntegerField(
        'Зона', choices=((1, 'Партер'), (2, 'Бельэтаж'), (3, 'Балкон')),
    )
    category = models.CharField(
        'Категория', max_length=10,
        choices=(('полный', 'Полный'), ('льготный', 'Льготный')),
    )
    price = models.DecimalField(
        'Цена', max_digits=12, decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    status = models.CharField('Статус', max_length=10, choices=Status.choices,
                              default=Status.ACTIVE)

    class Meta:
        verbose_name = 'бронирование'
        verbose_name_plural = 'Бронирования'
        ordering = ('-pk',)
        permissions = [
            ('cancel_booking', 'Может отменять любые бронирования'),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=('show', 'seat_number'),
                condition=models.Q(status='active'),
                name='unique_active_booking_seat',
            ),
            models.CheckConstraint(condition=models.Q(seat_number__gt=0),
                                   name='positive_seat'),
            models.CheckConstraint(condition=models.Q(price__gte=0),
                                   name='nonnegative_price'),
            models.CheckConstraint(condition=models.Q(zone__in=(1, 2, 3)),
                                   name='booking_zone_valid'),
            models.CheckConstraint(
                condition=models.Q(category__in=('полный', 'льготный')),
                name='booking_category_valid',
            ),
        ]

    def clean(self):
        super().clean()
        if (self.show_id and self.seat_number is not None
                and self.seat_number > self.show.capacity):
            raise ValidationError({
                'seat_number': 'Место вне вместимости зала.',
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def cancel(self):
        self.status = self.Status.CANCELLED
        self.save(update_fields=('status',))

    def get_status(self):
        return self.get_status_display()

    def __str__(self):
        return f'Бронь #{self.pk}, место {self.seat_number}'
