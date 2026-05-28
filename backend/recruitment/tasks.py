from django.utils import timezone
from celery import shared_task

from .models import RecruitmentPost, StatusChoice


@shared_task
def close_expired_posts():
    now = timezone.now()
    expired = RecruitmentPost.objects.filter(
        status=StatusChoice.OPEN,
        deadline__lte=now,
    )
    count = expired.update(status=StatusChoice.CLOSED)
    return f"{count}개 게시글 마감 처리 완료"
