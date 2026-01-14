from django.contrib import admin
from django.urls import path, include

from rest_framework import routers
from rest_framework.permissions import AllowAny

from drf_yasg.views import get_schema_view
from drf_yasg import openapi

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from django.conf import settings
from django.conf.urls.static import static
from projects.views import ProjectViewSet
from tasks.views import TaskViewSet
from notifications.views import NotificationViewSet
from ui import views


router = routers.DefaultRouter()
router.register(r'projects', ProjectViewSet, basename='project')
router.register(r'tasks', TaskViewSet, basename='task')
router.register(r'notifications', NotificationViewSet, basename='notification')


schema_view = get_schema_view(
    openapi.Info(
        title="PM API",
        default_version="v1",
    ),
    public=True,
    permission_classes=(AllowAny,),
)


urlpatterns = [
    path("", include("ui.urls")),
    path("api/chat/", include("chat.urls")),

    path("admin/", admin.site.urls),
    #path("accounts/", include("django.contrib.auth.urls")),

    # DRF Router APIs
    path("api/", include(router.urls)),

    # Schema / Swagger
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/schema/swagger/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="schema-swagger-ui",
    ),

    # UI routes
    path("", views.dashboard, name="dashboard"),
    path("projects/", views.project_list, name="project_list"),
    path("projects/<int:pk>/", views.project_detail, name="project_detail"),

    # App URLs
    path("projects/", include("projects.urls")),
    path("tasks/", include("tasks.urls")),

    # Auth / JWT
    path("api/login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    # API app URLs
    path("api/", include("users.urls")),
    path("api/", include("projects.urls")),
    path("api/", include("tasks.urls")),
    path("api/", include("notifications.urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )