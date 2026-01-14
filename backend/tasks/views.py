from rest_framework import viewsets, filters,permissions
from .models import Task
from .serializers import TaskSerializer
from django_filters.rest_framework import DjangoFilterBackend
from django.db import models
from rest_framework.permissions import IsAuthenticated
#from users.permissions import IsAdminOrPM, IsTaskAssigneeOrReadOnly
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import CreateView
from django.urls import reverse_lazy
from django.db.models import Q  # ✅ REQUIRED
from .permissions import CanUpdateTask


class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.select_related("project", "assigned_to", "created_by").all()
    serializer_class = TaskSerializer
    #permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["priority", "status", "due_date", "assigned_to", "project"]
    search_fields = ["title", "description"]
    ordering_fields = ["due_date", "created_at", "priority"]

    #def get_queryset(self):
        #user = self.request.user
        #if user.is_admin:
            #qs = Task.objects.all()
        #elif user.is_pm:
         #   qs = Task.objects.filter(project__members=user).distinct()
        #else:
         #   qs = Task.objects.filter(
          #      Q(assigned_to=user) | Q(project__members=user)
           # ).distinct()

        #return qs
    #
    def get_permissions(self):
        if self.action in ["update", "partial_update"]:
            return [IsAuthenticated(), CanUpdateTask()]
        return [IsAuthenticated()]
    #
    def get_queryset(self):
        user = self.request.user

        if user.is_admin:
            return Task.objects.all()

        if user.is_pm:
            return Task.objects.filter(project__members=user).distinct()

        return Task.objects.filter(
            Q(assigned_to=user) | Q(project__members=user)
        ).distinct()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        # actor কে signal এ পাস করার জন্য instance._actor সেট করি
        instance = self.get_object()
        instance._actor = self.request.user  # signal থেকে পড়বে
        serializer.save()

class TaskCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Task
    fields = ['project', 'title', 'description', 'priority', 'status', 'due_date', 'assigned_to']
    template_name = "ui/task_form.html"
    success_url = reverse_lazy('project_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)

    def test_func(self):
        # PMs and Admins can create tasks; members could be limited if desired
        user = self.request.user
        return user.is_authenticated and (user.is_admin or user.is_pm)