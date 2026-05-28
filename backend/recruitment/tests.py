from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from opensource.models import OpenSource
from recruitment.models import (
    RecruitmentPost,
    RecruitmentPostOpenSource,
    RecruitmentPostRole,
    ProjectApplication,
    ProjectMember,
)

User = get_user_model()


class RecruitmentTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.author = User.objects.create_user(
            username="author",
            password="testpass123!",
            github_email="author@smu.ac.kr",
            name="작성자",
            student_id=20240001,
            major="컴퓨터과학",
        )
        self.applicant = User.objects.create_user(
            username="applicant",
            password="testpass123!",
            github_email="applicant@smu.ac.kr",
            name="지원자",
            student_id=20240002,
            major="소프트웨어융합",
        )
        self.other = User.objects.create_user(
            username="other",
            password="testpass123!",
            github_email="other@smu.ac.kr",
            name="제3자",
            student_id=20240003,
            major="통계학",
        )

        self.langchain = OpenSource.objects.create(
            name="LangChain",
            category="FRAMEWORK",
            description_ko="LLM 프레임워크",
            difficulty="INTERMEDIATE",
            github_url="https://github.com/langchain-ai/langchain",
        )
        self.fastapi = OpenSource.objects.create(
            name="FastAPI",
            category="FRAMEWORK",
            description_ko="Python API 프레임워크",
            difficulty="BEGINNER",
            github_url="https://github.com/fastapi/fastapi",
        )

        self.post = RecruitmentPost.objects.create(
            author=self.author,
            title="RAG 챗봇 프로젝트",
            description="LangChain과 FastAPI를 활용한 챗봇 개발",
        )
        RecruitmentPostOpenSource.objects.create(post=self.post, opensource=self.langchain)
        RecruitmentPostOpenSource.objects.create(post=self.post, opensource=self.fastapi)
        RecruitmentPostRole.objects.create(post=self.post, role="BACKEND")
        RecruitmentPostRole.objects.create(post=self.post, role="ML")


class RecruitmentPostListTest(RecruitmentTestCase):
    """게시글 목록 및 필터링"""

    def test_목록_비로그인_조회_가능(self):
        res = self.client.get("/api/v1/recruitment/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)

    def test_오픈소스_태그_필터링(self):
        res = self.client.get(f"/api/v1/recruitment/?opensource={self.langchain.pk}")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)

    def test_존재하지_않는_오픈소스_필터링_결과_없음(self):
        res = self.client.get("/api/v1/recruitment/?opensource=9999")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 0)

    def test_역할_태그_필터링(self):
        res = self.client.get("/api/v1/recruitment/?role=BACKEND")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)

    def test_해당없는_역할_필터링_결과_없음(self):
        res = self.client.get("/api/v1/recruitment/?role=FRONTEND")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 0)


class RecruitmentPostCreateTest(RecruitmentTestCase):
    """게시글 등록"""

    def test_로그인_사용자_게시글_등록_성공(self):
        self.client.force_authenticate(user=self.author)
        res = self.client.post("/api/v1/recruitment/", {
            "title": "새 프로젝트",
            "description": "설명",
            "opensource_ids": [self.langchain.pk],
            "roles": [{"role": "FRONTEND", "max_count": 2}],
        }, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_비로그인_게시글_등록_불가(self):
        res = self.client.post("/api/v1/recruitment/", {
            "title": "새 프로젝트",
            "description": "설명",
            "opensource_ids": [self.langchain.pk],
            "roles": [{"role": "FRONTEND", "max_count": 2}],
        }, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class ProjectApplicationTest(RecruitmentTestCase):
    """지원 흐름"""

    def test_지원자_지원_성공(self):
        self.client.force_authenticate(user=self.applicant)
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/",
            {"role": "BACKEND", "message": "함께하고 싶습니다."},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["status"], "PENDING")
        self.assertEqual(res.data["role"], "BACKEND")

    def test_역할_없이_지원_불가(self):
        self.client.force_authenticate(user=self.applicant)
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/",
            {"message": "역할 없이 지원"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_본인_게시글_지원_불가(self):
        self.client.force_authenticate(user=self.author)
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/",
            {"role": "BACKEND", "message": "내 글에 지원"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_중복_지원_불가(self):
        self.client.force_authenticate(user=self.applicant)
        self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/",
            {"role": "BACKEND", "message": "첫 번째 지원"},
            format="json",
        )
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/",
            {"role": "ML", "message": "두 번째 지원"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_비로그인_지원_불가(self):
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/",
            {"role": "BACKEND", "message": "비로그인 지원"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_지원_목록_작성자만_조회_가능(self):
        ProjectApplication.objects.create(
            post=self.post, applicant=self.applicant, role="BACKEND", message="지원합니다."
        )
        self.client.force_authenticate(user=self.author)
        res = self.client.get(f"/api/v1/recruitment/{self.post.pk}/applications/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)

    def test_지원_목록_제3자_조회_불가(self):
        self.client.force_authenticate(user=self.other)
        res = self.client.get(f"/api/v1/recruitment/{self.post.pk}/applications/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class ProjectApplicationAcceptTest(RecruitmentTestCase):
    """수락 흐름 및 프로필 자동 누적"""

    def setUp(self):
        super().setUp()
        self.application = ProjectApplication.objects.create(
            post=self.post,
            applicant=self.applicant,
            role="BACKEND",
            message="지원합니다.",
        )

    def test_수락_시_ProjectMember_생성(self):
        self.client.force_authenticate(user=self.author)
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{self.application.pk}/accept/",
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(
            ProjectMember.objects.filter(post=self.post, user=self.applicant).exists()
        )

    def test_수락_시_지원_역할이_ProjectMember_역할로_반영(self):
        self.client.force_authenticate(user=self.author)
        self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{self.application.pk}/accept/",
            format="json",
        )
        member = ProjectMember.objects.get(post=self.post, user=self.applicant)
        self.assertEqual(member.role, self.application.role)

    def test_수락_시_지원_상태_변경(self):
        self.client.force_authenticate(user=self.author)
        self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{self.application.pk}/accept/",
            format="json",
        )
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, "ACCEPTED")

    def test_수락_시_프로필_오픈소스_누적(self):
        self.client.force_authenticate(user=self.author)
        self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{self.application.pk}/accept/",
            format="json",
        )
        accumulated = OpenSource.objects.filter(
            recruitment_posts__members__user=self.applicant
        ).distinct()
        self.assertIn(self.langchain, accumulated)
        self.assertIn(self.fastapi, accumulated)

    def test_제3자_수락_불가(self):
        self.client.force_authenticate(user=self.other)
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{self.application.pk}/accept/",
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class ProjectApplicationRejectTest(RecruitmentTestCase):
    """거절 흐름"""

    def setUp(self):
        super().setUp()
        self.application = ProjectApplication.objects.create(
            post=self.post,
            applicant=self.applicant,
            role="BACKEND",
            message="지원합니다.",
        )

    def test_거절_시_상태_REJECTED_변경(self):
        self.client.force_authenticate(user=self.author)
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{self.application.pk}/reject/",
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, "REJECTED")

    def test_거절_시_ProjectMember_미생성(self):
        self.client.force_authenticate(user=self.author)
        self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{self.application.pk}/reject/",
            format="json",
        )
        self.assertFalse(
            ProjectMember.objects.filter(post=self.post, user=self.applicant).exists()
        )

    def test_이미_처리된_지원_거절_불가(self):
        self.application.status = "ACCEPTED"
        self.application.save()
        self.client.force_authenticate(user=self.author)
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{self.application.pk}/reject/",
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_제3자_거절_불가(self):
        self.client.force_authenticate(user=self.other)
        res = self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{self.application.pk}/reject/",
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AutoCloseTest(RecruitmentTestCase):
    """자동 마감 로직"""

    def test_모든_역할_인원_충족_시_CLOSED(self):
        RecruitmentPostRole.objects.filter(post=self.post).update(max_count=1)

        application = ProjectApplication.objects.create(
            post=self.post, applicant=self.applicant, role="BACKEND"
        )
        second_applicant = User.objects.create_user(
            username="applicant2",
            password="testpass123!",
            github_email="a2@smu.ac.kr",
            name="지원자2",
            student_id=20240004,
            major="컴퓨터과학",
        )
        application2 = ProjectApplication.objects.create(
            post=self.post, applicant=second_applicant, role="ML"
        )

        self.client.force_authenticate(user=self.author)
        self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{application.pk}/accept/",
            format="json",
        )
        self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{application2.pk}/accept/",
            format="json",
        )

        self.post.refresh_from_db()
        self.assertEqual(self.post.status, "CLOSED")

    def test_일부_역할_미충족_시_OPEN_유지(self):
        RecruitmentPostRole.objects.filter(post=self.post, role="BACKEND").update(max_count=1)
        RecruitmentPostRole.objects.filter(post=self.post, role="ML").update(max_count=2)

        application = ProjectApplication.objects.create(
            post=self.post, applicant=self.applicant, role="BACKEND"
        )
        self.client.force_authenticate(user=self.author)
        self.client.post(
            f"/api/v1/recruitment/{self.post.pk}/applications/{application.pk}/accept/",
            format="json",
        )

        self.post.refresh_from_db()
        self.assertEqual(self.post.status, "OPEN")

    def test_마감일_지난_게시글_자동_CLOSED(self):
        from django.utils import timezone
        from recruitment.tasks import close_expired_posts

        self.post.deadline = timezone.now() - timezone.timedelta(hours=1)
        self.post.save()

        close_expired_posts()

        self.post.refresh_from_db()
        self.assertEqual(self.post.status, "CLOSED")

    def test_마감일_미도달_게시글_OPEN_유지(self):
        from django.utils import timezone
        from recruitment.tasks import close_expired_posts

        self.post.deadline = timezone.now() + timezone.timedelta(hours=1)
        self.post.save()

        close_expired_posts()

        self.post.refresh_from_db()
        self.assertEqual(self.post.status, "OPEN")
