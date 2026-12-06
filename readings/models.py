from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class SpiritualWisdomRating(models.Model):
    RATING_TYPES = [
        ("app", "App experience"),
        ("reading", "Reading"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="spiritual_wisdom_ratings",
    )
    rating_type = models.CharField(max_length=20, choices=RATING_TYPES)
    stars = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    feedback = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(stars__gte=1) & Q(stars__lte=5),
                name="spiritual_rating_stars_1_to_5",
            ),
            models.CheckConstraint(
                condition=Q(rating_type__in=("app", "reading")),
                name="spiritual_rating_type_valid",
            ),
        ]

    def __str__(self):
        return f"{self.user} — {self.rating_type}: {self.stars}/5"


class BuddhistWisdom(models.Model):
    day_index = models.IntegerField(unique=True)
    title = models.CharField(max_length=120)
    text = models.TextField()
    practice = models.CharField(max_length=200)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(day_index__gte=0) & Q(day_index__lte=29),
                name="buddhist_wisdom_day_index_0_to_29",
            ),
        ]

    def __str__(self):
        return self.title


class Rating(models.Model):
    READING_TYPES = [
        ("bazi", "BaZi"),
        ("zodiac", "Zodiac"),
        ("five_elements", "Five Elements"),
        ("love", "Love Compatibility"),
        ("buddhist", "Buddhist Wisdom"),
        ("general", "General"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="ratings",
    )
    nickname = models.CharField(max_length=30, blank=True)
    stars = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(max_length=500, blank=True)
    reading_type = models.CharField(
        max_length=30,
        choices=READING_TYPES,
        default="general",
    )
    is_visible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(stars__gte=1) & Q(stars__lte=5),
                name="public_rating_stars_1_to_5",
            ),
            models.CheckConstraint(
                condition=Q(
                    reading_type__in=(
                        "bazi", "zodiac", "five_elements", "love", "buddhist", "general"
                    )
                ),
                name="public_rating_type_valid",
            ),
        ]
