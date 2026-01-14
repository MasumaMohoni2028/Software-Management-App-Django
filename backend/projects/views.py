import csv
from rest_framework import viewsets, permissions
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
from rest_framework.permissions import IsAuthenticated
from .permissions import ProjectPermission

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
    serializer_class = ProjectSerializer
    queryset = Project.objects.prefetch_related("members").select_related("created_by")

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [IsAdminOrPM()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()

        if user.is_admin:
            return qs

        return qs.filter(members=user)
    @action(detail=True, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def members(self, request, pk=None):
        project = self.get_object()
        members = project.members.all()
        serializer = UserSimpleSerializer(project.members.all(), many=True)
        return Response(serializer.data)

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
        return HttpResponseForbidden(
            "Only admins or project managers can export."
        )

    qs = Project.objects.prefetch_related("members")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="projects.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "ID",
        "Title",
        "Description",
        "Start Date",
        "End Date",
        "Members"
    ])

    for p in qs:
        members = ", ".join(m.username for m in p.members.all())
        writer.writerow([
            p.id,
            p.title,
            p.description,
            p.start_date,
            p.end_date,
            members
        ])

    return response



class ProjectMembersAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        try:
            project = Project.objects.get(id=project_id)
        except Project.DoesNotExist:
            return Response({"detail": "Project not found"}, status=404)

        members = project.members.all()
        serializer = UserSimpleSerializer(members, many=True)
        return Response(serializer.data)