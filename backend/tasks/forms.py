# tasks/forms.py
from django import forms
from django.contrib.auth import get_user_model
from .models import Task, Comment

User = get_user_model()

class TaskForm(forms.ModelForm):
    # optional: make assignees checkbox list (multiple)
    assignees = forms.ModelMultipleChoiceField(
        queryset=User.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Assignees (multiple)"
    )

    class Meta:
        model = Task
        fields = [
            "project",
            "title",
            "description",
            "priority",
            "status",
            "assigned_to",  # primary owner (single)
            "assignees",    # multiple members
            "due_date",
            "attachment",
        ]
        widgets = {
            "project": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "assigned_to": forms.Select(attrs={"class": "form-select"}),
            "due_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "attachment": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
        }
