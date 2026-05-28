from rest_framework import serializers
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
            "status",
        )


class OpenSourceProposeSerializer(ModelSerializer):
    class Meta:
        model = OpenSource
        fields = (
            "name",
            "category",
            "description_ko",
            "use_case",
            "difficulty",
            "github_url",
        )

    def create(self, validated_data):
        return OpenSource.objects.create(
            **validated_data,
            status="PENDING",
            proposed_by=self.context["request"].user,
        )
