from django.urls import path

from . import views

app_name = "repertoire"
urlpatterns = [
    path("", views.productions, name="productions"),
    path("<int:production_id>/poster/", views.edit_poster, name="edit_poster"),
    path("<int:production_id>/", views.ProductionDetailView.as_view(),
         name="production_detail"),
    path("<slug:slug>/", views.ProductionSlugView.as_view(),
         name="production_slug"),
]
