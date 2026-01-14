from django.dispatch import receiver
from django.db.models.signals import post_save,pre_save
from tasks.models import Task
from .models import Notification
from django.contrib.contenttypes.models import ContentType
from projects.models import Project
from django.core.mail import send_mail
from django.conf import settings

@receiver(post_save, sender=Task)
def task_notifications(sender, instance: Task, created, **kwargs):
    actor = getattr(instance, "_actor", instance.created_by)
    ct = ContentType.objects.get_for_model(instance)

    # 1) নতুন task assign হলে assignee-কে জানাই + ইমেইল
    if created and instance.assigned_to:
        Notification.objects.create(
            actor=actor,
            recipient=instance.assigned_to,
            verb=f"Task assigned: {instance.title}",
            content_type=ct,
            object_id=instance.id,
        )

        # email (simple example)
        if instance.assigned_to.email:
            send_mail(
                subject=f"[Task Assigned] {instance.title}",
                message=f"You have been assigned to task '{instance.title}' in project '{instance.project.title}'.",
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
                recipient_list=[instance.assigned_to.email],
                fail_silently=True,
            )

    # 2) status change হলে PM / Admin / assignee-দের notify + optional email
    old_status = getattr(instance, "_old_status", None)
    if not created and old_status and old_status != instance.status:
        # PM + Admin users in the project
        pms = instance.project.members.filter(role="pm")
        admins = instance.project.members.filter(role="admin")
        recipients = (pms | admins).distinct()

        for u in recipients:
            Notification.objects.create(
                actor=actor,
                recipient=u,
                verb=f"Task status changed ({old_status} → {instance.status}): {instance.title}",
                content_type=ct,
                object_id=instance.id,
            )

        # optional: email to assignee
        if instance.assigned_to and instance.assigned_to.email:
            send_mail(
                subject=f"[Task Status Updated] {instance.title}",
                message=f"Status changed from {old_status} to {instance.status}.",
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
                recipient_list=[instance.assigned_to.email],
                fail_silently=True,
            )

    # 3) যদি DONE হয়, PM-দের আলাদা completion notification
    if instance.status == Task.STATUS_DONE:
        pms = instance.project.members.filter(role="pm")
        for pm in pms.distinct():
            Notification.objects.create(
                actor=actor,
                recipient=pm,
                verb=f"Task completed: {instance.title}",
                content_type=ct,
                object_id=instance.id,
            )

@receiver(post_save, sender=Project)
def project_notifications(sender, instance: Project, created, **kwargs):
    actor = instance.created_by
    ct = ContentType.objects.get_for_model(instance)

    if created:
        verb = f"New project: {instance.title}"
    else:
        verb = f"Project updated: {instance.title}"

    for member in instance.members.all():
        Notification.objects.create(
            actor=actor,
            recipient=member,
            verb=verb,
            content_type=ct,
            object_id=instance.id,
        )

@receiver(pre_save, sender=Task)
def store_old_status(sender, instance, **kwargs):
    if instance.pk:
        try:
            old = Task.objects.get(pk=instance.pk)
            instance._old_status = old.status
        except Task.DoesNotExist:
            instance._old_status = None
    else:
        instance._old_status = None

