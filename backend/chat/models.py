from django.db import models
from django.conf import settings
from projects.models import Project

User = settings.AUTH_USER_MODEL


class ChatRoom(models.Model):
    """
    প্রতিটা Project এর জন্য একটাই chat room
    """
    project = models.OneToOneField(
        Project,
        on_delete=models.CASCADE,
        related_name="chat_room"
    )
    #members = models.ManyToManyField(User)
    #created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
       return f"Chat for {self.project.title}"


class Message(models.Model):
    """
    Chat এর message
    """
    room = models.ForeignKey(
        ChatRoom,
        on_delete=models.CASCADE,
        related_name="messages"
    )
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender}: {self.content[:30]}"


