from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated

from .models import RecruitmentPost, ProjectApplication, ProjectMember, RecruitmentPostRole
from .serializers import (
    RecruitmentPostListSerializer,
    RecruitmentPostCreateSerializer,
    ProjectApplicationSerializer,
)


class RecruitmentPostList(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        qs = RecruitmentPost.objects.all().order_by("-created_at")

        opensource_id = request.query_params.get("opensource")
        role = request.query_params.get("role")
        post_status = request.query_params.get("status")

        if opensource_id:
            qs = qs.filter(open_sources__id=opensource_id)
        if role:
            qs = qs.filter(roles__role=role)
        if post_status:
            qs = qs.filter(status=post_status)

        serializer = RecruitmentPostListSerializer(qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = RecruitmentPostCreateSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RecruitmentPostDetail(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_object(self, pk):
        try:
            return RecruitmentPost.objects.get(pk=pk)
        except RecruitmentPost.DoesNotExist:
            raise NotFound

    def get(self, request, pk):
        post = self.get_object(pk)
        serializer = RecruitmentPostListSerializer(post)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        post = self.get_object(pk)
        if post.author != request.user:
            raise PermissionDenied
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectApplicationList(APIView):
    permission_classes = [IsAuthenticated]

    def get_post(self, pk):
        try:
            return RecruitmentPost.objects.get(pk=pk)
        except RecruitmentPost.DoesNotExist:
            raise NotFound

    def post(self, request, pk):
        post = self.get_post(pk)

        if post.author == request.user:
            return Response(
                {"error": "본인 게시글에는 지원할 수 없습니다."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if ProjectApplication.objects.filter(post=post, applicant=request.user).exists():
            return Response(
                {"error": "이미 지원한 게시글입니다."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        role = request.data.get("role")
        if not role:
            return Response(
                {"error": "지원 역할(role)을 선택해주세요."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        application = ProjectApplication.objects.create(
            post=post,
            applicant=request.user,
            role=role,
            message=request.data.get("message", ""),
        )
        serializer = ProjectApplicationSerializer(application)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def get(self, request, pk):
        post = self.get_post(pk)
        if post.author != request.user:
            raise PermissionDenied
        applications = post.applications.all().order_by("-created_at")
        serializer = ProjectApplicationSerializer(applications, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ProjectApplicationAccept(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk, application_id):
        try:
            post = RecruitmentPost.objects.get(pk=pk)
        except RecruitmentPost.DoesNotExist:
            raise NotFound

        if post.author != request.user:
            raise PermissionDenied

        try:
            application = ProjectApplication.objects.get(
                pk=application_id, post=post
            )
        except ProjectApplication.DoesNotExist:
            raise NotFound

        application.status = "ACCEPTED"
        application.save()

        ProjectMember.objects.get_or_create(
            post=post,
            user=application.applicant,
            defaults={"role": application.role},
        )

        self._check_and_close_if_full(post)

        return Response(
            {"message": f"{application.applicant.username}님이 수락되었습니다."},
            status=status.HTTP_200_OK,
        )

    def _check_and_close_if_full(self, post):
        roles = RecruitmentPostRole.objects.filter(post=post)
        for role_obj in roles:
            filled = ProjectMember.objects.filter(
                post=post, role=role_obj.role
            ).count()
            if filled < role_obj.max_count:
                return
        post.status = "CLOSED"
        post.save()


class ProjectApplicationReject(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk, application_id):
        try:
            post = RecruitmentPost.objects.get(pk=pk)
        except RecruitmentPost.DoesNotExist:
            raise NotFound

        if post.author != request.user:
            raise PermissionDenied

        try:
            application = ProjectApplication.objects.get(
                pk=application_id, post=post
            )
        except ProjectApplication.DoesNotExist:
            raise NotFound

        if application.status != "PENDING":
            return Response(
                {"error": "대기 중인 지원만 거절할 수 있습니다."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        application.status = "REJECTED"
        application.save()

        return Response(
            {"message": f"{application.applicant.username}님의 지원이 거절되었습니다."},
            status=status.HTTP_200_OK,
        )
