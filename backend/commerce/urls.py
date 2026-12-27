
from django.urls import path

from commerce.views import *

urlpatterns = [
    path("cart/", CartView.as_view(), name="cart"),

    path(
        "cart/items/",
        CartItemCreateView.as_view(),
        name="cart-item-create"
    ),

    path(
        "cart/items/<uuid:item_id>/",
        CartItemDetailView.as_view(),
        name="cart-item-detail"
    ),
]

urlpatterns += [
    path(
        "orders/preview/",
        OrderPreviewView.as_view(),
        name="order-preview"
    ),
    path(
        "orders/place/",
        PlaceOrderView.as_view(),
        name="place-order"
    ),
    path(
        "orders/<uuid:order_id>/",
        OrderDetailView.as_view(),
        name="order-detail"
    ),
    path(
        "orders/<uuid:order_id>/cancel/",
        CancelOrderView.as_view(),
        name="cancel-order"
    ),
]
