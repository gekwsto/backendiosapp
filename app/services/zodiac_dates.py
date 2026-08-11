"""Sun-sign date ranges — the one astrological fact simple enough to never
delegate to a provider. Mirrors the boundaries already used by the iOS
app's own `ZodiacSign.dateRangeDescription` so a birth date entered here
and the sign shown in the app never disagree.
"""

from datetime import date

from app.models.enums import ZodiacSign

# (sign, month, day) marking the START of each sign's range. Sorted by
# calendar order starting from Jan 1; Capricorn wraps the year boundary.
_RANGE_STARTS: list[tuple[ZodiacSign, int, int]] = [
    (ZodiacSign.capricorn, 1, 1),
    (ZodiacSign.aquarius, 1, 20),
    (ZodiacSign.pisces, 2, 19),
    (ZodiacSign.aries, 3, 21),
    (ZodiacSign.taurus, 4, 20),
    (ZodiacSign.gemini, 5, 21),
    (ZodiacSign.cancer, 6, 21),
    (ZodiacSign.leo, 7, 23),
    (ZodiacSign.virgo, 8, 23),
    (ZodiacSign.libra, 9, 23),
    (ZodiacSign.scorpio, 10, 23),
    (ZodiacSign.sagittarius, 11, 22),
    (ZodiacSign.capricorn, 12, 22),
]


def zodiac_sign_for_date(birth_date: date) -> ZodiacSign:
    month_day = (birth_date.month, birth_date.day)
    sign = ZodiacSign.capricorn  # covers Jan 1 - Jan 19
    for candidate_sign, month, day in _RANGE_STARTS:
        if month_day >= (month, day):
            sign = candidate_sign
        else:
            break
    return sign
