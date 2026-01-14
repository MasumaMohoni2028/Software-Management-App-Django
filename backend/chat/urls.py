from django.urls import path
from .views import ChatMessageView

urlpatterns = [
    path(
        "projects/<int:project_id>/messages/",
        ChatMessageView.as_view()
    ),
]
