from rest_framework import serializers
from .models import Task
from users.serializers import UserSimpleSerializer
from projects.serializers import ProjectSerializer
from projects.models import Project
from django.contrib.auth import get_user_model
# 🔔 Notification support
from notifications.models import Notification
from django.contrib.contenttypes.models import ContentType

User = get_user_model()
class TaskSerializer(serializers.ModelSerializer):
    assigned_to = UserSimpleSerializer(read_only=True)
    assigned_to_id = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), source="assigned_to", write_only=True, allow_null=True, required=False)
    #project = ProjectSerializer(read_only=True)
    #project = serializers.StringRelatedField(read_only=True)
    project = ProjectSerializer(read_only=True)

    project_id = serializers.PrimaryKeyRelatedField(
    queryset=Project.objects.all(),
    source="project",
    write_only=True,
    required=True
    )
 


    class Meta:
        model = Task
        fields = ["id","project","project_id","title","description","priority","status","is_approved","rejection_reason", "due_date","assigned_to","assigned_to_id","created_by","created_at","updated_at"]
        read_only_fields = ["created_by","created_at","updated_at"]
        
    def validate(self, attrs):
        request = self.context.get("request")
        user = request.user if request else None

        new_status = attrs.get("status")
        is_approved = attrs.get("is_approved")
        reason = attrs.get("rejection_reason")

        # ❌ Reject must have reason
        if is_approved is False and not reason:
            raise serializers.ValidationError({
                "rejection_reason": "Rejection reason is required"
            })

        # 🔁 Resubmit clears review
        if (
            new_status == Task.STATUS_DONE
            and is_approved is None
            and "rejection_reason" not in attrs
        ):
            attrs["rejection_reason"] = ""

        return attrs
    def create(self, validated_data):
        request = self.context.get("request")
        if request and request.user:
            validated_data["created_by"] = request.user
        task = super().create(validated_data)

        if task.assigned_to:
            Notification.objects.create(
                actor=task.created_by,
                recipient=task.assigned_to,
                verb=f"assigned you a task: {task.title}",
                content_type=ContentType.objects.get_for_model(Task),
                object_id=task.id,
            )

        return task
    

    def update(self, instance, validated_data):
        old_status = instance.status
        old_assignee = instance.assigned_to

        task = super().update(instance, validated_data)

        request = self.context.get("request")
        actor = request.user if request else None

    # 🔔 Status change notification
        if "status" in validated_data and old_status != task.status:
            if task.assigned_to:
                Notification.objects.create(
                    actor=actor,
                    recipient=task.assigned_to,
                    verb=f"changed task status ({old_status} → {task.status}): {task.title}",
                    content_type=ContentType.objects.get_for_model(Task),
                    object_id=task.id,
            )

    # 🔔 Re-assign notification
        if "assigned_to" in validated_data and old_assignee != task.assigned_to:
            if task.assigned_to:
                Notification.objects.create(
                    actor=actor,
                    recipient=task.assigned_to,
                    verb=f"assigned you a task: {task.title}",
                    content_type=ContentType.objects.get_for_model(Task),
                    object_id=task.id,
            )

        return task

