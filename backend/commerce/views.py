from django.shortcuts import render

from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions

from commerce.serializer import (
    AddCartItemSerializer,
    UpdateCartItemSerializer,
    CartSerializer,
)
from commerce.services import (
    preview_order,
    place_order,
    track_order,
    cancel_order,
)
from commerce.models import Order
from rest_framework import serializers

from commerce.services import (
    add_item_to_cart,
    get_cart,
    update_cart_item,
    remove_cart_item,
)


def handle_validation_error(error):
    return Response(
        {"error": error.messages if hasattr(error, "messages") else str(error)},
        status=status.HTTP_400_BAD_REQUEST
    )


class CartView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        result = get_cart(request.user)

        serializer = CartSerializer(result["cart"])

        return Response({
            "cart": serializer.data,
            "total": result["total"],
        })


class CartItemCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            cart = add_item_to_cart(
                user=request.user,
                dish_id=serializer.validated_data["dish_id"],
                quantity=serializer.validated_data["quantity"],
            )

            return Response(
                CartSerializer(cart).data,
                status=status.HTTP_201_CREATED
            )

        except DjangoValidationError as error:
            return handle_validation_error(error)


class CartItemDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, item_id):
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            cart = update_cart_item(
                user=request.user,
                item_id=item_id,
                quantity=serializer.validated_data["quantity"],
            )

            return Response(CartSerializer(cart).data)

        except DjangoValidationError as error:
            return handle_validation_error(error)

    def delete(self, request, item_id):
        try:
            cart = remove_cart_item(
                user=request.user,
                item_id=item_id,
            )

            return Response(
                CartSerializer(cart).data,
                status=status.HTTP_200_OK
            )

        except DjangoValidationError as error:
            return handle_validation_error(error)



class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        from commerce.models import OrderItem
        model = OrderItem
        fields = [
            "id",
            "dish_name",
            "unit_price",
            "quantity",
            "subtotal",
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    restaurant_name = serializers.CharField(
        source="restaurant.name",
        read_only=True
    )

    class Meta:
        model = Order
        fields = [
            "id",
            "restaurant",
            "restaurant_name",
            "status",
            "total_amount",
            "delivery_address",
            "estimated_delivery_minutes",
            "items",
            "created_at",
            "delivered_at",
        ]


class OrderPreviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            confirmation = preview_order(request.user)

            return Response({
                "confirmation_id": str(confirmation.id),
                "total_amount": confirmation.total_amount,
                "expires_at": confirmation.expires_at,
                "cart_snapshot": confirmation.cart_snapshot,
                "message": "Please confirm before placing your order."
            })

        except DjangoValidationError as error:
            return handle_validation_error(error)


class PlaceOrderView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        confirmation_id = request.data.get("confirmation_id")

        if not confirmation_id:
            return Response(
                {"error": "confirmation_id is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            order = place_order(
                user=request.user,
                confirmation_id=confirmation_id
            )

            return Response(
                OrderSerializer(order).data,
                status=status.HTTP_201_CREATED
            )

        except DjangoValidationError as error:
            return handle_validation_error(error)


class OrderDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, order_id):
        try:
            order = track_order(request.user, order_id)

            return Response(OrderSerializer(order).data)

        except DjangoValidationError as error:
            return handle_validation_error(error)


class CancelOrderView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, order_id):
        try:
            order = cancel_order(request.user, order_id)

            return Response({
                "message": "Order cancelled successfully.",
                "order": OrderSerializer(order).data
            })

        except DjangoValidationError as error:
            return handle_validation_error(error)
