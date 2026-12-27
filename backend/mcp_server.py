
import os
import django
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()


MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT", "8001"))

MCP_RESOURCE_URL = os.getenv(
    "MCP_RESOURCE_URL",
    "http://localhost:8001/mcp"
)

JWT_ISSUER_URL = os.getenv(
    "JWT_ISSUER_URL",
    "http://localhost:8000/"
)

from asgiref.sync import sync_to_async
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.http import QueryDict

from pydantic import AnyHttpUrl

from mcp.server.mcpserver import MCPServer
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token

from rest_framework_simplejwt.tokens import AccessToken as JWTAccessToken

from accounts.models import User
from restaurants.models import Restaurant, Dish

from restaurants.services import (
    search_restaurants as search_restaurants_service,
    calculate_delivery_eta,
)

from commerce.services import (
    add_item_to_cart,
    get_cart,
    preview_order as preview_order_service,
    place_order as place_order_service,
    track_order as track_order_service,
    cancel_order as cancel_order_service,
)


# ==================================================
# CONFIGURATION
# ==================================================


# ==================================================
# 1. JWT TOKEN VERIFIER
# ==================================================

class DjangoJWTVerifier(TokenVerifier):
    """
    Validates Django SimpleJWT access tokens.

    The token identifies the user who is making
    the MCP tool request.
    """

    async def verify_token(self, token: str) -> AccessToken | None:

        try:
            jwt_token = JWTAccessToken(token)

            user_id = jwt_token["user_id"]
            expires_at = int(jwt_token["exp"])

            user_exists = await sync_to_async(
                User.objects.filter(
                    id=user_id,
                    is_active=True,
                ).exists
            )()

            if not user_exists:
                return None

            return AccessToken(
                token=token,
                client_id="twiggy-genie",
                subject=str(user_id),
                scopes=["user"],
                expires_at=expires_at,
            )

        except Exception:
            return None


# ==================================================
# 2. MCP SERVER
# ==================================================

server = MCPServer(
    name="Twiggy Genie",
    instructions="""
    Twiggy Genie is an AI-powered food ordering service.

    Available capabilities:
    - Search restaurants.
    - View restaurant menus.
    - Add dishes to cart.
    - View cart.
    - Preview orders.
    - Place confirmed orders.
    - Track orders.
    - Cancel eligible orders.

    All operations are performed for the authenticated user.
    Never bypass backend business validations.
    """,

    token_verifier=DjangoJWTVerifier(),

    auth=AuthSettings(
        issuer_url=AnyHttpUrl(JWT_ISSUER_URL),
        resource_server_url=AnyHttpUrl(MCP_RESOURCE_URL),
        required_scopes=["user"],
        validate_token_resource=False,
    ),
)


# ==================================================
# 3. AUTHENTICATED USER HELPER
# ==================================================

async def run_as_user(operation):
    """
    Retrieves the authenticated user from the
    current MCP request and executes Django logic.
    """

    access_token = get_access_token()

    if access_token is None or not access_token.subject:
        raise ValueError("Authentication required.")

    def execute():

        user = User.objects.get(
            id=access_token.subject,
            is_active=True,
        )

        return operation(user)

    try:
        return await sync_to_async(execute)()

    except ObjectDoesNotExist:
        raise ValueError("Authenticated user does not exist.")

    except ValidationError as exc:
        raise ValueError(str(exc))


# ==================================================
# 4. SEARCH RESTAURANTS
# ==================================================

@server.tool()
async def search_restaurants(
    query: str = "",
    city: str = "",
    cuisine: str = "",
    max_price: float = 0,
    min_rating: float = 0,
    max_eta: int = 0,
    veg_only: bool = False,
    jain_friendly: bool = False,
) -> dict:
    """
    Search restaurants using food preferences,
    location, price, rating and delivery ETA.

    The authenticated user's dietary preferences
    and allergens are also applied by Django.
    """

    def operation(user):

        params = QueryDict("", mutable=True)

        if query:
            params["q"] = query

        if city:
            params["city"] = city

        if cuisine:
            params["cuisine"] = cuisine

        if max_price > 0:
            params["max_price"] = str(max_price)

        if min_rating > 0:
            params["min_rating"] = str(min_rating)

        if veg_only:
            params["veg_only"] = "true"

        if jain_friendly:
            params["jain_friendly"] = "true"

        restaurants = search_restaurants_service(
            params,
            user,
        )

        results = []

        for restaurant in restaurants:

            eta_data = None

            prep_minutes = getattr(
                restaurant,
                "best_prep_minutes",
                None,
            )

            if (
                prep_minutes is not None
                and user.latitude is not None
                and user.longitude is not None
                and restaurant.latitude is not None
                and restaurant.longitude is not None
            ):

                eta_data = calculate_delivery_eta(
                    restaurant,
                    float(user.latitude),
                    float(user.longitude),
                    prep_minutes,
                )

            if (
                max_eta > 0
                and eta_data is not None
                and eta_data["total_eta_minutes"] > max_eta
            ):
                continue

            results.append({
                "restaurant_id": restaurant.id,
                "name": restaurant.name,
                "city": restaurant.city,
                "cuisine": restaurant.cuisine,
                "rating": float(restaurant.rating),
                "price_band": restaurant.price_band,
                "delivery_eta": eta_data,
                "is_open": restaurant.is_open,
            })

        return {
            "count": len(results),
            "restaurants": results,
        }

    return await run_as_user(operation)


# ==================================================
# 5. GET RESTAURANT MENU
# ==================================================

@server.tool()
async def get_menu(restaurant_id: str) -> dict:
    """
    Retrieve the menu of a particular restaurant.
    """

    def operation(user):

        restaurant = Restaurant.objects.get(
            id=restaurant_id
        )

        dishes = Dish.objects.filter(
            restaurant=restaurant
        ).order_by("id")

        return {
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "is_open": restaurant.is_open,

            "menu": [
                {
                    "dish_id": dish.id,
                    "name": dish.name,
                    "veg_type": dish.veg_type,
                    "jain_friendly": dish.jain_friendly,
                    "spice_level": dish.spice_level,
                    "allergens": dish.allergens,
                    "price": str(dish.price),
                    "prep_minutes": dish.prep_minutes,
                    "rating": float(dish.rating),
                }
                for dish in dishes
            ],
        }

    return await run_as_user(operation)


# ==================================================
# 6. ADD TO CART
# ==================================================

@server.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int = 1,
) -> dict:
    """
    Add a dish to the authenticated user's cart.

    Django validates dietary restrictions, allergens,
    restaurant availability and budget.
    """

    if quantity < 1:
        raise ValueError("Quantity must be at least 1.")

    def operation(user):

        add_item_to_cart(
            user=user,
            dish_id=dish_id,
            quantity=quantity,
        )

        cart_data = get_cart(user)
        cart = cart_data["cart"]

        return {
            "message": "Item added successfully.",
            "cart_id": str(cart.id),
            "total": str(cart_data["total"]),

            "items": [
                {
                    "dish_id": item.dish_id,
                    "dish_name": item.dish.name,
                    "quantity": item.quantity,
                    "price": str(item.dish.price),
                }
                for item in cart.items.select_related("dish").all()
            ],
        }

    return await run_as_user(operation)


# ==================================================
# 7. VIEW CART
# ==================================================

@server.tool()
async def view_cart() -> dict:
    """
    Retrieve the authenticated user's active cart.
    """

    def operation(user):

        cart_data = get_cart(user)
        cart = cart_data["cart"]

        return {
            "cart_id": str(cart.id),
            "status": cart.status,
            "total": str(cart_data["total"]),

            "items": [
                {
                    "dish_id": item.dish_id,
                    "dish_name": item.dish.name,
                    "quantity": item.quantity,
                    "unit_price": str(item.dish.price),
                }
                for item in cart.items.select_related("dish").all()
            ],
        }

    return await run_as_user(operation)


# ==================================================
# 8. PREVIEW ORDER
# ==================================================

@server.tool()
async def preview_order() -> dict:
    """
    Generate an order preview and confirmation ID.

    The user must explicitly confirm before
    place_order can be called.
    """

    def operation(user):

        confirmation = preview_order_service(user)

        return {
            "message": "Order preview generated.",
            "confirmation_id": str(confirmation.id),
            "total_amount": str(confirmation.total_amount),
            "expires_at": confirmation.expires_at.isoformat(),
            "requires_confirmation": True,
        }

    return await run_as_user(operation)


# ==================================================
# 9. PLACE ORDER
# ==================================================

@server.tool()
async def place_order(
    confirmation_id: str,
) -> dict:
    """
    Place an order using a valid confirmation ID.

    Call only after explicit user confirmation.
    """

    def operation(user):

        order = place_order_service(
            user=user,
            confirmation_id=confirmation_id,
        )

        return {
            "message": "Order placed successfully.",
            "order_id": str(order.id),
            "status": order.status,
            "total_amount": str(order.total_amount),
        }

    return await run_as_user(operation)


# ==================================================
# 10. TRACK ORDER
# ==================================================

@server.tool()
async def track_order(
    order_id: str,
) -> dict:
    """
    Retrieve the status of the authenticated user's order.
    """

    def operation(user):

        order = track_order_service(
            user,
            order_id,
        )

        return {
            "order_id": str(order.id),
            "status": order.status,
            "restaurant": order.restaurant.name,
            "total_amount": str(order.total_amount),
            "delivery_address": order.delivery_address,

            "items": [
                {
                    "dish_name": item.dish_name,
                    "quantity": item.quantity,
                    "subtotal": str(item.subtotal),
                }
                for item in order.items.all()
            ],
        }

    return await run_as_user(operation)


# ==================================================
# 11. CANCEL ORDER
# ==================================================

@server.tool()
async def cancel_order(
    order_id: str,
) -> dict:
    """
    Cancel an eligible order belonging to the user.
    """

    def operation(user):

        order = cancel_order_service(
            user,
            order_id,
        )

        return {
            "message": "Order cancellation processed.",
            "order_id": str(order.id),
            "status": order.status,
        }

    return await run_as_user(operation)


# ==================================================
# 12. START STREAMABLE HTTP SERVER
# ==================================================

if __name__ == "__main__":

    import uvicorn

    app = server.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
    )

    uvicorn.run(
        app,
        host=MCP_HOST,
        port=MCP_PORT,
    )
