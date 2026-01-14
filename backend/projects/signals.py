from django.db.models.signals import post_save
from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from projects.models import Project
from chat.models import ChatRoom



@receiver(m2m_changed, sender=Project.members.through)
def sync_chat_members(sender, instance, action, **kwargs):
    """
    Project members change হলে
    chat room members auto update হবে
    """
    if action in ["post_add", "post_remove", "post_clear"]:
        if hasattr(instance, "chat_room"):
            instance.chat_room.members.set(instance.members.all())

@receiver(post_save, sender=Project)
def create_chat_room(sender, instance, created, **kwargs):
    if created:
        room = ChatRoom.objects.create(project=instance)
        room.members.set(instance.members.all())
