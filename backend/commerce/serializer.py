
from rest_framework import serializers

from commerce.models import Cart, CartItem
from restaurants.models import Dish


class AddCartItemSerializer(serializers.Serializer):

    dish_id = serializers.CharField()
    quantity = serializers.IntegerField(
        min_value=1,
        default=1
    )

    def validate_dish_id(self, value):
        try:
            Dish.objects.get(id=value)
        except Dish.DoesNotExist:
            raise serializers.ValidationError(
                "Dish does not exist."
            )

        return value


class UpdateCartItemSerializer(serializers.Serializer):

    quantity = serializers.IntegerField(min_value=1)


class CartItemSerializer(serializers.ModelSerializer):

    dish_name = serializers.CharField(
        source="dish.name",
        read_only=True
    )

    dish_price = serializers.DecimalField(
        source="dish.price",
        max_digits=10,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = CartItem
        fields = [
            "id",
            "dish",
            "dish_name",
            "dish_price",
            "quantity",
        ]


class CartSerializer(serializers.ModelSerializer):

    items = CartItemSerializer(many=True, read_only=True)

    class Meta:
        model = Cart
        fields = [
            "id",
            "status",
            "items",
            "created_at",
            "updated_at",
        ]
