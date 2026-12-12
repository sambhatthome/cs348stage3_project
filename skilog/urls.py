from django.urls import path

from . import views

urlpatterns = [
    path("", views.skiday_list, name="skiday_list"),
    path("days/add/", views.skiday_create, name="skiday_create"),
    path("days/<int:pk>/edit/", views.skiday_update, name="skiday_update"),
    path("days/<int:pk>/delete/", views.skiday_delete, name="skiday_delete"),
    path("report/", views.report, name="report"),
    path("resorts/", views.resort_list, name="resort_list"),
    path("resorts/<int:pk>/", views.resort_detail, name="resort_detail"),
]
