"""Deterministic dev/fallback GenericHoroscopeProvider — no external API,
no scraping. One deterministic pick per (date, sign) so the same day never
regenerates different content if the job reruns (idempotency), but
different days/signs get varied phrasing from a curated bank.
"""

from datetime import date

from app.models.enums import HoroscopePeriod, Language, ZodiacSign
from app.services.deterministic import pick_from
from app.services.generic_horoscope.provider import GenericHoroscopeProvider, GenericHoroscopeText

_PREDICTIONS = {
    Language.el: [
        "Η μέρα σου ευνοεί τις νέες αρχές — άφησε λίγο χώρο για αυθορμητισμό στο πρόγραμμά σου.",
        "Μπορεί να νιώσεις την ανάγκη να οργανώσεις κάτι που εκκρεμούσε καιρό. Είναι καλή στιγμή για αυτό.",
        "Οι σχέσεις σου βρίσκονται στο επίκεντρο σήμερα — μια ειλικρινή κουβέντα μπορεί να φέρει διαύγεια.",
        "Πρόσεξε ιδιαίτερα την ενέργειά σου σήμερα και μην παραλείψεις τη ξεκούραση.",
        "Είναι καλή στιγμή να εμπιστευτείς τη διαίσθησή σου σε μια απόφαση που σε απασχολεί.",
        "Η δημιουργικότητά σου είναι σε καλό σημείο — δώσε χρόνο σε κάτι που σε εμπνέει.",
    ],
    Language.en: [
        "Your day favors new beginnings — leave some room for spontaneity in your schedule.",
        "You may feel the need to organize something that's been pending for a while. It's a good moment for that.",
        "Your relationships take center stage today — an honest conversation could bring clarity.",
        "Pay extra attention to your energy today and don't skip rest.",
        "It's a good moment to trust your intuition on a decision that's been on your mind.",
        "Your creativity is in a good place — give time to something that inspires you.",
    ],
}

_SUMMARIES = {
    Language.el: [
        "Μια μέρα με ήπιο ρυθμό και ευκαιρίες για μικρές, ουσιαστικές κινήσεις.",
        "Η ενέργεια της ημέρας σε προσκαλεί να προσέξεις τις λεπτομέρειες.",
        "Μια μέρα που ευνοεί τη σύνδεση με τους ανθρώπους γύρω σου.",
    ],
    Language.en: [
        "A gently paced day with room for small, meaningful moves.",
        "Today's energy invites you to pay attention to the details.",
        "A day that favors connecting with the people around you.",
    ],
}

_TITLES = {
    Language.el: "Η πρόβλεψη της ημέρας",
    Language.en: "Today's horoscope",
}


class MockGenericHoroscopeProvider(GenericHoroscopeProvider):
    name = "mock"

    def get_horoscope(self, sign: ZodiacSign, period: HoroscopePeriod, language: Language) -> GenericHoroscopeText:
        today = date.today().isoformat()
        seed = f"{today}|{sign.value}|{period.value}|{language.value}"
        return GenericHoroscopeText(
            title=_TITLES[language],
            summary=pick_from(f"{seed}|summary", _SUMMARIES[language]),
            prediction=pick_from(f"{seed}|prediction", _PREDICTIONS[language]),
        )
