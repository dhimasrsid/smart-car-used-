from django.urls import path
from core import views

urlpatterns = [
    path("", views.home, name="home"),
    path("data/", views.data, name="data"),
    path("transparansi/", views.transparansi, name="transparansi"),
    path("model/", views.model_page, name="model"),
    path("prediksi/", views.prediksi, name="prediksi"),
    path("api/models/", views.api_models),
    path("api/defaults/", views.api_defaults),
]
