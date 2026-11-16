from django.urls import path

from . import views

app_name = "reservations"
urlpatterns = [
    path("", views.bookings, name="bookings"),
    path("new/", views.booking_create, name="booking_create"),
    path("<int:booking_id>/", views.booking_detail, name="booking_detail"),
    path("<int:booking_id>/edit/", views.booking_edit, name="booking_edit"),
    path("<int:booking_id>/cancel/", views.booking_cancel,
         name="booking_cancel"),
]
