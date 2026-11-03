
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Production',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=256, verbose_name='Название')),
                ('author', models.CharField(max_length=256, verbose_name='Автор')),
                ('genre', models.CharField(max_length=100, verbose_name='Жанр')),
                ('premiere_date', models.DateField(verbose_name='Премьера')),
                ('rehearsals_done', models.BooleanField(default=False, verbose_name='Репетиции завершены')),
                ('costumes_ready', models.BooleanField(default=False, verbose_name='Костюмы готовы')),
                ('scenery_ready', models.BooleanField(default=False, verbose_name='Декорации готовы')),
            ],
            options={
                'verbose_name': 'постановка',
                'verbose_name_plural': 'Постановки',
                'ordering': ('premiere_date', 'pk'),
            },
        ),
        migrations.CreateModel(
            name='Actor',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=256, verbose_name='Имя')),
                ('gender', models.CharField(choices=[('м', 'Мужской'), ('ж', 'Женский')], max_length=1, verbose_name='Пол')),
                ('age', models.PositiveSmallIntegerField(validators=[django.core.validators.MaxValueValidator(120)], verbose_name='Возраст')),
            ],
            options={
                'ordering': ('name', 'pk'),
                'constraints': [models.CheckConstraint(condition=models.Q(('age__lte', 120)), name='actor_age_limit'), models.CheckConstraint(condition=models.Q(('gender__in', ('м', 'ж'))), name='actor_gender_valid')],
            },
        ),
        migrations.CreateModel(
            name='Role',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=256, verbose_name='Название роли')),
                ('required_gender', models.CharField(choices=[('м', 'Мужской'), ('ж', 'Женский')], max_length=1, verbose_name='Пол')),
                ('min_age', models.PositiveSmallIntegerField(verbose_name='Возраст от')),
                ('max_age', models.PositiveSmallIntegerField(verbose_name='Возраст до')),
                ('production', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='roles', to='repertoire.production', verbose_name='Постановка')),
            ],
            options={
                'ordering': ('pk',),
                'constraints': [models.CheckConstraint(condition=models.Q(('max_age__gte', models.F('min_age')), ('max_age__lte', 120)), name='role_age_range'), models.CheckConstraint(condition=models.Q(('required_gender__in', ('м', 'ж'))), name='role_gender_valid')],
            },
        ),
    ]
