from rest_framework import serializers
from .models import Notification
from users.serializers import UserSimpleSerializer
from django.contrib.contenttypes.models import ContentType

class NotificationSerializer(serializers.ModelSerializer):
    actor = UserSimpleSerializer(read_only=True)
    recipient = UserSimpleSerializer(read_only=True)

    # ✅ Frontend-friendly fields
    actor_name = serializers.SerializerMethodField()
    related_object = serializers.SerializerMethodField()
    link = serializers.SerializerMethodField()
    timestamp = serializers.DateTimeField(
    source="created_at",
    format="%Y-%m-%dT%H:%M:%SZ",  # ✅ ISO 8601 format → JS safe
    read_only=True
)


    class Meta:
        model = Notification
        fields = [
            "id",
            "actor",
            "actor_name",
            "recipient",
            "verb",
            "related_object",
            "link",
            "is_read",
            "timestamp",
        ]

    def get_actor_name(self, obj):
        if obj.actor:
            return obj.actor.first_name or obj.actor.username
        return "System"

    def get_related_object(self, obj):
        try:
            return str(obj.content_object)
        except Exception:
            return ""

    def get_link(self, obj):
        """
        Frontend expects something like:
        /projects/1
        /tasks/5
        """
        try:
            model = obj.content_type.model
            return f"/{model}s/{obj.object_id}"
        except Exception:
            return "#"
