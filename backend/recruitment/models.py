from django.db import models
from django.conf import settings
from common.models import CommonModel
from opensource.models import OpenSource


class RoleChoice(models.TextChoices):
    FRONTEND = "FRONTEND", "프론트엔드"
    BACKEND = "BACKEND", "백엔드"
    ML = "ML", "ML"
    PLANNING = "PLANNING", "기획"


class StatusChoice(models.TextChoices):
    OPEN = "OPEN", "모집 중"
    CLOSED = "CLOSED", "모집 완료"


class ApplicationStatusChoice(models.TextChoices):
    PENDING = "PENDING", "대기 중"
    ACCEPTED = "ACCEPTED", "수락"
    REJECTED = "REJECTED", "거절"


class RecruitmentPost(CommonModel):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recruitment_posts",
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(
        max_length=10, choices=StatusChoice, default=StatusChoice.OPEN
    )
    deadline = models.DateTimeField(null=True, blank=True)
    open_sources = models.ManyToManyField(
        OpenSource,
        through="RecruitmentPostOpenSource",
        related_name="recruitment_posts",
    )

    def __str__(self):
        return self.title

    class Meta:
        verbose_name_plural = "Recruitment Posts"


class RecruitmentPostOpenSource(CommonModel):
    post = models.ForeignKey(
        RecruitmentPost, on_delete=models.CASCADE, related_name="post_open_sources"
    )
    opensource = models.ForeignKey(
        OpenSource, on_delete=models.CASCADE, related_name="post_open_sources"
    )

    class Meta:
        unique_together = ("post", "opensource")
        verbose_name_plural = "Recruitment Post Open Sources"


class RecruitmentPostRole(CommonModel):
    post = models.ForeignKey(
        RecruitmentPost, on_delete=models.CASCADE, related_name="roles"
    )
    role = models.CharField(max_length=20, choices=RoleChoice)
    max_count = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ("post", "role")
        verbose_name_plural = "Recruitment Post Roles"


class ProjectApplication(CommonModel):
    post = models.ForeignKey(
        RecruitmentPost, on_delete=models.CASCADE, related_name="applications"
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    message = models.TextField(blank=True)
    role = models.CharField(max_length=20, choices=RoleChoice)
    status = models.CharField(
        max_length=10,
        choices=ApplicationStatusChoice,
        default=ApplicationStatusChoice.PENDING,
    )

    class Meta:
        unique_together = ("post", "applicant")
        verbose_name_plural = "Project Applications"


class ProjectMember(CommonModel):
    post = models.ForeignKey(
        RecruitmentPost, on_delete=models.CASCADE, related_name="members"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="project_memberships",
    )
    role = models.CharField(max_length=20, choices=RoleChoice)

    class Meta:
        unique_together = ("post", "user")
        verbose_name_plural = "Project Members"
