from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import ChatRoom, Message
from .serializers import MessageSerializer
from .utils import extract_mentions
from notifications.models import Notification


class ChatMessageView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        """
        Chat history (universal chat)
        """
        room = ChatRoom.objects.get(project_id=project_id)

        messages = room.messages.select_related("sender").order_by("created_at")
        serializer = MessageSerializer(messages, many=True)
        return Response(serializer.data)

    def post(self, request, project_id):
        """
        Send message (any logged-in user)
        """
        room = ChatRoom.objects.get(project_id=project_id)

        content = request.data.get("content")
        if not content:
            return Response(
                {"detail": "Message content is required"},
                status=400
            )

        message = Message.objects.create(
            room=room,
            sender=request.user,
            content=content
        )

        # @mention notification
        mentioned_users = extract_mentions(content)
        for user in mentioned_users:
            if user != request.user:
                Notification.objects.create(
                    recipient=user,
                    actor=request.user,
                    verb="mentioned you in chat",
                    target=message
                )

        serializer = MessageSerializer(message)
        return Response(serializer.data, status=201)
