from django.db.models.signals import post_save
from django.dispatch import receiver

from projects.models import Project
from .models import ChatRoom


@receiver(post_save, sender=Project)
def create_chat_room(sender, instance, created, **kwargs):
    """
    ✅ When a project is created, create its chat room
    ❌ Do not create duplicates
    🧠 ChatRoom does NOT manage members
       Members always come from Project.members
    """

    # One project = one chat room
    ChatRoom.objects.get_or_create(project=instance)
