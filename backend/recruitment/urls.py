from django.urls import path
from . import views

urlpatterns = [
    path("", views.RecruitmentPostList.as_view()),
    path("<int:pk>/", views.RecruitmentPostDetail.as_view()),
    path("<int:pk>/applications/", views.ProjectApplicationList.as_view()),
    path(
        "<int:pk>/applications/<int:application_id>/accept/",
        views.ProjectApplicationAccept.as_view(),
    ),
    path(
        "<int:pk>/applications/<int:application_id>/reject/",
        views.ProjectApplicationReject.as_view(),
    ),
]
