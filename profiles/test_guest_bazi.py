from django.test import TestCase, override_settings
from django.urls import reverse


TEST_STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}


@override_settings(STORAGES=TEST_STORAGES)
class GuestBaZiTests(TestCase):
    def test_guest_calculator_is_public(self):
        response = self.client.get(reverse("profiles:guest_bazi"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Calculate My Free BaZi Chart")

    def test_homepage_uses_english_guest_first_copy_by_default(self):
        response = self.client.get(reverse("profiles:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A chart is a starting point. The meaning is yours.")
        self.assertContains(response, "Try a chart without creating an account")

    def test_chinese_homepage_and_guest_form_use_chinese_copy(self):
        session = self.client.session
        session["app_language"] = "zh"
        session.save()

        home = self.client.get(reverse("profiles:home"))
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, "命盘是一个起点，如何理解由你决定。")
        self.assertContains(home, "无需创建账户即可试算命盘")
        self.assertContains(home, "主导航")
        self.assertContains(home, "八字")

        guest = self.client.get(reverse("profiles:guest_bazi"))
        self.assertEqual(guest.status_code, 200)
        self.assertContains(guest, "从你知道的资料开始。")
        self.assertContains(guest, "出生日期")
        self.assertContains(guest, "出生时间（选填）")
        self.assertContains(guest, "城市与国家")

    def test_guest_can_calculate_once_without_creating_account(self):
        response = self.client.post(
            reverse("profiles:guest_bazi"),
            {
                "birth_date": "1990-05-17",
                "birth_time": "08:30",
                "gender": "female",
                "birth_place": "Jakarta, Indonesia",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your BaZi Overview")
        self.assertContains(response, "Four Pillars")
        self.assertTrue(self.client.session.get("guest_bazi_used"))
        self.assertIn("guest_bazi_result", self.client.session)
        self.assertFalse(self.client.session.get("_auth_user_id"))

    def test_guest_can_explicitly_clear_and_replace_the_current_reading(self):
        url = reverse("profiles:guest_bazi")
        first = self.client.post(
            url,
            {
                "birth_date": "1990-05-17",
                "birth_time": "08:30",
                "gender": "female",
                "birth_place": "Jakarta, Indonesia",
            },
        )
        self.assertEqual(first.status_code, 200)
        first_day_master = self.client.session["guest_bazi_result"]["reading"]["day_master"]

        refreshed = self.client.get(url)
        self.assertContains(refreshed, "Your BaZi Overview")
        self.assertEqual(
            self.client.session["guest_bazi_result"]["reading"]["day_master"],
            first_day_master,
        )

        cleared = self.client.post(
            url, {"action": "new-reading"}, follow=True
        )
        self.assertEqual(cleared.status_code, 200)
        self.assertContains(cleared, "Calculate My Free BaZi Chart")
        self.assertNotContains(cleared, "Your BaZi Overview")
        self.assertNotIn("guest_bazi_result", self.client.session)
        self.assertFalse(self.client.session.get("guest_bazi_used"))

        replacement = self.client.post(
            url,
            {
                "birth_date": "2000-01-01",
                "birth_time": "12:00",
                "gender": "",
                "birth_place": "",
            },
        )
        self.assertEqual(replacement.status_code, 200)
        self.assertContains(replacement, "Your BaZi Overview")
        self.assertNotEqual(
            self.client.session["guest_bazi_result"]["reading"]["day_master"],
            first_day_master,
        )

    def test_guest_cannot_submit_a_second_calculation_in_same_session(self):
        url = reverse("profiles:guest_bazi")
        payload = {
            "birth_date": "1990-05-17",
            "birth_time": "08:30",
            "gender": "",
            "birth_place": "",
        }
        first = self.client.post(url, payload)
        self.assertEqual(first.status_code, 200)
        first_day_master = self.client.session["guest_bazi_result"]["reading"]["day_master"]

        second = self.client.post(
            url,
            {
                "birth_date": "2000-01-01",
                "birth_time": "12:00",
                "gender": "",
                "birth_place": "",
            },
            follow=True,
        )
        self.assertEqual(second.status_code, 200)
        self.assertContains(second, "already been used")
        self.assertEqual(
            self.client.session["guest_bazi_result"]["reading"]["day_master"],
            first_day_master,
        )

    def test_invalid_guest_form_does_not_consume_free_calculation(self):
        response = self.client.post(
            reverse("profiles:guest_bazi"),
            {"birth_date": "not-a-date", "birth_time": "", "gender": "", "birth_place": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.client.session.get("guest_bazi_used"))

    def test_mobile_app_navigation_is_available_to_guests(self):
        response = self.client.get(reverse("profiles:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'aria-label="Main app navigation"')
        self.assertContains(response, reverse("profiles:guest_bazi"))
        self.assertContains(response, reverse("profiles:buddhist_wisdom"))
        self.assertContains(response, 'href="#main-content"')
        self.assertContains(response, 'id="main-content"')

    def test_shared_motion_is_progressive_and_opt_in(self):
        response = self.client.get(reverse("profiles:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "js/motion.js")
        self.assertContains(response, "data-reveal")

    def test_buddhist_wisdom_is_public(self):
        response = self.client.get(reverse("profiles:buddhist_wisdom"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The Four Noble Truths")
        self.assertContains(response, "SN 56.11")
