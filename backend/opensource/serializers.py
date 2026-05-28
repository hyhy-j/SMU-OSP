from rest_framework.serializers import ModelSerializer
from .models import OpenSource


class OpenSourceSerializer(ModelSerializer):
    class Meta:
        model = OpenSource
        fields = (
            "id",
            "name",
            "category",
            "description_ko",
            "use_case",
            "difficulty",
            "github_url",
        )
