from rest_framework.permissions import BasePermission

class CanChatWithUser(BasePermission):
    """
    Check whether request.user can chat with target user
    """

    def has_permission(self, request, view):
        target_id = request.data.get("user_id") or request.query_params.get("user_id")
        if not target_id:
            return False

        from users.models import User
        from projects.models import Project

        try:
            target = User.objects.get(id=target_id)
        except User.DoesNotExist:
            return False

        user = request.user

        # Admin can chat with anyone
        if user.is_admin:
            return True

        # PM rules
        if user.is_pm:
            # PM can chat with admin
            if target.is_admin:
                return True

            # PM can chat with members of his projects
            return Project.objects.filter(manager=user, members=target).exists()

        # Member / Developer rules
        # Can chat with admin
        if target.is_admin:
            return True

        # Can chat with PM of their project
        pm_exists = Project.objects.filter(
            manager=target, members=user
        ).exists()
        if pm_exists:
            return True

        # Can chat with other members in same project
        same_project = Project.objects.filter(
            members=user
        ).filter(
            members=target
        ).exists()

        return same_project
