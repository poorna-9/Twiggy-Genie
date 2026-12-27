
import math

from django.db.models import Q, Exists, OuterRef, Subquery

from restaurants.models import Restaurant, Dish


AVERAGE_DELIVERY_SPEED_KMPH = 20


def calculate_distance_km(lat1, lon1, lat2, lon2):
    """Calculate distance between two coordinates using Haversine."""

    earth_radius = 6371

    lat1 = math.radians(float(lat1))
    lon1 = math.radians(float(lon1))
    lat2 = math.radians(float(lat2))
    lon2 = math.radians(float(lon2))

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return earth_radius * c


def calculate_delivery_eta(restaurant, customer_lat, customer_lng, prep_minutes):
    distance = calculate_distance_km(
        restaurant.latitude,
        restaurant.longitude,
        customer_lat,
        customer_lng,
    )

    travel_minutes = math.ceil(
        distance / AVERAGE_DELIVERY_SPEED_KMPH * 60
    )

    total_eta = prep_minutes + travel_minutes

    return {
        "distance_km": round(distance, 2),
        "preparation_minutes": prep_minutes,
        "travel_minutes": travel_minutes,
        "total_eta_minutes": total_eta,
    }


def search_restaurants(params, user):
    restaurants = Restaurant.objects.all()

    city = params.get("city") or user.city
    cuisine = params.get("cuisine")
    query = params.get("q")
    min_rating = params.get("min_rating")
    max_price = params.get("max_price")

    if city:
        restaurants = restaurants.filter(city__iexact=city)

    if cuisine:
        restaurants = restaurants.filter(
            cuisine__icontains=cuisine
        )

    if query:
        restaurants = restaurants.filter(
            Q(name__icontains=query)
            | Q(cuisine__icontains=query)
            | Q(description__icontains=query)
            | Q(dishes__name__icontains=query)
        )

    if min_rating is not None:
        restaurants = restaurants.filter(
            rating__gte=min_rating
        )

    matching_dishes = Dish.objects.filter(
        restaurant_id=OuterRef("pk")
    )

    if max_price is not None:
        matching_dishes = matching_dishes.filter(
            price__lte=max_price
        )

    # Apply the user's dietary preference.
    if user.diet == "veg":
        matching_dishes = matching_dishes.filter(
            veg_type="veg"
        )

    elif user.diet == "jain":
        matching_dishes = matching_dishes.filter(
            veg_type="veg",
            jain_friendly=True
        )

    elif user.diet == "eggetarian":
        matching_dishes = matching_dishes.filter(
            veg_type__in=["veg", "egg"]
        )

    # Additional dietary filters.
    if params.get("veg_only"):
        matching_dishes = matching_dishes.filter(
            veg_type="veg"
        )

    if params.get("jain_friendly"):
        matching_dishes = matching_dishes.filter(
            veg_type="veg",
            jain_friendly=True
        )

    # Exclude dishes containing blocked allergens.
    blocked_allergens = {
        allergen.strip().lower()
        for allergen in (user.allergens or [])
    }

    extra_allergens = params.get("allergens", [])

    blocked_allergens.update(
        allergen.strip().lower()
        for allergen in extra_allergens
        if allergen.strip()
    )

    if blocked_allergens:
        unsafe_ids = []

        for dish_id, allergens in matching_dishes.values_list(
            "id", "allergens"
        ):
            dish_allergens = {
                item.lower()
                for item in (allergens or [])
            }

            if blocked_allergens.intersection(dish_allergens):
                unsafe_ids.append(dish_id)

        matching_dishes = matching_dishes.exclude(
            id__in=unsafe_ids
        )

    restaurants = restaurants.annotate(
        has_matching_dish=Exists(matching_dishes),
        best_prep_minutes=Subquery(
            matching_dishes.order_by(
                "prep_minutes"
            ).values("prep_minutes")[:1]
        ),
    ).filter(
        has_matching_dish=True,
        is_open=True,
    ).order_by("-rating", "id").distinct()

    return restaurants
