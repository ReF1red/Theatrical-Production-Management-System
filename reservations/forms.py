from django import forms
from django.utils import timezone

from performances.models import Show

from .models import Booking

ORDERING = {
    'newest': ('-pk',), 'oldest': ('pk',),
    'date': ('show__datetime', 'pk'), 'price': ('price', 'pk'),
    '-price': ('-price', 'pk'),
    'production': ('show__production__title', 'pk'),
}
SORT_CHOICES = tuple(zip(ORDERING, (
    'Сначала новые', 'Сначала старые', 'По дате показа',
    'По цене ↑', 'По цене ↓', 'По постановке',
)))


class BookingFilterForm(forms.Form):
    status = forms.ChoiceField(
        label='Статус', required=False, initial=Booking.Status.ACTIVE,
        choices=(('all', 'Все'), *Booking.Status.choices),
    )
    q = forms.CharField(
        label='Постановка', required=False, max_length=256,
        widget=forms.TextInput(attrs={'placeholder': 'Название'}),
    )
    date = forms.DateField(
        label='Дата показа', required=False, input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
    )
    show = forms.ModelChoiceField(
        label='Показ', required=False,
        queryset=Show.objects.select_related('production'),
        empty_label='Все показы',
    )
    sort = forms.ChoiceField(
        label='Сортировка', required=False, initial='newest',
        choices=SORT_CHOICES,
    )


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ('show', 'seat_number', 'zone', 'category', 'price')
        labels = {'seat_number': 'Номер места', 'price': 'Цена, ₽'}
        widgets = {
            'seat_number': forms.NumberInput(
                attrs={
                    'placeholder': 'Например, 200', 'class': 'form-control',
                },
            ),
        }
        help_texts = {'seat_number': 'Номер не больше вместимости зала.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['show'].queryset = Show.objects.select_related(
            'production',
        )
        for field in self.fields.values():
            css_class = (
                'form-select' if isinstance(field.widget, forms.Select)
                else 'form-control'
            )
            field.widget.attrs.setdefault('class', css_class)

    def clean_show(self):
        show = self.cleaned_data['show']
        if show.datetime < timezone.now():
            raise forms.ValidationError(
                'Этот показ уже начался. Выберите будущий показ.',
            )
        return show

    def clean(self):
        data = super().clean()
        show = data.get('show')
        seat = data.get('seat_number')
        if show and seat is not None:
            occupied = Booking.objects.active().filter(
                show=show, seat_number=seat,
            )
            if occupied.exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError(
                    'Это место уже занято на выбранном показе.',
                )
        return data
