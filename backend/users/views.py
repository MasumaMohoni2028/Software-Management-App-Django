from django.contrib.auth.views import LoginView, LogoutView
from django.views.generic import CreateView
from django.contrib.auth import get_user_model
from django.urls import reverse_lazy
from rest_framework import generics, permissions
from .serializers import UserSimpleSerializer
from .models import User
from .forms import CustomUserCreationForm
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .serializers import RegisterSerializer
from rest_framework import status
from projects.models import Project
from tasks.models import Task
from .serializers import TeamMemberSerializer
from rest_framework.parsers import MultiPartParser, FormParser
from django.contrib.auth.password_validation import validate_password
from rest_framework.exceptions import ValidationError



User = get_user_model()

class CustomLoginView(LoginView):
    template_name = "auth/login.html"

class CustomLogoutView(LogoutView):
    next_page = reverse_lazy("login")

class RegisterTemplateView(CreateView):
    form_class = CustomUserCreationForm
    template_name = "auth/register.html"
    success_url = reverse_lazy("login")

# API endpoints for list/search users
from rest_framework import filters
from django_filters.rest_framework import DjangoFilterBackend

class UserListAPI(generics.ListAPIView):
    queryset = User.objects.all()
    serializer_class = UserSimpleSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['username','email','id']
    search_fields = ['username','email']

    def get_serializer_context(self):
        return {"request": self.request}

class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role
        })

class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    parser_classes = [MultiPartParser, FormParser]
    def post(self, request):
        data = request.data

        email = data.get("email")
        password = data.get("password")
        role_input = data.get("role", "").lower()
        full_name = data.get("full_name", "")

        profile_image = request.FILES.get("profile_image")
        if not email or not password:
            return Response(
                {"error": "Email and password are required"},
                status=400
            )

        if User.objects.filter(username=email).exists():
            return Response(
                {"error": "User already exists"},
                status=400
            )

        ROLE_MAP = {
            "admin": User.ROLE_ADMIN,
            "project_manager": User.ROLE_PM,
            "developer": User.ROLE_MEMBER,
        }

        role = ROLE_MAP.get(role_input, User.ROLE_MEMBER)

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            role=role
        )

        if full_name:
            user.first_name = full_name
            user.save()


        if profile_image:
            user.profile_image = profile_image
            user.save()    
        return Response(
            {
                "message": "User registered successfully",
                "role": user.role
            },
            status=201
        )
    


class TeammatesAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # user যেসব project–এ member
        projects = Project.objects.filter(members=user)

        # ঐ project গুলোর সব users
        teammates = User.objects.filter(
            projects__in=projects
        ).exclude(id=user.id).distinct()

        serializer = UserSimpleSerializer(teammates, many=True)
        return Response(serializer.data)
    
class MyTeammatesAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Logged in user এর project গুলো থেকে teammates আনবে
        """

        # 1️⃣ user যেসব project-এ আছে
        projects = Project.objects.filter(members=request.user)

        # 2️⃣ ঐ project-গুলোর সব member
        teammates = User.objects.filter(
            projects__in=projects
        ).exclude(id=request.user.id).distinct()

        serializer = TeamMemberSerializer(
            teammates,
            many=True,
            context={"request": request}
        )

        return Response(serializer.data)
    
class UserSettingsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return current user profile"""
        user = request.user
        return Response({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "profile_image": user.profile_image.url if user.profile_image else None
        })

    def patch(self, request):
        """Update email, name, avatar"""
        user = request.user

        email = request.data.get("email")
        first_name = request.data.get("first_name")
        last_name = request.data.get("last_name")
        profile_image = request.FILES.get("profile_image")
        if email:
            user.email = email
        if first_name is not None:
            user.first_name = first_name
        if last_name is not None:
            user.last_name = last_name
        if profile_image:
            user.profile_image = profile_image

        user.save()
        return Response({"message": "Profile updated successfully"})

class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")

        if not user.check_password(old_password):
            return Response({"error": "Old password is incorrect"}, status=400)

        try:
            validate_password(new_password, user)
        except ValidationError as e:
            return Response({"error": e.messages}, status=400)

        user.set_password(new_password)
        user.save()
        return Response({"message": "Password changed successfully"})

class UserSummaryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        projects = Project.objects.filter(members=user)
        completed_tasks = Task.objects.filter(assigned_to=user, status="done")

        return Response({
            "projects_count": projects.count(),
            "projects": [{"id": p.id, "title": p.title} for p in projects],
            "completed_tasks": completed_tasks.count(),
            "tasks": [{"id": t.id, "title": t.title} for t in completed_tasks[:5]]
        })


    



