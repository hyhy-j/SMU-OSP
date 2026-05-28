from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.exceptions import NotFound

from .models import OpenSource
from .serializers import OpenSourceSerializer


class OpenSourceList(APIView):
    def get(self, request):
        category = request.query_params.get("category")
        difficulty = request.query_params.get("difficulty")

        qs = OpenSource.objects.all().order_by("name")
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
