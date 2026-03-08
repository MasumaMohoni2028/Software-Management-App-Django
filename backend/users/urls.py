from django.urls import path

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .views import (
    CustomLoginView,
    CustomLogoutView,
    RegisterTemplateView,
    UserListAPI,
    RegisterAPIView,
    MeView,
    MyTeammatesAPI,
    UserSettingsAPIView,
    ChangePasswordAPIView,
    UserSummaryAPIView,
)


urlpatterns = [
    #path("team-members/", MyTeammatesAPI.as_view(), name="my_teammates"),
    # JWT
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    # Template auth
    path("login/", CustomLoginView.as_view(), name="login"),
    path("logout/", CustomLogoutView.as_view(), name="logout"),
    path("register/", RegisterTemplateView.as_view(), name="register"),

    #settings
    path("settings/", UserSettingsAPIView.as_view(), name="user-settings"),
    path("change-password/", ChangePasswordAPIView.as_view(), name="change-password"),
    path("summary/", UserSummaryAPIView.as_view(), name="user-summary"),

    # API endpoints
    path("users/", UserListAPI.as_view(), name="api_user_list"),
    path("users/my-teammates/", MyTeammatesAPI.as_view(), name="my-teammates"),
    path("auth/login/", TokenObtainPairView.as_view(), name="login"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", MeView.as_view(), name="me"),
    #path("auth/register/", RegisterAPIView.as_view(), name="register"),
    path("auth/register/", RegisterAPIView.as_view()),
]
