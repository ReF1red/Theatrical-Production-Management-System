from django.db.models import Avg, Count, Q, Sum

from .models import Booking


def booking_statistics(bookings=None):
    if bookings is None:
        bookings = Booking.objects.all()
    active = Q(status='active')
    return bookings.aggregate(
        count=Count('pk', filter=active),
        revenue=Sum('price', filter=active, default=0),
        average_price=Avg('price', filter=active, default=0),
        discount_count=Count('pk', filter=active & Q(category='льготный')),
        completed_count=Count('pk', filter=Q(status='completed')),
        cancelled_count=Count('pk', filter=Q(status='cancelled')),
    )
