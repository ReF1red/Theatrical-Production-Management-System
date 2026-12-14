from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'show', 'seat_number', 'category', 'price', 'status',
                    'user')
    list_filter = ('status', 'category', 'show__hall')
    search_fields = ('show__production__title', 'show__hall')
    list_select_related = ('show__production', 'user')
    ordering = ('-pk',)
    list_per_page = 10
