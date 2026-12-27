from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from restaurants.models import Restaurant
from django.shortcuts import get_object_or_404
from restaurants.serializer import (
    RestaurantSerializer,
    RestaurantMenuSerializer,
)
from restaurants.services import (
    search_restaurants,
    calculate_delivery_eta,
)

from django.core.paginator import Paginator
from rest_framework.exceptions import ValidationError



class RestaurantSearchView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):

        params = request.query_params
        try:
            min_rating = params.get("min_rating")
            max_price = params.get("max_price")
            max_eta = params.get("max_eta")

            if min_rating is not None:
                min_rating = float(min_rating)
                if not 0 <= min_rating <= 5:
                    raise ValueError

            if max_price is not None:
                max_price = float(max_price)
                if max_price < 0:
                    raise ValueError

            if max_eta is not None:
                max_eta = int(max_eta)
                if max_eta <= 0:
                    raise ValueError

            lat = params.get("lat") or request.user.latitude
            lng = params.get("lng") or request.user.longitude

            if (lat is None) != (lng is None):
                raise ValueError

            if lat is not None:
                lat = float(lat)
                lng = float(lng)

                if not -90 <= lat <= 90:
                    raise ValueError

                if not -180 <= lng <= 180:
                    raise ValueError

            page = int(params.get("page", 1))
            page_size = int(params.get("page_size", 10))

            if page < 1 or not 1 <= page_size <= 50:
                raise ValueError

        except (ValueError, TypeError):
            return Response(
                {"error": "Invalid search parameters"},
                status=status.HTTP_400_BAD_REQUEST
            )

        restaurants = search_restaurants(
            params,
            request.user
        )

        results = []

        for restaurant in restaurants:

            prep_minutes = restaurant.best_prep_minutes

            if prep_minutes is None:
                continue

            eta = None

            if lat is not None:
                if (
                    restaurant.latitude is None
                    or restaurant.longitude is None
                ):
                    continue

                eta = calculate_delivery_eta(
                    restaurant,
                    lat,
                    lng,
                    prep_minutes
                )

            if (
                max_eta is not None
                and (
                    eta is None
                    or eta["total_eta_minutes"] > max_eta
                )
            ):
                continue

            result = RestaurantSerializer(restaurant).data
            result["delivery_eta"] = eta

            results.append(result)

        paginator = Paginator(results, page_size)

        if page > paginator.num_pages and paginator.num_pages != 0:
            return Response(
                {"error": "Page not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        page_obj = paginator.get_page(page)

        return Response({
            "count": paginator.count,
            "total_pages": paginator.num_pages,
            "current_page": page,
            "page_size": page_size,
            "results": list(page_obj.object_list)
        })


class RestaurantMenuView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, restaurant_id):

        try:
            restaurant = Restaurant.objects.get(
                id=restaurant_id
            )

        except Restaurant.DoesNotExist:
            return Response(
                {"error": "Restaurant not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = RestaurantMenuSerializer(restaurant)

        return Response(serializer.data)



class RestaurantDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, restaurant_id):
        restaurant = get_object_or_404(
            Restaurant,
            id=restaurant_id
        )

        serializer = RestaurantSerializer(restaurant)

        return Response(serializer.data, status=status.HTTP_200_OK)

