from django.db import models
from django.conf import settings
from common.models import CommonModel


class CategoryChoice(models.TextChoices):
    AI_MODEL = "AI_MODEL", "AI 모델"
    FRAMEWORK = "FRAMEWORK", "프레임워크"
    DATASET = "DATASET", "데이터셋"
    UTILITY = "UTILITY", "유틸리티"


class DifficultyChoice(models.TextChoices):
    BEGINNER = "BEGINNER", "입문"
    INTERMEDIATE = "INTERMEDIATE", "중급"
    ADVANCED = "ADVANCED", "고급"


class OpenSourceStatusChoice(models.TextChoices):
    APPROVED = "APPROVED", "승인"
    PENDING = "PENDING", "검토 중"
    REJECTED = "REJECTED", "거절"


class OpenSource(CommonModel):
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=20, choices=CategoryChoice)
    description_ko = models.TextField()
    use_case = models.TextField(blank=True)
    difficulty = models.CharField(max_length=20, choices=DifficultyChoice)
    github_url = models.URLField()
    status = models.CharField(
        max_length=10,
        choices=OpenSourceStatusChoice,
        default=OpenSourceStatusChoice.APPROVED,
    )
    proposed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="proposed_open_sources",
    )

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Open Sources"
