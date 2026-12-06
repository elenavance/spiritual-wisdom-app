from datetime import date

from lunar_python import Solar

ANIMALS = [
    "Rat",
    "Ox",
    "Tiger",
    "Rabbit",
    "Dragon",
    "Snake",
    "Horse",
    "Goat",
    "Monkey",
    "Rooster",
    "Dog",
    "Pig",
]


def year_animal(day):
    """Return the Chinese zodiac animal for the lunar year containing day."""
    if not isinstance(day, date):
        raise TypeError("day must be a datetime.date instance")

    lunar_year = Solar.fromYmd(day.year, day.month, day.day).getLunar().getYear()
    return ANIMALS[(lunar_year - 4) % len(ANIMALS)]
