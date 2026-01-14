# tasks/signals.py
from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from .models import Task


@receiver(pre_save, sender=Task)
def remember_old_status_and_assignee(sender, instance, **kwargs):
    """
    update এর আগে পুরানো status ও assigned_to ধরে রাখছি,
    যাতে post_save এ তুলনা করতে পারি।
    """
    if not instance.pk:
        instance._old_status = None
        instance._old_assigned_to_id = None
        return

    try:
        old = Task.objects.get(pk=instance.pk)
        instance._old_status = old.status
        instance._old_assigned_to_id = old.assigned_to_id
    except Task.DoesNotExist:
        instance._old_status = None
        instance._old_assigned_to_id = None


@receiver(post_save, sender=Task)
def task_email_notifications(sender, instance, created, **kwargs):
    """
    ১) নতুন task assign হলে ইমেইল
    ২) status change হলে ইমেইল
    """

    # helper: ইমেইল পাঠানোর ফাংশন
    def _send(to_user, subject, body):
        if not to_user or not to_user.email:
            return
        send_mail(
            subject=subject,
            message=body,
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@example.com"),
            recipient_list=[to_user.email],
            fail_silently=True,
        )

    # ১) নতুন task তৈরি হলে
    if created:
        if instance.assigned_to:
            subject = f"[PM] New task assigned: {instance.title}"
            body = (
                f"Hi {instance.assigned_to.username},\n\n"
                f"You have been assigned a new task in project '{instance.project.title}':\n"
                f"- Title: {instance.title}\n"
                f"- Status: {instance.get_status_display()}\n"
                f"- Due: {instance.due_date or 'No due date'}\n\n"
                f"Please log in to the system to see details."
            )
            _send(instance.assigned_to, subject, body)
        return

    # ২) update case – status change বা নতুন assignee
    old_status = getattr(instance, "_old_status", None)
    old_assign_id = getattr(instance, "_old_assigned_to_id", None)

    # status পরিবর্তিত হলে, assigned_to থাকলে তাকে ইমেইল দেই
    if old_status and old_status != instance.status and instance.assigned_to:
        subject = f"[PM] Task status changed: {instance.title}"
        body = (
            f"Hi {instance.assigned_to.username},\n\n"
            f"The status of task '{instance.title}' in project '{instance.project.title}' "
            f"changed from '{old_status}' to '{instance.status}'.\n\n"
            f"Please check the system for more details."
        )
        _send(instance.assigned_to, subject, body)

    # assignee পরিবর্তিত হলে – নতুন assignee কে ইমেইল
    if old_assign_id != instance.assigned_to_id and instance.assigned_to:
        subject = f"[PM] You have been assigned to task: {instance.title}"
        body = (
            f"Hi {instance.assigned_to.username},\n\n"
            f"You have been assigned to task '{instance.title}' in project '{instance.project.title}'.\n\n"
            f"Please check the system for details."
        )
        _send(instance.assigned_to, subject, body)
