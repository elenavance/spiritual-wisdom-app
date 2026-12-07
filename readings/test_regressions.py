from datetime import date, time

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from profiles.models import BirthProfile

from .bazi import year_animal
from .models import Rating


TEST_STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}


@override_settings(STORAGES=TEST_STORAGES)
class ReadingsRegressionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            email="reviewer@example.com",
            password="Strong-test-password-482!",
        )

    def test_reading_routes_resolve(self):
        expected = {
            "dashboard": "/my-readings/",
            "love_compatibility": "/my-readings/love/",
            "test_another_person": "/my-readings/read-for-someone-else/",
            "feedback": "/my-readings/feedback/",
            "submit_rating": "/my-readings/rate/",
            "reviews_list": "/my-readings/reviews/",
        }
        for name, path in expected.items():
            with self.subTest(name=name):
                self.assertEqual(reverse(f"readings:{name}"), path)

    def test_public_home_and_features_render(self):
        for name in ("profiles:home", "profiles:features"):
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_authenticated_navigation_and_feature_pages_render(self):
        self.client.force_login(self.user)
        for name in (
            "profiles:home",
            "profiles:features",
            "readings:love_compatibility",
            "readings:test_another_person",
        ):
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_dashboard_redirects_to_profile_when_profile_is_missing(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("readings:dashboard"))
        self.assertRedirects(response, reverse("profiles:edit_profile"))

    def test_dashboard_renders_saved_profile(self):
        BirthProfile.objects.create(
            user=self.user,
            birth_date=date(1990, 5, 17),
            birth_time=None,
        )
        self.client.force_login(self.user)
        response = self.client.get(reverse("readings:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Four Pillars")

    def test_secondary_readings_reuse_the_same_day_master_chart(self):
        BirthProfile.objects.create(
            user=self.user,
            birth_date=date(2024, 1, 15),
            birth_time=time(23, 30),
        )
        self.client.force_login(self.user)
        form_data = {
            "display_name": "Another person",
            "gender": "female",
            "birth_date": "2024-01-15",
            "birth_time": "23:30",
            "birth_place": "",
            "birth_timezone": "",
        }

        compatibility = self.client.post(
            reverse("readings:love_compatibility"), form_data
        )
        self.assertEqual(compatibility.status_code, 200)
        for person in ("your_chart", "partner_chart"):
            chart = compatibility.context[person]
            self.assertEqual(
                chart["reading"]["day_master"]["element"],
                chart["analysis"]["strength"]["day_master_element"],
            )

        other_person = self.client.post(
            reverse("readings:test_another_person"), form_data
        )
        self.assertEqual(other_person.status_code, 200)
        self.assertEqual(
            other_person.context["reading"]["day_master"]["element"],
            other_person.context["strength"]["day_master_element"],
        )

    def test_login_honors_local_next_destination(self):
        response = self.client.post(
            f"{reverse('accounts:login')}?next={reverse('readings:love_compatibility')}",
            {
                "username": self.user.email,
                "password": "Strong-test-password-482!",
                "next": reverse("readings:love_compatibility"),
            },
        )
        self.assertRedirects(response, reverse("readings:love_compatibility"))

    def test_login_rejects_external_next_destination(self):
        response = self.client.post(
            f"{reverse('accounts:login')}?next=https://example.invalid/steal",
            {
                "username": self.user.email,
                "password": "Strong-test-password-482!",
                "next": "https://example.invalid/steal",
            },
        )
        self.assertRedirects(response, reverse("profiles:edit_profile"))

    def test_public_rating_rejects_malformed_and_out_of_range_values(self):
        for stars, reading_type in (("bad", "general"), ("0", "general"), ("6", "general"), ("4", "invalid")):
            with self.subTest(stars=stars, reading_type=reading_type):
                response = self.client.post(
                    reverse("readings:submit_rating"),
                    {
                        "nickname": "Guest",
                        "stars": stars,
                        "comment": "A review",
                        "reading_type": reading_type,
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(Rating.objects.count(), 0)

    def test_public_rating_saves_valid_anonymous_submission(self):
        response = self.client.post(
            reverse("readings:submit_rating"),
            {
                "nickname": "Guest",
                "stars": "5",
                "comment": "Thoughtful and useful.",
                "reading_type": "general",
            },
        )
        self.assertRedirects(response, reverse("readings:reviews_list"))
        self.assertEqual(Rating.objects.count(), 1)
        self.assertIsNone(Rating.objects.get().user)

    def test_authenticated_rating_uses_custom_user(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("readings:submit_rating"),
            {
                "nickname": "Member",
                "stars": "4",
                "comment": "Good.",
                "reading_type": "bazi",
            },
        )
        self.assertRedirects(response, reverse("readings:reviews_list"))
        self.assertEqual(Rating.objects.get().user, self.user)


class ZodiacYearTests(TestCase):
    def test_zodiac_changes_on_lunar_new_year(self):
        self.assertEqual(year_animal(date(2024, 2, 9)), "Rabbit")
        self.assertEqual(year_animal(date(2024, 2, 10)), "Dragon")
        self.assertEqual(year_animal(date(2025, 1, 28)), "Dragon")
        self.assertEqual(year_animal(date(2025, 1, 29)), "Snake")

    def test_historical_cny_boundaries_are_calendar_based(self):
        self.assertEqual(year_animal(date(1988, 1, 1)), "Rabbit")
        self.assertEqual(year_animal(date(2000, 2, 4)), "Rabbit")
        self.assertEqual(year_animal(date(2000, 2, 5)), "Dragon")
