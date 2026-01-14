# ui/views.py
import csv
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.encoding import smart_str

from projects.models import Project
from tasks.models import Task, Comment

# forms (আপনি যদি project/forms বা tasks/forms আলাদা করে রাখেন, import করে নেবেন)
from projects.forms import ProjectForm
from tasks.forms import TaskForm
from tasks.forms import CommentForm  # ensure this exists in tasks/forms.py

# helper to safely check role flags (handles both method or boolean attribute)
def is_admin_user(user):
    val = getattr(user, "is_admin", False)
    # if callable (old method style) call it, else treat as bool
    return val() if callable(val) else bool(val)

def is_pm_user(user):
    val = getattr(user, "is_pm", False)
    return val() if callable(val) else bool(val)


@login_required
def dashboard(request):
    user = request.user
    is_admin = is_admin_user(user)
    is_pm = is_pm_user(user)

    # === role-based queryset ===
    if is_admin:
        projects = Project.objects.all().prefetch_related("members").select_related("created_by")
        tasks = Task.objects.all().select_related("project", "assigned_to")
    elif is_pm:
        projects = (Project.objects.filter(members=user).prefetch_related("members").select_related("created_by").distinct())
        tasks = (Task.objects.filter(project__members=user).select_related("project", "assigned_to").distinct())
    else:
        projects = (Project.objects.filter(members=user).prefetch_related("members").select_related("created_by").distinct())
        tasks = (Task.objects.filter(Q(assigned_to=user) | Q(project__members=user)).select_related("project", "assigned_to").distinct())

    total_tasks = tasks.count()
    completed = tasks.filter(status=Task.STATUS_DONE).count()

    context = {
        "projects": projects,
        "tasks": tasks,
        "total_tasks": total_tasks,
        "completed": completed,
        # handy flags for templates (so templates aren't forced to use parentheses)
        "is_admin": is_admin,
        "is_pm": is_pm,
    }

    # admin extra
    if is_admin:
        User = get_user_model()
        context["users_count"] = User.objects.count()

    # member extra
    if not is_admin and not is_pm:
        assigned_tasks = (Task.objects.filter(assigned_to=user).select_related("project").distinct())
        context["assigned_tasks"] = assigned_tasks
        context["completed"] = assigned_tasks.filter(status=Task.STATUS_DONE).count()

    return render(request, "ui/dashboard.html", context)


@login_required
def project_list(request):
    user = request.user
    is_admin = is_admin_user(user)

    q = request.GET.get("q", "").strip()
    qs = Project.objects.prefetch_related("members").select_related("created_by")
    if not is_admin:
        qs = qs.filter(members=user).distinct()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
    return render(request, "ui/project_list.html", {"projects": qs, "q": q, "is_admin": is_admin})


@login_required
def project_detail(request, pk):
    user = request.user
    is_admin = is_admin_user(user)

    project_qs = Project.objects.prefetch_related("members").select_related("created_by")
    project = get_object_or_404(project_qs, pk=pk)

    # Access control
    if not (is_admin or project.members.filter(id=user.id).exists()):
        return HttpResponseForbidden("You do not have access to this project.")

    tasks = Task.objects.filter(project=project).select_related("assigned_to", "project").distinct()
    total_tasks = tasks.count()
    completed = tasks.filter(status=Task.STATUS_DONE).count()

    return render(request, "ui/project_detail.html", {
        "project": project,
        "tasks": tasks,
        "total_tasks": total_tasks,
        "completed": completed,
        "is_admin": is_admin,
        "is_pm": is_pm_user(user),
    })


# CRUD for projects (Admin + PM)
@login_required
def project_create(request):
    user = request.user
    if not (is_admin_user(user) or is_pm_user(user)):
        return HttpResponseForbidden("Only admins or project managers can create projects.")
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.created_by = user
            project.save()
            form.save_m2m()
            messages.success(request, "Project created successfully.")
            return redirect("project_detail", pk=project.pk)
    else:
        form = ProjectForm()
    return render(request, "ui/project_form.html", {"form": form, "project": None})


@login_required
def project_update(request, pk):
    user = request.user
    project = get_object_or_404(Project, pk=pk)
    if not (is_admin_user(user) or is_pm_user(user)):
        return HttpResponseForbidden("Only admins or project managers can edit.")
    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, "Project updated.")
            return redirect("project_detail", pk=project.pk)
    else:
        form = ProjectForm(instance=project)
    return render(request, "ui/project_form.html", {"form": form, "project": project})


@login_required
def project_delete(request, pk):
    user = request.user
    project = get_object_or_404(Project, pk=pk)
    if not (is_admin_user(user) or is_pm_user(user)):
        return HttpResponseForbidden("Only admins or project managers can delete.")
    if request.method == "POST":
        project.delete()
        messages.success(request, "Project deleted.")
        return redirect("project_list")
    return render(request, "ui/project_confirm_delete.html", {"project": project})


# task CRUD + detail + download attachment
@login_required
def task_create(request):
    user = request.user
    if not (is_admin_user(user) or is_pm_user(user)):
        return HttpResponseForbidden("Only admins or project managers can create tasks.")
    if request.method == "POST":
        form = TaskForm(request.POST, request.FILES)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = user
            task.save()
            # save many-to-many (assignees)
            form.save_m2m()
            messages.success(request, "Task created.")
            return redirect("project_detail", pk=task.project.pk)
    else:
        form = TaskForm()
    return render(request, "ui/task_form.html", {"form": form, "task": None})


@login_required
def task_update(request, pk):
    user = request.user
    task = get_object_or_404(Task, pk=pk)
    if not (is_admin_user(user) or is_pm_user(user) or (task.assigned_to_id and task.assigned_to_id == user.id)):
        return HttpResponseForbidden("You cannot edit this task.")
    if request.method == "POST":
        form = TaskForm(request.POST, request.FILES, instance=task)
        if form.is_valid():
            form.save()
            messages.success(request, "Task updated.")
            return redirect("project_detail", pk=task.project.pk)
    else:
        form = TaskForm(instance=task)
    return render(request, "ui/task_form.html", {"form": form, "task": task})


@login_required
def task_delete(request, pk):
    user = request.user
    task = get_object_or_404(Task, pk=pk)
    if not (is_admin_user(user) or is_pm_user(user)):
        return HttpResponseForbidden("Only admins or project managers can delete tasks.")
    if request.method == "POST":
        project_pk = task.project.pk
        task.delete()
        messages.success(request, "Task deleted.")
        return redirect("project_detail", pk=project_pk)
    return render(request, "ui/task_confirm_delete.html", {"task": task})


@login_required
def task_attachment_download(request, pk):
    task = get_object_or_404(Task, pk=pk)
    user = request.user
    # same access logic
    if not (is_admin_user(user) or task.project.members.filter(id=user.id).exists() or task.assigned_to_id == user.id):
        return HttpResponseForbidden("Access denied.")
    if not task.attachment:
        return HttpResponse("No attachment.", status=404)
    fh = task.attachment.open("rb")
    response = HttpResponse(fh.read(), content_type="application/octet-stream")
    response["Content-Disposition"] = f'attachment; filename="{smart_str(task.attachment.name.split("/")[-1])}"'
    return response


@login_required
def task_detail(request, pk):
    user = request.user
    is_admin = is_admin_user(user)
    task = get_object_or_404(Task.objects.select_related("project", "assigned_to"), pk=pk)

    # access
    if not (is_admin or task.project.members.filter(id=user.id).exists() or task.assigned_to_id == user.id):
        return HttpResponseForbidden("You cannot view this task.")

    # comment handling (POST)
    if request.method == "POST":
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.task = task
            comment.author = user
            comment.save()
            messages.success(request, "Comment added.")
            return redirect("task_detail", pk=task.pk)
    else:
        form = CommentForm()

    comments = task.comments.select_related("author").all()
    return render(request, "ui/task_detail.html", {"task": task, "comments": comments, "form": form, "is_admin": is_admin})
    

# CSV export
@login_required
def project_export_csv(request):
    user = request.user
    if not (is_admin_user(user) or is_pm_user(user)):
        return HttpResponseForbidden("Only admins or project managers can export.")
    qs = Project.objects.all().prefetch_related("members") if is_admin_user(user) else Project.objects.filter(members=user).prefetch_related("members")
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="projects.csv"'
    writer = csv.writer(response)
    writer.writerow(["ID", "Title", "Description", "Start", "End", "Members"])
    for p in qs:
        members = ", ".join(m.username for m in p.members.all())
        writer.writerow([p.id, p.title, p.description, p.start_date, p.end_date, members])
    return response
