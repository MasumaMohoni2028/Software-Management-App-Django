import re
from django.contrib.auth import get_user_model

User = get_user_model()


def extract_mentions(text):
    """
    "@username" detect করে User queryset return করে
    """
    usernames = re.findall(r"@(\w+)", text)
    return User.objects.filter(username__in=usernames)
