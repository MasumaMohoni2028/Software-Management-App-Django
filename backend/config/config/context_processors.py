# backend/config/config/context_processors.py
from django.contrib.auth import get_user_model
from django.urls import reverse

def admin_urls(request):
    """
    Provide the admin users changelist URL dynamically.
    Returns {"admin_users_url": "/admin/.."} or None if not resolvable.
    """
    try:
        User = get_user_model()
        name = 'admin:%s_%s_changelist' % (User._meta.app_label, User._meta.model_name)
        admin_users_url = reverse(name)
    except Exception:
        admin_users_url = None
    return {
        "admin_users_url": admin_users_url
    }
