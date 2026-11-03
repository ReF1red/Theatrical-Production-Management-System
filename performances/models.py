from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class ShowQuerySet(models.QuerySet):
    def with_availability(self):
        return self.select_related('production').annotate(
            available=models.F('capacity') - models.Count(
                'bookings', filter=models.Q(bookings__is_cancelled=False),
            ),
        )


class Show(models.Model):
    production = models.ForeignKey(
        'repertoire.Production', on_delete=models.PROTECT,
        related_name='shows', verbose_name='Постановка',
    )
    datetime = models.DateTimeField('Дата и время')
    hall = models.CharField('Зал', max_length=256)
    capacity = models.PositiveIntegerField(
        'Вместимость', validators=[MinValueValidator(1)],
    )
    objects = ShowQuerySet.as_manager()

    class Meta:
        ordering = ('datetime', 'pk')
        constraints = [
            models.UniqueConstraint(fields=('hall', 'datetime'),
                                    name='unique_hall_datetime'),
            models.CheckConstraint(condition=models.Q(capacity__gt=0),
                                   name='positive_capacity'),
        ]

    @property
    def title(self):
        return self.production.title

    def clean(self):
        super().clean()
        if self.pk and self.bookings.filter(
            seat_number__gt=self.capacity,
        ).exists():
            raise ValidationError('Вместимость меньше номера выданного места.')

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.production.title}, {self.datetime:%d.%m.%Y %H:%M}'
