
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView

urlpatterns = [
    # Homepage
    path(
        "",
        TemplateView.as_view(template_name="index.html"),
        name="home"
    ),

    # Django Admin
    path("admin/", admin.site.urls),

    # Accounts and authentication
    path("api/", include("accounts.urls")),

    # Restaurants and menus
    path("api/restaurants/", include("restaurants.urls")),

    # Cart and orders
    path("api/", include("commerce.urls")),

    # AI chatbot
    path("api/chat/", include("agent.urls")),
]
