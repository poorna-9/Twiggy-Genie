
import json
from pathlib import Path
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from restaurants.models import Restaurant, Dish


class Command(BaseCommand):
    help = "Import Twiggy restaurants and dishes into PostgreSQL"

    def add_arguments(self, parser):
        parser.add_argument(
            "--directory",
            type=str,
            default="/data/twiggy_genie_v1",
            help="Directory containing restaurants.json and dishes.json",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        directory = Path(options["directory"])

        restaurant_file = directory / "restaurants.json"
        dish_file = directory / "dishes.json"

        if not restaurant_file.exists() or not dish_file.exists():
            raise CommandError(
                f"Dataset files not found in {directory}"
            )

        with open(restaurant_file, encoding="utf-8") as file:
            restaurants = json.load(file)

        with open(dish_file, encoding="utf-8") as file:
            dishes = json.load(file)

        restaurant_count = 0
        dish_count = 0

        self.stdout.write("Importing restaurants...")

        for item in restaurants:
            Restaurant.objects.update_or_create(
                id=item["id"],
                defaults={
                    "name": item["name"],
                    "city": item["city"],
                    "cuisine": item["cuisine"],
                    "description": item["description"],
                    "latitude": item["lat"],
                    "longitude": item["lng"],
                    "rating": Decimal(str(item["rating"])),
                    "open_hours": item["open_hours"],
                    "is_open": item["is_open"],
                    "price_band": item["price_band"],
                },
            )
            restaurant_count += 1

        self.stdout.write("Importing dishes...")

        for item in dishes:
            Dish.objects.update_or_create(
                id=item["id"],
                defaults={
                    "restaurant_id": item["restaurant_id"],
                    "name": item["name"],
                    "veg_type": item["veg_type"],
                    "jain_friendly": item["jain_friendly"],
                    "spice_level": item["spice_level"],
                    "allergens": item["allergens"],
                    "price": Decimal(str(item["price"])),
                    "prep_minutes": item["prep_minutes"],
                    "rating": Decimal(str(item["rating"])),
                },
            )
            dish_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully imported {restaurant_count} restaurants "
                f"and {dish_count} dishes."
            )
        )
