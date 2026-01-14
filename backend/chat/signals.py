from django.db.models.signals import post_save, m2m_changed
from django.dispatch import receiver

from projects.models import Project
from .models import ChatRoom


@receiver(post_save, sender=Project)
def create_chat_room(sender, instance, created, **kwargs):
    """
    ✅ Project create হলে chat room তৈরি করবে
    ❌ Duplicate chat room তৈরি করবে না
    """

    # 🔒 SAFE WAY: get_or_create
    room, _ = ChatRoom.objects.get_or_create(project=instance)

    # 🔁 Project create হওয়ার সময় members থাকলে sync করবো
    if instance.members.exists():
        room.members.set(instance.members.all())


@receiver(m2m_changed, sender=Project.members.through)
def sync_members(sender, instance, action, **kwargs):
    """
    Project members change হলে:
    - chat room members auto sync হবে
    """

    if action in ["post_add", "post_remove", "post_clear"]:
        # Project এর chat room আছে কিনা check
        if hasattr(instance, "chat_room"):
            instance.chat_room.members.set(instance.members.all())
