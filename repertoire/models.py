from django.core.validators import MaxValueValidator
from django.db import models
from django.urls import reverse

from .slug_utils import production_slug

from models.productions import get_production_status


class Production(models.Model):
    slug = models.SlugField('Адрес', max_length=180, unique=True,
                            null=True, blank=True, editable=False)
    title = models.CharField('Название', max_length=256)
    author = models.CharField('Автор', max_length=256)
    genre = models.CharField('Жанр', max_length=100)
    premiere_date = models.DateField('Премьера')
    poster = models.ImageField('Афиша', upload_to='posters/', blank=True)
    rehearsals_done = models.BooleanField('Репетиции завершены', default=False)
    costumes_ready = models.BooleanField('Костюмы готовы', default=False)
    scenery_ready = models.BooleanField('Декорации готовы', default=False)

    class Meta:
        ordering = ('premiere_date', 'pk')
        verbose_name = 'постановка'
        verbose_name_plural = 'Постановки'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.slug:
            self.slug = production_slug(self.title, self.pk)
            super().save(update_fields=('slug',))

    def get_absolute_url(self):
        return reverse('repertoire:production_slug', args=[self.slug])

    def get_status(self):
        return get_production_status(
            self.rehearsals_done, self.costumes_ready, self.scenery_ready,
        )

    def __str__(self):
        return self.title


class Actor(models.Model):
    name = models.CharField('Имя', max_length=256)
    gender = models.CharField('Пол', max_length=1,
                              choices=(('м', 'Мужской'), ('ж', 'Женский')))
    age = models.PositiveSmallIntegerField(
        'Возраст', validators=[MaxValueValidator(120)],
    )

    class Meta:
        verbose_name = 'актёр'
        verbose_name_plural = 'Актёры'
        ordering = ('name', 'pk')
        constraints = [
            models.CheckConstraint(condition=models.Q(age__lte=120),
                                   name='actor_age_limit'),
            models.CheckConstraint(condition=models.Q(gender__in=('м', 'ж')),
                                   name='actor_gender_valid'),
        ]

    def __str__(self):
        return self.name


class Role(models.Model):
    production = models.ForeignKey(
        Production, on_delete=models.PROTECT, related_name='roles',
        verbose_name='Постановка',
    )
    title = models.CharField('Название роли', max_length=256)
    required_gender = models.CharField(
        'Пол', max_length=1, choices=(('м', 'Мужской'), ('ж', 'Женский')),
    )
    min_age = models.PositiveSmallIntegerField('Возраст от')
    max_age = models.PositiveSmallIntegerField('Возраст до')

    class Meta:
        verbose_name = 'роль'
        verbose_name_plural = 'Роли'
        ordering = ('pk',)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(max_age__gte=models.F('min_age'),
                                   max_age__lte=120), name='role_age_range',
            ),
            models.CheckConstraint(
                condition=models.Q(required_gender__in=('м', 'ж')),
                name='role_gender_valid',
            ),
        ]

    def __str__(self):
        return self.title
