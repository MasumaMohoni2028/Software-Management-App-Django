import csv
from rest_framework import viewsets, permissions
from rest_framework import status
from .models import Project
from .serializers import ProjectSerializer
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView
from django.http import HttpResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from users.serializers import UserSimpleSerializer
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .permissions import ProjectPermission
from django.db import models   # ✅ REQUIRED for Q()


# ===================== API Permission =====================

class IsAdminOrPM(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return (
            user.is_authenticated and
            (user.is_admin or user.is_pm)
        )


# ===================== API ViewSet =====================
#class ProjectViewSet(ModelViewSet):
 #   permission_classes = [IsAuthenticated, ProjectPermission]

  #  def get_queryset(self):
   #     user = self.request.user

    #    # Admin → সব project দেখতে পাবে
     #   if user.role == "Admin":
      #      return Project.objects.all().order_by("-created_at")

        # ProjectManager → নিজের project
       # if user.role == "ProjectManager":
        #    return Project.objects.filter(created_by=user).order_by("-created_at")

        # Member/Developer → যেগুলোতে member
        #return Project.objects.filter(members=user).order_by("-created_at")

class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.prefetch_related("members") \
        .select_related("created_by") \
        .order_by("-created_at")
    serializer_class = ProjectSerializer

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy", "change_status"]:
            return [IsAdminOrPM()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()

        if user.is_staff or user.is_superuser:
            return qs

    # PM sees own projects + member projects
        return qs.filter(
            models.Q(created_by=user) | models.Q(members=user)
        ).distinct()

    @action(detail=True, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def members(self, request, pk=None):
        project = self.get_object()

        user = request.user
        if not (user.is_staff or user.is_superuser or project.members.filter(id=user.id).exists()):
            return Response(
                {"error": "You do not have permission to view this project"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = UserSimpleSerializer(project.members.all(), many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["patch"], permission_classes=[IsAuthenticated])
    def change_status(self, request, pk=None):
        """
        PATCH /api/projects/{id}/change_status/
        Body:
        {
            "status": "approved" | "rejected",
            "reason": "optional rejection reason"
        }
        """

        project = self.get_object()

        # Only admin can change status
        if not (request.user.is_staff or request.user.is_superuser):
            return Response(
            {"error": "Only admin can change project status"},
            status=status.HTTP_403_FORBIDDEN
            )

        new_status = request.data.get("status")
        reason = request.data.get("reason", "").strip()

        if new_status not in ["approved", "rejected"]:
            return Response(
                {"error": "Invalid status. Use 'approved' or 'rejected'."},
                status=status.HTTP_400_BAD_REQUEST
            )

        project.status = new_status

        # Save rejection reason only when rejected
        if new_status == "rejected":
            if not reason:
                return Response(
                    {"error": "Rejection reason is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            project.rejection_reason = reason
        else:
            # Clear reason if approved
            project.rejection_reason = ""

        project.save()

        return Response(
            {
                "message": f"Project {new_status} successfully",
                "project_id": project.id,
                "new_status": project.status,
                "rejection_reason": project.rejection_reason,
            },
            status=status.HTTP_200_OK
        )
    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def all(self, request):
        """
        Return all projects without pagination (used for dropdowns)
        """
        qs = self.get_queryset()
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)
    
        # 🔁 Project resubmission (Only Project Manager / creator)
    @action(detail=True, methods=["patch"], permission_classes=[IsAuthenticated])
    def resubmit(self, request, pk=None):
        project = self.get_object()
        user = request.user

    # Allow PM (creator) OR any project member
        is_pm_creator = (project.created_by == user and user.is_pm)
        is_member = project.members.filter(id=user.id).exists()

        if not (is_pm_creator or is_member):
            return Response(
                {"error": "Only the project manager or project members can resubmit this project"},
                status=status.HTTP_403_FORBIDDEN
        )

    # Only rejected projects can be resubmitted
        if project.status != "rejected":
            return Response(
                {"error": "Only rejected projects can be resubmitted"},
                status=status.HTTP_400_BAD_REQUEST
        )

    # Reset state → goes back to Admin
        project.status = "pending"
        project.rejection_reason = ""
        project.save()

        return Response(
            {
                "message": "Project resubmitted successfully",
                "project_id": project.id,
                "new_status": project.status
            },
            status=status.HTTP_200_OK
        )



# ===================== UI Create View =====================

class ProjectCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Project
    fields = ["title", "description", "start_date", "end_date", "members"]
    template_name = "ui/project_form.html"
    success_url = reverse_lazy("project_list")

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_admin or user.is_pm)


# ===================== CSV Export =====================

@login_required
def project_export_csv(request):
    user = request.user

    if not (user.is_admin or user.is_pm):
        return HttpResponseForbidden("Only admins or project managers can export.")

    if user.is_admin:
        qs = Project.objects.prefetch_related("members")
    else:
        qs = Project.objects.filter(members=user).prefetch_related("members")




class ProjectMembersAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        try:
            project = Project.objects.get(id=project_id)
        except Project.DoesNotExist:
            return Response({"detail": "Project not found"}, status=404)

        user = request.user
        if not (user.is_staff or user.is_superuser or project.members.filter(id=user.id).exists()):
            return Response(
                {"error": "You do not have permission to view this project"},
                status=403
            )

        members = project.members.all()
        serializer = UserSimpleSerializer(members, many=True)
        return Response(serializer.data)

    
    
