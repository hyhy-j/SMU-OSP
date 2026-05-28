from rest_framework import serializers
from rest_framework.serializers import ModelSerializer

from opensource.serializers import OpenSourceSerializer
from .models import (
    RecruitmentPost,
    RecruitmentPostOpenSource,
    RecruitmentPostRole,
    ProjectApplication,
    ProjectMember,
)


class RecruitmentPostRoleSerializer(ModelSerializer):
    class Meta:
        model = RecruitmentPostRole
        fields = ("role", "max_count")


class RecruitmentPostListSerializer(ModelSerializer):
    roles = RecruitmentPostRoleSerializer(many=True, read_only=True)
    open_sources = OpenSourceSerializer(many=True, read_only=True)
    author = serializers.StringRelatedField()

    class Meta:
        model = RecruitmentPost
        fields = (
            "id",
            "author",
            "title",
            "description",
            "status",
            "deadline",
            "open_sources",
            "roles",
            "created_at",
        )


class RecruitmentPostCreateSerializer(ModelSerializer):
    opensource_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True
    )
    roles = serializers.ListField(
        child=serializers.DictField(), write_only=True
    )

    class Meta:
        model = RecruitmentPost
        fields = ("title", "description", "deadline", "opensource_ids", "roles")

    def create(self, validated_data):
        opensource_ids = validated_data.pop("opensource_ids")
        roles = validated_data.pop("roles")

        post = RecruitmentPost.objects.create(**validated_data)

        for oid in opensource_ids:
            RecruitmentPostOpenSource.objects.create(post=post, opensource_id=oid)

        for role_data in roles:
            RecruitmentPostRole.objects.create(
                post=post,
                role=role_data["role"],
                max_count=role_data.get("max_count", 1),
            )

        return post


class ProjectApplicationSerializer(ModelSerializer):
    applicant = serializers.StringRelatedField()

    class Meta:
        model = ProjectApplication
        fields = ("id", "applicant", "role", "message", "status", "created_at")


class ProjectMemberSerializer(ModelSerializer):
    user = serializers.StringRelatedField()

    class Meta:
        model = ProjectMember
        fields = ("id", "user", "role", "created_at")
