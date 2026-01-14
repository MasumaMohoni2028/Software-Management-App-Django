# backend/projects/urls.py
from django.urls import path
from .views import ProjectCreateView, ProjectMembersAPIView
from . import views

urlpatterns = [
    path('create/', ProjectCreateView.as_view(), name='project_create'),
    path("export/csv/", views.project_export_csv, name="project_export_csv"),
    path("<int:project_id>/members/", ProjectMembersAPIView.as_view()),
    # optionally include list/detail if you want UI routes here:
    # path('', views.ProjectListView.as_view(), name='project_list'),
    # path('<int:pk>/', views.ProjectDetailView.as_view(), name='project_detail'),
]
