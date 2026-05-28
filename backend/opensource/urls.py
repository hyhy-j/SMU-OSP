from django.urls import path
from . import views

urlpatterns = [
    path("", views.OpenSourceList.as_view()),
    path("<int:pk>/", views.OpenSourceDetail.as_view()),
]
