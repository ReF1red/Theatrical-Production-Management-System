from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet

from reservations.models import Booking
from .models import Show


class BookingInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        occupied = set()
        for form in self.forms:
            data = form.cleaned_data
            if (not data or data.get('DELETE')
                    or data.get('status') != 'active'):
                continue
            seat = data.get('seat_number')
            if seat in occupied:
                raise ValidationError(
                    'Активные брони одного места повторяются.',
                )
            occupied.add(seat)


class BookingInline(admin.TabularInline):
    formset = BookingInlineFormSet
    model = Booking
    extra = 0
    fields = ('seat_number', 'zone', 'category', 'price', 'status')


@admin.register(Show)
class ShowAdmin(admin.ModelAdmin):
    list_display = ('production', 'datetime', 'hall', 'capacity', 'is_large')
    list_select_related = ('production',)
    list_filter = ('hall', 'datetime')
    search_fields = ('production__title', 'hall')
    ordering = ('datetime',)
    readonly_fields = ('is_large',)
    inlines = (BookingInline,)
    list_per_page = 10
