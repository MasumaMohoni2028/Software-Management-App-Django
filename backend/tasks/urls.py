# backend/tasks/urls.py
from django.urls import path
from .views import TaskCreateView

urlpatterns = [
    path('create/', TaskCreateView.as_view(), name='task_create'),
    # other UI task urls if needed
]
