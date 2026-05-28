from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated

from .models import OpenSource, OpenSourceStatusChoice
from .serializers import OpenSourceSerializer, OpenSourceProposeSerializer


class OpenSourceList(APIView):
    def get(self, request):
        category = request.query_params.get("category")
        difficulty = request.query_params.get("difficulty")

        qs = OpenSource.objects.filter(
            status=OpenSourceStatusChoice.APPROVED
        ).order_by("name")
        if category:
            qs = qs.filter(category=category)
        if difficulty:
            qs = qs.filter(difficulty=difficulty)

        serializer = OpenSourceSerializer(qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class OpenSourceDetail(APIView):
    def get_object(self, pk):
        try:
            return OpenSource.objects.get(pk=pk)
        except OpenSource.DoesNotExist:
            raise NotFound

    def get(self, request, pk):
        opensource = self.get_object(pk)
        serializer = OpenSourceSerializer(opensource)
        return Response(serializer.data, status=status.HTTP_200_OK)


class OpenSourcePropose(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OpenSourceProposeSerializer(
            data=request.data, context={"request": request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OpenSourcePendingList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_staff:
            raise PermissionDenied
        qs = OpenSource.objects.filter(
            status=OpenSourceStatusChoice.PENDING
        ).order_by("created_at")
        serializer = OpenSourceSerializer(qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class OpenSourceReview(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, pk):
        try:
            return OpenSource.objects.get(pk=pk, status=OpenSourceStatusChoice.PENDING)
        except OpenSource.DoesNotExist:
            raise NotFound

    def post(self, request, pk):
        if not request.user.is_staff:
            raise PermissionDenied

        opensource = self.get_object(pk)
        action = request.data.get("action")

        if action == "approve":
            opensource.status = OpenSourceStatusChoice.APPROVED
            opensource.save()
            return Response({"message": f"'{opensource.name}' 승인 완료"}, status=status.HTTP_200_OK)
        elif action == "reject":
            opensource.status = OpenSourceStatusChoice.REJECTED
            opensource.save()
            return Response({"message": f"'{opensource.name}' 거절 완료"}, status=status.HTTP_200_OK)

        return Response(
            {"error": "action은 'approve' 또는 'reject'여야 합니다."},
            status=status.HTTP_400_BAD_REQUEST,
        )
