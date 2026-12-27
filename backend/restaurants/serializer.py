
from rest_framework import serializers

from restaurants.models import Restaurant, Dish


class DishSerializer(serializers.ModelSerializer):

    class Meta:
        model = Dish
        fields = [
            "id",
            "name",
            "veg_type",
            "jain_friendly",
            "spice_level",
            "allergens",
            "price",
            "prep_minutes",
            "rating",
        ]


class RestaurantSerializer(serializers.ModelSerializer):

    class Meta:
        model = Restaurant
        fields = [
            "id",
            "name",
            "city",
            "cuisine",
            "description",
            "latitude",
            "longitude",
            "rating",
            "open_hours",
            "is_open",
            "price_band",
        ]


class RestaurantMenuSerializer(serializers.ModelSerializer):

    dishes = DishSerializer(many=True, read_only=True)

    class Meta:
        model = Restaurant
        fields = [
            "id",
            "name",
            "city",
            "cuisine",
            "rating",
            "is_open",
            "dishes",
        ]
