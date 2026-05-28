from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from opensource.models import OpenSource

User = get_user_model()


class OpenSourceTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="user",
            password="testpass123!",
            github_email="user@smu.ac.kr",
            name="일반유저",
            student_id=20240001,
            major="컴퓨터과학",
        )
        self.admin = User.objects.create_user(
            username="admin",
            password="testpass123!",
            github_email="admin@smu.ac.kr",
            name="관리자",
            student_id=20240000,
            major="컴퓨터과학",
            is_staff=True,
        )
        self.approved = OpenSource.objects.create(
            name="LangChain",
            category="FRAMEWORK",
            description_ko="LLM 프레임워크",
            difficulty="INTERMEDIATE",
            github_url="https://github.com/langchain-ai/langchain",
            status="APPROVED",
        )
        self.pending = OpenSource.objects.create(
            name="FastAPI",
            category="FRAMEWORK",
            description_ko="Python API 프레임워크",
            difficulty="BEGINNER",
            github_url="https://github.com/fastapi/fastapi",
            status="PENDING",
            proposed_by=self.user,
        )


class OpenSourceListTest(OpenSourceTestCase):
    """목록 조회 - 승인된 것만 노출"""

    def test_목록에_승인된_오픈소스만_노출(self):
        res = self.client.get("/api/v1/opensource/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        names = [item["name"] for item in res.data]
        self.assertIn("LangChain", names)
        self.assertNotIn("FastAPI", names)


class OpenSourceProposeTest(OpenSourceTestCase):
    """사용자 제안"""

    def test_로그인_사용자_제안_성공(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post("/api/v1/opensource/propose/", {
            "name": "Whisper",
            "category": "AI_MODEL",
            "description_ko": "음성 인식 모델",
            "difficulty": "INTERMEDIATE",
            "github_url": "https://github.com/openai/whisper",
        }, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            OpenSource.objects.get(name="Whisper").status, "PENDING"
        )

    def test_비로그인_제안_불가(self):
        res = self.client.post("/api/v1/opensource/propose/", {
            "name": "Whisper",
            "category": "AI_MODEL",
            "description_ko": "음성 인식 모델",
            "difficulty": "INTERMEDIATE",
            "github_url": "https://github.com/openai/whisper",
        }, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class OpenSourceReviewTest(OpenSourceTestCase):
    """관리자 승인/거절"""

    def test_관리자_승인(self):
        self.client.force_authenticate(user=self.admin)
        res = self.client.post(
            f"/api/v1/opensource/{self.pending.pk}/review/",
            {"action": "approve"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, "APPROVED")

    def test_관리자_거절(self):
        self.client.force_authenticate(user=self.admin)
        res = self.client.post(
            f"/api/v1/opensource/{self.pending.pk}/review/",
            {"action": "reject"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, "REJECTED")

    def test_일반유저_승인_불가(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post(
            f"/api/v1/opensource/{self.pending.pk}/review/",
            {"action": "approve"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_잘못된_action_요청(self):
        self.client.force_authenticate(user=self.admin)
        res = self.client.post(
            f"/api/v1/opensource/{self.pending.pk}/review/",
            {"action": "invalid"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_검토중_목록_관리자만_조회(self):
        self.client.force_authenticate(user=self.admin)
        res = self.client.get("/api/v1/opensource/pending/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)

    def test_검토중_목록_일반유저_조회_불가(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.get("/api/v1/opensource/pending/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
