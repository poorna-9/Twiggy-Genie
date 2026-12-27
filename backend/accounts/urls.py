
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.views import (
    SignupView,
    ProfileView,
    EvalTokenView,
)

urlpatterns = [
    path("auth/signup/", SignupView.as_view()),
    path("auth/login/", TokenObtainPairView.as_view()),
    path("auth/token/refresh/", TokenRefreshView.as_view()),
    path("auth/profile/", ProfileView.as_view()),

    path("eval/token", EvalTokenView.as_view()),
]
