from django.urls import include, path
from django.conf import settings

urlpatterns = [
    path("", include("homepage.urls")),
    path("productions/", include("repertoire.urls")),
    path("shows/", include("performances.urls")),
    path("bookings/", include("reservations.urls")),
]

handler404 = "homepage.views.page_not_found"

if settings.DEBUG and settings.DATA_SOURCE == "orm":
    urlpatterns += [path("__debug__/", include("debug_toolbar.urls"))]
