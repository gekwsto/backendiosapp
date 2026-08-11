from datetime import date

from app.models.enums import ZodiacSign
from app.services.zodiac_dates import zodiac_sign_for_date


def test_zodiac_sign_middle_of_range():
    assert zodiac_sign_for_date(date(1994, 7, 16)) == ZodiacSign.cancer
    assert zodiac_sign_for_date(date(2000, 1, 1)) == ZodiacSign.capricorn
    assert zodiac_sign_for_date(date(2000, 12, 31)) == ZodiacSign.capricorn


def test_zodiac_sign_range_boundaries():
    assert zodiac_sign_for_date(date(2000, 3, 20)) == ZodiacSign.pisces
    assert zodiac_sign_for_date(date(2000, 3, 21)) == ZodiacSign.aries
    assert zodiac_sign_for_date(date(2000, 4, 19)) == ZodiacSign.aries
    assert zodiac_sign_for_date(date(2000, 4, 20)) == ZodiacSign.taurus


def test_zodiac_sign_year_wraparound():
    assert zodiac_sign_for_date(date(2000, 12, 22)) == ZodiacSign.capricorn
    assert zodiac_sign_for_date(date(2000, 1, 19)) == ZodiacSign.capricorn
    assert zodiac_sign_for_date(date(2000, 1, 20)) == ZodiacSign.aquarius
