from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from projects.models import Project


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
        room, _ = ChatRoom.objects.get_or_create(project_id=project_id)
        project = room.project

        if not self.has_chat_access(request.user, project):
               return Response(
                    {"detail": "You do not have access to this chat room."},
                    status=403
                )



        messages = room.messages.select_related("sender").order_by("created_at")
        serializer = MessageSerializer(messages, many=True)
        return Response(serializer.data)

    def post(self, request, project_id):
        """
        Send message (any logged-in user)
        """
        room, _ = ChatRoom.objects.get_or_create(project_id=project_id)
        project = room.project

        if not self.has_chat_access(request.user, project):
            return Response({"detail": "You do not have access"}, status=403)

        content = request.data.get("content")
        if not content or not content.strip():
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
    

    def has_chat_access(self, user, project):
        """
    Chat access rules:
    - Admin: access all project chats
    - Project creator (PM): access their own project chat
    - Members: access projects they belong to
    """

    # Admin
        if user.is_admin or user.is_superuser:
            return True

    # Project creator (PM)
        if project.created_by == user:
            return True

    # Project members
        if project.members.filter(id=user.id).exists():
            return True

        return False
