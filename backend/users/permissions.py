from rest_framework import permissions

class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin())

class IsAdminOrPM(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (request.user.is_admin() or request.user.is_pm()))

class IsTaskAssigneeOrReadOnly(permissions.BasePermission):
    """
    Allow safe methods to any authenticated user (if they can view),
    but for write operations allow only admin, pm, or the assigned user.
    """
    def has_object_permission(self, request, view, obj):
        # SAFE methods
        if request.method in permissions.SAFE_METHODS:
            # Allow if admin or member of project or assigned
            if request.user.is_admin():
                return True
            return request.user in obj.project.members.all() or request.user == obj.assigned_to
        # write
        return request.user.is_admin() or request.user.is_pm() or request.user == obj.assigned_to
