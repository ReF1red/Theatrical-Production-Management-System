from django.db.models import Avg, Count, Q, Sum

from .models import Booking


def booking_statistics():
    active = Q(is_cancelled=False)
    return Booking.objects.aggregate(
        count=Count('pk', filter=active),
        revenue=Sum('price', filter=active, default=0),
        average_price=Avg('price', filter=active, default=0),
        discount_count=Count('pk', filter=active & Q(category='льготный')),
        cancelled_count=Count('pk', filter=Q(is_cancelled=True)),
    )
