from django.db import models

import uuid

from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser,
    PermissionsMixin,
    BaseUserManager,
)


class UserManager(BaseUserManager):

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")

        email = self.normalize_email(email)

        user = self.model(
            email=email,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):

    DIET_CHOICES = [
        ("veg", "Vegetarian"),
        ("nonveg", "Non Vegetarian"),
        ("jain", "Jain"),
        ("eggetarian", "Eggetarian"),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    email = models.EmailField(unique=True)

    full_name = models.CharField(max_length=150)

    diet = models.CharField(
        max_length=20,
        choices=DIET_CHOICES,
        default="veg"
    )

    allergens = models.JSONField(default=list, blank=True)

    budget = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=500
    )

    city = models.CharField(max_length=100)

    address = models.TextField(blank=True)

    latitude = models.FloatField(null=True, blank=True)

    longitude = models.FloatField(null=True, blank=True)

    is_active = models.BooleanField(default=True)

    is_staff = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"

    REQUIRED_FIELDS = ["full_name", "city"]

    def __str__(self):
        return self.email
