from django.db.models.signals import post_save
from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from projects.models import Project
from chat.models import ChatRoom



@receiver(post_save, sender=Project)
def create_chat_room(sender, instance, created, **kwargs):
    if created:
        ChatRoom.objects.get_or_create(project=instance)