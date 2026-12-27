from django.db import models

class Restaurant(models.Model):

    id = models.CharField(
        primary_key=True,
        max_length=4
    )

    name = models.CharField(max_length=200)
    city = models.CharField(max_length=100)
    cuisine = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    rating = models.DecimalField(
        max_digits=2,
        decimal_places=1
    )
    open_hours = models.CharField(max_length=50)
    is_open = models.BooleanField(default=True)
    price_band = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-rating"]

    def __str__(self):
        return f"{self.name} - {self.city}"


class Dish(models.Model):
    VEG_TYPE_CHOICES = [
        ("veg", "Vegetarian"),
        ("egg", "Egg"),
        ("nonveg", "Non Vegetarian"),
    ]
    id = models.CharField(
        primary_key=True,
        max_length=5
    )
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="dishes"
    )
    name = models.CharField(max_length=200)
    veg_type = models.CharField(
        max_length=10,
        choices=VEG_TYPE_CHOICES
    )
    jain_friendly = models.BooleanField(default=False)
    spice_level = models.PositiveSmallIntegerField()
    allergens = models.JSONField(default=list, blank=True)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    prep_minutes = models.PositiveIntegerField()
    rating = models.DecimalField(
        max_digits=2,
        decimal_places=1
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["restaurant", "veg_type"]),
            models.Index(fields=["price"]),
            models.Index(fields=["spice_level"]),
            models.Index(fields=["jain_friendly"]),
        ]

    def __str__(self):
        return f"{self.name} - {self.restaurant.name}"
