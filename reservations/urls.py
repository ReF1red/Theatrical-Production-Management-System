from django.urls import path

from . import views

app_name = "reservations"
urlpatterns = [
    path("", views.BookingListView.as_view(), name="bookings"),
    path("new/", views.BookingCreateView.as_view(), name="booking_create"),
    path("<int:booking_id>/", views.BookingDetailView.as_view(),
         name="booking_detail"),
    path("<int:booking_id>/edit/", views.BookingUpdateView.as_view(),
         name="booking_edit"),
    path("<int:booking_id>/cancel/", views.booking_cancel,
         name="booking_cancel"),
]
