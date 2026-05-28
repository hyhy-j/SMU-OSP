from django.urls import path
from . import views

urlpatterns = [
    path("", views.OpenSourceList.as_view()),
    path("propose/", views.OpenSourcePropose.as_view()),
    path("pending/", views.OpenSourcePendingList.as_view()),
    path("<int:pk>/", views.OpenSourceDetail.as_view()),
    path("<int:pk>/review/", views.OpenSourceReview.as_view()),
]
