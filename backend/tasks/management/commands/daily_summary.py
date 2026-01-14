# tasks/management/commands/daily_summary.py

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.core.mail import send_mail
from django.contrib.auth import get_user_model
from tasks.models import Task


class Command(BaseCommand):
    help = "Send daily summary emails to project managers"

    def handle(self, *args, **options):
        today = timezone.now().date()
        User = get_user_model()

        # যাদের role = pm শুধু তারা summary পাবে
        pms = User.objects.filter(role="pm")

        for pm in pms:
            # আজ যেসব task due আছে
            tasks_today = Task.objects.filter(
                project__members=pm,
                due_date=today,
            ).distinct()

            if not tasks_today.exists():
                continue

            # Email body তৈরি
            lines = ["Today's tasks due:\n"]
            for t in tasks_today:
              lines.append(f"- {t.title} (Project: {t.project.title})")

            # Email পাঠানো
            if pm.email:
                send_mail(
                    subject="[Daily Summary] Tasks due today",
                    message="\n".join(lines),
                    from_email=None,     # settings.DEFAULT_FROM_EMAIL automatically used
                    recipient_list=[pm.email],
                    fail_silently=True,
                )
