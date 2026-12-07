"""Shared integration for educational BaZi chart analysis."""

from profiles.services.bazi import build_eight_char
from profiles.services.interpretation import generate_chart_interpretation
from profiles.services.strength import analyze_day_master_strength
from profiles.services.useful_elements import analyze_useful_elements


def build_chart_analysis(profile, eight_char=None):
    """Build strength, useful-element, and interpretation data for a profile."""
    eight_char = eight_char or build_eight_char(profile)
    birth_time = getattr(profile, "birth_time", None)

    include_hour = bool(birth_time)
    strength = analyze_day_master_strength(
        eight_char,
        include_hour=include_hour,
    )
    useful_elements = analyze_useful_elements(strength)
    interpretation = generate_chart_interpretation(
        strength,
        useful_elements,
    )

    return {
        "strength": strength,
        "useful_elements": useful_elements,
        "interpretation": interpretation,
        "has_hour_pillar": include_hour,
    }
