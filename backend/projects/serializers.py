from rest_framework import serializers
from .models import Project
from users.serializers import UserSimpleSerializer
from django.contrib.auth import get_user_model
from notifications.models import Notification
from django.contrib.contenttypes.models import ContentType


User = get_user_model()


class ProjectSerializer(serializers.ModelSerializer):
    # 🔹 Read-only members (for frontend display)
    members = UserSimpleSerializer(many=True, read_only=True)

    # 🔹 Write-only members IDs (for create/update)
    members_ids = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        many=True,
        write_only=True,
        source="members",
        required=False,          # ✅ FIX 1: make optional
    )

    # 🔹 Auto-set creator from JWT user
    created_by = UserSimpleSerializer(read_only=True)

    created_by_id = serializers.HiddenField(
        default=serializers.CurrentUserDefault(),
        source="created_by"
)


    class Meta:
        model = Project
        fields = [
            "id",
            "title",
            "description",
            "start_date",
            "end_date",
            "status",
            "rejection_reason",
            "members",
            "members_ids",
            "created_by",
            "created_by_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def create(self, validated_data):
        # members comes from members_ids because of source="members"
        members = validated_data.pop("members", [])
        project = Project.objects.create(**validated_data)

        if members:
            project.members.set(members)

            for user in members:
                if user != project.created_by:
                    try:  # ✅ SAFETY: notifications must never crash project creation
                        Notification.objects.create(
                            actor=project.created_by,
                            recipient=user,
                            verb=f"created a project: {project.title}",
                            content_type=ContentType.objects.get_for_model(Project),
                            object_id=project.id,
                        )
                    except Exception as e:
                        print("Notification error:", e)
        return project

    def update(self, instance, validated_data):
        members = validated_data.pop("members", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if members is not None:
            instance.members.set(members)
        

            for user in members:
                try:  # ✅ SAFETY
                    Notification.objects.create(
                        actor=self.context["request"].user,
                        recipient=user,
                        verb=f"updated project: {instance.title}",
                        content_type=ContentType.objects.get_for_model(Project),
                        object_id=instance.id,
                    )
                except Exception as e:
                    print("Notification error:", e)

        instance.save()
        return instance
