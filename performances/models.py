from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models.lookups import GreaterThanOrEqual
from django.utils import timezone


class ShowQuerySet(models.QuerySet):
    def with_availability(self):
        return self.select_related('production').annotate(
            available=models.F('capacity') - models.Count(
                'bookings', filter=models.Q(bookings__status='active'),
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
    is_large = models.GeneratedField(
        verbose_name='Большой зал',
        expression=models.Case(
            models.When(
                GreaterThanOrEqual(models.F('capacity'), models.Value(100)),
                then=models.Value(True),
            ),
            default=models.Value(False), output_field=models.BooleanField(),
        ), output_field=models.BooleanField(), db_persist=True,
    )
    objects = ShowQuerySet.as_manager()

    class Meta:
        verbose_name = 'показ'
        verbose_name_plural = 'Показы'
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
        value = timezone.localtime(self.datetime)
        return f'{self.production.title}, {value:%d.%m.%Y %H:%M}'
