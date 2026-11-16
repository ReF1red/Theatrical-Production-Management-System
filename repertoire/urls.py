from django.urls import path

from . import views

app_name = "repertoire"
urlpatterns = [
    path("", views.productions, name="productions"),
    path("<int:production_id>/poster/", views.edit_poster, name="edit_poster"),
    path("<int:production_id>/", views.production_detail,
         name="production_detail"),
    path("<slug:slug>/", views.production_by_slug, name="production_slug"),
]
