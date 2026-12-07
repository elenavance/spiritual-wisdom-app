from datetime import date, time
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from lunar_python import Solar

from profiles.forms import BirthProfileForm
from profiles.models import validate_birth_timezone
from profiles.services.bazi import build_eight_char, calculate_birth_reading
from profiles.services.chart_analysis import build_chart_analysis


class CalendarBoundaryTests(SimpleTestCase):
    """Verify calendar boundaries and the chosen Day Pillar convention."""

    def test_zodiac_changes_at_lunar_new_year(self):
        before_new_year = Solar.fromYmdHms(2024, 2, 9, 12, 0, 0)
        on_new_year = Solar.fromYmdHms(2024, 2, 10, 12, 0, 0)

        self.assertEqual(
            before_new_year.getLunar().getYearShengXiao(), "兔"
        )
        self.assertEqual(
            on_new_year.getLunar().getYearShengXiao(), "龙"
        )

    def test_bazi_year_changes_at_li_chun(self):
        before_li_chun = Solar.fromYmdHms(2024, 2, 4, 16, 0, 0)
        after_li_chun = Solar.fromYmdHms(2024, 2, 4, 17, 0, 0)

        self.assertEqual(
            before_li_chun.getLunar().getEightChar().getYear(), "癸卯"
        )
        self.assertEqual(
            after_li_chun.getLunar().getEightChar().getYear(), "甲辰"
        )

    def test_reading_service_uses_bazi_year_boundary(self):
        profile_before = SimpleNamespace(
            birth_date=date(2024, 2, 4),
            birth_time=time(16, 0),
            birth_place="Jakarta, Indonesia",
        )
        profile_after = SimpleNamespace(
            birth_date=date(2024, 2, 4),
            birth_time=time(17, 0),
            birth_place="Jakarta, Indonesia",
        )

        reading_before = calculate_birth_reading(profile_before)
        reading_after = calculate_birth_reading(profile_after)

        self.assertEqual(reading_before["pillars"][0]["chinese"], "癸卯")
        self.assertEqual(reading_after["pillars"][0]["chinese"], "甲辰")
        self.assertEqual(reading_before["zodiac"]["chinese"], "兔")
        self.assertEqual(reading_after["zodiac"]["chinese"], "兔")

    def test_sect_2_day_pillar_before_midnight(self):
        profile = SimpleNamespace(
            birth_date=date(2024, 1, 15),
            birth_time=time(23, 30),
            birth_place="Jakarta, Indonesia",
        )

        reading = calculate_birth_reading(profile)
        pillars = {pillar["name"]: pillar["chinese"]
                   for pillar in reading["pillars"]}

        self.assertEqual(pillars["Day"], "戊寅")
        self.assertEqual(pillars["Hour"], "甲子")

    def test_day_pillar_changes_at_midnight_under_sect_2(self):
        profile = SimpleNamespace(
            birth_date=date(2024, 1, 16),
            birth_time=time(0, 0),
            birth_place="Jakarta, Indonesia",
        )

        reading = calculate_birth_reading(profile)
        pillars = {pillar["name"]: pillar["chinese"]
                   for pillar in reading["pillars"]}

        self.assertEqual(pillars["Day"], "己卯")
        self.assertEqual(pillars["Hour"], "甲子")

    def test_every_analysis_uses_the_same_explicit_midnight_chart(self):
        from profiles.services.elements import analyze_five_elements

        profile = SimpleNamespace(
            birth_date=date(2024, 1, 15),
            birth_time=time(23, 30),
            birth_place="Jakarta, Indonesia",
        )
        chart = build_eight_char(profile)
        reading = calculate_birth_reading(profile, eight_char=chart)
        analysis = build_chart_analysis(profile, eight_char=chart)
        elements = analyze_five_elements(chart, include_hour=True)

        day_pillar = next(
            pillar for pillar in reading["pillars"]
            if pillar["name"] == "Day"
        )
        self.assertEqual(chart.getSect(), 2)
        self.assertEqual(reading["day_master"]["stem"], day_pillar["stem"])
        self.assertEqual(
            reading["day_master"]["element"],
            analysis["strength"]["day_master_element"],
        )
        self.assertEqual(
            reading["day_master"]["element"],
            analysis["interpretation"]["day_master_element"],
        )
        self.assertEqual(elements["elements"], [
            "Wood", "Fire", "Earth", "Metal", "Water",
        ])

    def test_missing_birth_time_omits_hour_pillar(self):
        profile = SimpleNamespace(
            birth_date=date(1996, 11, 15),
            birth_time=None,
            birth_place="Jakarta, Indonesia",
        )

        reading = calculate_birth_reading(profile)

        self.assertFalse(reading["birth_time_known"])
        self.assertFalse(reading["is_full_four_pillars"])
        self.assertEqual(
            [pillar["name"] for pillar in reading["pillars"]],
            ["Year", "Month", "Day"],
        )
        self.assertTrue(reading["warnings"])

    def test_missing_birth_date_raises_error(self):
        profile = SimpleNamespace(
            birth_date=None,
            birth_time=None,
            birth_place="Jakarta, Indonesia",
        )

        with self.assertRaises(ValueError):
            calculate_birth_reading(profile)


class BirthTimezoneValidationTests(SimpleTestCase):
    """Verify the optional time-zone identifier validation."""

    def test_accepts_valid_timezone(self):
        validate_birth_timezone("Asia/Jakarta")

    def test_rejects_invalid_timezone(self):
        with self.assertRaises(ValidationError):
            validate_birth_timezone("Not/A_Real_Timezone")

    def test_accepts_blank_optional_timezone(self):
        validate_birth_timezone("")

    def test_form_includes_optional_timezone_field(self):
        form = BirthProfileForm()

        self.assertIn("birth_timezone", form.fields)
        self.assertFalse(form.fields["birth_timezone"].required)
