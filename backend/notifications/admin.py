from django.contrib import admin
from .models import Notification
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("verb","recipient","actor","is_read","created_at")
    list_filter = ("is_read",)
