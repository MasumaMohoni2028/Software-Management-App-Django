from rest_framework.permissions import BasePermission

class ProjectPermission(BasePermission):
    """
    Admin → সব পারবে
    ProjectManager → শুধু নিজের তৈরি project
    Member/Developer → read-only
    """

    def has_object_permission(self, request, view, obj):
        user = request.user

        # ✅ Admin can do anything
        if user.role == "Admin":
            return True

        # ✅ ProjectManager can edit only own projects
        if user.role == "ProjectManager":
            return obj.created_by == user

        # ❌ Member / Developer: read-only
        return request.method in ["GET", "HEAD", "OPTIONS"]
