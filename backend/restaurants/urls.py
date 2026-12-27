
from django.urls import path

from restaurants.views import *

urlpatterns = [
    path(
        "",
        RestaurantSearchView.as_view(),
        name="restaurant-search"
    ),

    path(
        "<str:restaurant_id>/menu/",
        RestaurantMenuView.as_view(),
        name="restaurant-menu"
    ),
    path("<str:restaurant_id>/", RestaurantDetailView.as_view()),
]
