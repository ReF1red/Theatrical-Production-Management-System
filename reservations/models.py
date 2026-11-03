from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Booking(models.Model):
    show = models.ForeignKey(
        'performances.Show', on_delete=models.PROTECT,
        related_name='bookings', verbose_name='Показ',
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
    is_cancelled = models.BooleanField('Отменено', default=False)

    class Meta:
        ordering = ('-pk',)
        constraints = [
            models.UniqueConstraint(
                fields=('show', 'seat_number'),
                condition=models.Q(is_cancelled=False),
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
        self.is_cancelled = True
        self.save(update_fields=('is_cancelled',))

    def get_status(self):
        return 'Отменено' if self.is_cancelled else 'Активно'

    def __str__(self):
        return f'Бронь #{self.pk}, место {self.seat_number}'
