from rest_framework.permissions import BasePermission

class CanUpdateTask(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user

        if not user.is_authenticated:
            return False

        # Admin
        if user.is_admin or user.is_superuser:
            return True

        # Project manager
        if user.is_pm and obj.project.members.filter(id=user.id).exists():
            return True

        # Assigned user
        if obj.assigned_to == user:
            return True

        return False
