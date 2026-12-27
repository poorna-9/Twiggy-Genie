from django.shortcuts import render
import uuid
from rest_framework import generics, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from accounts.serializer import (
    RegisterSerializer,
    UserProfileSerializer,
)


class SignupView(generics.CreateAPIView):

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class ProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user


class EvalTokenView(APIView):

    permission_classes = [permissions.AllowAny]

    def post(self, request):

        diet = request.data.get("diet")
        allergens = request.data.get("allergens", [])
        city = request.data.get("city")
        budget = request.data.get("budget", 500)

        valid_diets = [
            "veg",
            "jain",
            "eggetarian",
            "nonveg",
        ]

        if diet not in valid_diets:
            return Response(
                {"error": "Invalid diet"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not isinstance(allergens, list):
            return Response(
                {"error": "Allergens must be a list"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not city:
            return Response(
                {"error": "City is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            budget = float(budget)

            if budget < 0:
                raise ValueError

        except (TypeError, ValueError):
            return Response(
                {"error": "Invalid budget"},
                status=status.HTTP_400_BAD_REQUEST
            )

        email = f"eval_{uuid.uuid4().hex}@twiggy.test"

        user = User.objects.create_user(
            email=email,
            password=uuid.uuid4().hex,
            full_name="Evaluation User",
            diet=diet,
            allergens=allergens,
            city=city,
            budget=budget,
        )

        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "token": str(refresh.access_token)
            },
            status=status.HTTP_201_CREATED
        )
