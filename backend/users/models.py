# users/models.py (only relevant part shown)
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_ADMIN = "admin"
    ROLE_PM = "pm"
    ROLE_MEMBER = "member"
    ROLE_CHOICES = [
        (ROLE_ADMIN, "Admin"),
        (ROLE_PM, "ProjectManager"),
        (ROLE_MEMBER, "Member"),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MEMBER)


    profile_image = models.ImageField(
        upload_to="profiles/",
        null=True,
        blank=True
    )
    
    is_active = models.BooleanField(default=True)

    @property
    def is_admin(self):
        # property — so in templates use user.is_admin (no parentheses)
        return self.role == self.ROLE_ADMIN or self.is_superuser

    @property
    def is_pm(self):
        return self.role == self.ROLE_PM
