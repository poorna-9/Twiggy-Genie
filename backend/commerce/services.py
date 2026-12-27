
from django.db import transaction
from django.core.exceptions import ValidationError

from commerce.models import Cart, CartItem
from restaurants.models import Dish
from datetime import timedelta
from django.utils import timezone
from commerce.models import OrderConfirmation


def get_active_cart(user):
    """
    Return the user's active cart.
    Create one if it doesn't exist.
    """
    with transaction.atomic():
        # Lock the user row to prevent concurrent cart creation.
        type(user).objects.select_for_update().get(pk=user.pk)

        cart, created = Cart.objects.get_or_create(
            user=user,
            status="active"
        )

        return cart


def validate_dish_for_user(dish, user):
    """
    Check dietary and allergen restrictions.
    """

    diet = user.diet

    if diet == "veg" and dish.veg_type != "veg":
        raise ValidationError("This dish is not vegetarian.")

    if diet == "jain":
        if dish.veg_type != "veg" or not dish.jain_friendly:
            raise ValidationError("This dish is not Jain-friendly.")

    if diet == "eggetarian" and dish.veg_type == "nonveg":
        raise ValidationError("Non-vegetarian dishes are not allowed.")

    user_allergens = {
        str(item).strip().lower()
        for item in (user.allergens or [])
    }

    dish_allergens = {
        str(item).strip().lower()
        for item in (dish.allergens or [])
    }

    matching_allergens = user_allergens.intersection(dish_allergens)

    if matching_allergens:
        raise ValidationError(
            f"Dish contains your allergens: {', '.join(sorted(matching_allergens))}"
        )


def add_item_to_cart(user, dish_id, quantity=1):
    """
    Add a dish to the user's active cart.
    """

    with transaction.atomic():

        cart = get_active_cart(user)

        dish = Dish.objects.select_related("restaurant").filter(
            id=dish_id
        ).first()

        if dish is None:
            raise ValidationError("Dish does not exist.")

        restaurant = dish.restaurant

        if not restaurant.is_open:
            raise ValidationError("Restaurant is currently closed.")

        validate_dish_for_user(dish, user)

        # A cart can contain dishes from only one restaurant.
        existing_item = cart.items.select_related("dish").first()

        if existing_item and existing_item.dish.restaurant_id != restaurant.id:
            raise ValidationError(
                "Your cart already contains items from another restaurant. "
                "Please clear your cart before adding this dish."
            )

        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            dish=dish,
            defaults={"quantity": quantity}
        )

        if not created:
            cart_item.quantity += quantity
            cart_item.save(update_fields=["quantity", "updated_at"])

        # Calculate the updated cart total.
        total = sum(
            item.dish.price * item.quantity
            for item in cart.items.select_related("dish")
        )

        if total > user.budget:
            raise ValidationError(
                f"Cart total ₹{total} exceeds your budget of ₹{user.budget}."
            )

        return cart



def get_cart(user):
    """
    Retrieve the user's active cart.
    """
    cart = get_active_cart(user)

    items = cart.items.select_related("dish", "dish__restaurant")

    total = sum(
        item.dish.price * item.quantity
        for item in items
    )

    return {
        "cart": cart,
        "total": total,
    }


def update_cart_item(user, item_id, quantity):
    """
    Update the quantity of an existing cart item.
    """

    if quantity < 1:
        raise ValidationError("Quantity must be at least 1.")

    with transaction.atomic():

        cart = get_active_cart(user)

        item = cart.items.select_related("dish").filter(
            id=item_id
        ).first()

        if item is None:
            raise ValidationError("Cart item not found.")

        validate_dish_for_user(item.dish, user)

        new_total = sum(
            (
                cart_item.dish.price *
                (quantity if cart_item.id == item.id else cart_item.quantity)
            )
            for cart_item in cart.items.select_related("dish")
        )

        if new_total > user.budget:
            raise ValidationError("Updated cart exceeds your budget.")

        item.quantity = quantity
        item.save(update_fields=["quantity", "updated_at"])

        return cart


def remove_cart_item(user, item_id):
    """
    Remove an item from the user's active cart.
    """

    cart = get_active_cart(user)

    item = cart.items.filter(id=item_id).first()

    if item is None:
        raise ValidationError("Cart item not found.")

    item.delete()

    return cart



def preview_order(user):
    """
    Create an order preview and a temporary confirmation ID.
    """

    cart = get_active_cart(user)

    items = cart.items.select_related(
        "dish",
        "dish__restaurant"
    )

    if not items.exists():
        raise ValidationError("Your cart is empty.")

    restaurant = items.first().dish.restaurant

    if not restaurant.is_open:
        raise ValidationError("Restaurant is currently closed.")

    total = 0
    cart_snapshot = []

    for item in items:

        dish = item.dish

        validate_dish_for_user(dish, user)

        subtotal = dish.price * item.quantity
        total += subtotal

        cart_snapshot.append({
            "dish_id": str(dish.id),
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": str(dish.price),
            "subtotal": str(subtotal),
        })

    if total > user.budget:
        raise ValidationError("Order exceeds your configured budget.")

    if not user.address:
        raise ValidationError("Please add a delivery address.")

    confirmation = OrderConfirmation.objects.create(
        user=user,
        cart=cart,
        cart_snapshot={
            "restaurant_id": str(restaurant.id),
            "restaurant_name": restaurant.name,
            "items": cart_snapshot,
            "delivery_address": user.address,
        },
        total_amount=total,
        expires_at=timezone.now() + timedelta(minutes=5),
    )

    return confirmation


from commerce.models import Order, OrderItem, OrderConfirmation


def place_order(user, confirmation_id):

    with transaction.atomic():

        confirmation = OrderConfirmation.objects.select_for_update().filter(
            id=confirmation_id,
            user=user
        ).first()

        if confirmation is None:
            raise ValidationError("Invalid confirmation ID.")

        if confirmation.is_expired:
            raise ValidationError("Order confirmation has expired.")

        if confirmation.is_consumed:
            raise ValidationError("This confirmation has already been used.")

        cart = Cart.objects.select_for_update().get(
            id=confirmation.cart_id,
            user=user
        )

        if cart.status != "active":
            raise ValidationError("This cart is no longer active.")

        current_items = cart.items.select_related("dish", "dish__restaurant")

        current_snapshot = []

        for item in current_items:
            current_snapshot.append({
                "dish_id": str(item.dish.id),
                "dish_name": item.dish.name,
                "quantity": item.quantity,
                "unit_price": str(item.dish.price),
                "subtotal": str(item.dish.price * item.quantity),
            })

        if current_snapshot != confirmation.cart_snapshot["items"]:
            raise ValidationError(
                "Your cart has changed. Please preview your order again."
            )

        restaurant = current_items.first().dish.restaurant

        if not restaurant.is_open:
            raise ValidationError("Restaurant is currently closed.")

        # Recheck dietary and allergen restrictions.
        for item in current_items:
            validate_dish_for_user(item.dish, user)

        order = Order.objects.create(
            user=user,
            restaurant=restaurant,
            total_amount=confirmation.total_amount,
            delivery_address=confirmation.cart_snapshot["delivery_address"],
        )

        for item in current_items:
            subtotal = item.dish.price * item.quantity

            OrderItem.objects.create(
                order=order,
                dish=item.dish,
                dish_name=item.dish.name,
                unit_price=item.dish.price,
                quantity=item.quantity,
                subtotal=subtotal,
            )

        cart.status = "converted"
        cart.save(update_fields=["status", "updated_at"])

        confirmation.consumed_at = timezone.now()
        confirmation.order = order
        confirmation.save(
            update_fields=["consumed_at", "order"]
        )

        return order


def track_order(user, order_id):
    """
    Retrieve order details belonging to the authenticated user.
    """

    order = Order.objects.filter(
        id=order_id,
        user=user
    ).prefetch_related("items").select_related("restaurant").first()

    if order is None:
        raise ValidationError("Order not found.")

    return order


def cancel_order(user, order_id):
    """
    Cancel an order if it has not started preparation.
    """

    with transaction.atomic():

        order = Order.objects.select_for_update().filter(
            id=order_id,
            user=user
        ).first()

        if order is None:
            raise ValidationError("Order not found.")

        if order.status not in ["PLACED", "ACCEPTED"]:
            raise ValidationError(
                "Order cannot be cancelled after preparation has started."
            )

        order.status = "CANCELLED"

        order.save(update_fields=["status", "updated_at"])

        return order
