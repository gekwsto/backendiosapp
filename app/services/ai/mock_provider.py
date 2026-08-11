"""Deterministic, dependency-free AIProvider. Produces natural-sounding
Greek (default) or English text from the structured scores/aspects it's
given, without ever calling an external LLM — so the whole backend runs
and is testable with no AI_API_KEY configured.

Phrase choice is deterministic (seeded by the data itself via
app.services.deterministic), not random and not hardcoded to one fixed
sentence per tier — the same day's data always produces the same text,
but different days/users produce varied phrasing.
"""

from app.models.enums import AspectType, CelestialBody, ForecastCategory, Language
from app.services.ai.provider import AIProvider
from app.services.ai.models import CompatibilityContext, CompatibilityText, DailyForecastContext, DailyForecastText
from app.services.deterministic import pick_from

_BODY_NAMES = {
    Language.el: {
        CelestialBody.sun: "ο Ήλιος", CelestialBody.moon: "η Σελήνη", CelestialBody.mercury: "ο Ερμής",
        CelestialBody.venus: "η Αφροδίτη", CelestialBody.mars: "ο Άρης", CelestialBody.jupiter: "ο Δίας",
        CelestialBody.saturn: "ο Κρόνος", CelestialBody.uranus: "ο Ουρανός", CelestialBody.neptune: "ο Ποσειδώνας",
        CelestialBody.pluto: "ο Πλούτωνας",
    },
    Language.en: {
        CelestialBody.sun: "the Sun", CelestialBody.moon: "the Moon", CelestialBody.mercury: "Mercury",
        CelestialBody.venus: "Venus", CelestialBody.mars: "Mars", CelestialBody.jupiter: "Jupiter",
        CelestialBody.saturn: "Saturn", CelestialBody.uranus: "Uranus", CelestialBody.neptune: "Neptune",
        CelestialBody.pluto: "Pluto",
    },
}

# Genitive form (no article) — only for referring to a *natal* placement in
# Greek ("η θέση του Δία", not the nominative "ο Δίας"). Kept separate from
# _BODY_NAMES so that dict can stay nominative-with-article for every other
# use without one form leaking into the other.
_BODY_NAMES_GENITIVE_EL = {
    CelestialBody.sun: "του Ήλιου", CelestialBody.moon: "της Σελήνης", CelestialBody.mercury: "του Ερμή",
    CelestialBody.venus: "της Αφροδίτης", CelestialBody.mars: "του Άρη", CelestialBody.jupiter: "του Δία",
    CelestialBody.saturn: "του Κρόνου", CelestialBody.uranus: "του Ουρανού", CelestialBody.neptune: "του Ποσειδώνα",
    CelestialBody.pluto: "του Πλούτωνα",
}

_ASPECT_PHRASES = {
    Language.el: {
        AspectType.trine: "σε αρμονικό τρίγωνο με",
        AspectType.sextile: "σε ευνοϊκό εξάγωνο με",
        AspectType.conjunction: "σε σύνοδο με",
        AspectType.square: "σε τετράγωνο με",
        AspectType.opposition: "σε αντίθεση με",
    },
    Language.en: {
        AspectType.trine: "in a harmonious trine with",
        AspectType.sextile: "in a favorable sextile with",
        AspectType.conjunction: "in conjunction with",
        AspectType.square: "in a square with",
        AspectType.opposition: "in opposition to",
    },
}

_CATEGORY_LABEL_EL = {
    ForecastCategory.love: "στα συναισθηματικά", ForecastCategory.career: "στην καριέρα",
    ForecastCategory.money: "στα οικονομικά", ForecastCategory.energy: "στην ενέργεια",
    ForecastCategory.mood: "στη διάθεση",
}

# tier -> phrase templates. {area} filled in for category texts where relevant.
_CATEGORY_PHRASES = {
    Language.el: {
        ForecastCategory.love: {
            "high": [
                "Η σημερινή ενέργεια ευνοεί τις σχέσεις σου — μπορεί να νιώσεις πιο κοντά σε κάποιον σημαντικό.",
                "Είναι καλή στιγμή να ανοιχτείς συναισθηματικά, η επικοινωνία με τους αγαπημένους σου ρέει εύκολα.",
            ],
            "mid": [
                "Τα συναισθηματικά σου κυμαίνονται ήπια σήμερα, χωρίς ιδιαίτερες εντάσεις ή εκπλήξεις.",
                "Μπορεί να νιώσεις μια ουδέτερη διάθεση στις σχέσεις σου — τίποτα που να χρειάζεται ιδιαίτερη προσοχή.",
            ],
            "low": [
                "Πρόσεξε ιδιαίτερα τον τόνο σου σε συζητήσεις με σημαντικά πρόσωπα σήμερα.",
                "Μπορεί να νιώσεις μικρές τριβές στις σχέσεις σου — δώσε χώρο πριν αντιδράσεις.",
            ],
        },
        ForecastCategory.career: {
            "high": [
                "Είναι καλή στιγμή να προτείνεις ιδέες στη δουλειά — βρίσκεις ακροατήριο πρόθυμο να σε στηρίξει.",
                "Η σημερινή ενέργεια ευνοεί την επαγγελματική σου πρόοδο, ειδικά ό,τι απαιτεί πρωτοβουλία.",
            ],
            "mid": [
                "Η μέρα κυλάει σταθερά στα επαγγελματικά, χωρίς ιδιαίτερες ανατροπές.",
                "Καλή στιγμή για οργανωτικές δουλειές παρά για μεγάλες αποφάσεις.",
            ],
            "low": [
                "Πρόσεξε ιδιαίτερα τις λεπτομέρειες σε επαγγελματικά θέματα σήμερα — αποφάσεις γίνονται πιο αργά καλά.",
                "Μπορεί να νιώσεις εμπόδια στη δουλειά· η υπομονή σε βοηθά περισσότερο από τη βιασύνη.",
            ],
        },
        ForecastCategory.money: {
            "high": [
                "Η σημερινή ενέργεια ευνοεί τα οικονομικά σου σχέδια — καλή στιγμή για μια σκεπτόμενη κίνηση.",
                "Μπορεί να δεις μια ευκαιρία που αξίζει να εξετάσεις πιο προσεκτικά.",
            ],
            "mid": [
                "Τα οικονομικά σου παραμένουν σταθερά σήμερα, χωρίς ιδιαίτερες μεταβολές.",
                "Καλή μέρα για έναν ήρεμο απολογισμό παρά για μεγάλες κινήσεις.",
            ],
            "low": [
                "Πρόσεξε ιδιαίτερα τα έξοδα σήμερα, μια βιαστική απόφαση μπορεί να σου κοστίσει.",
                "Καλό είναι να αναβάλεις σημαντικές οικονομικές αποφάσεις για μια πιο ήρεμη μέρα.",
            ],
        },
        ForecastCategory.energy: {
            "high": [
                "Νιώθεις γεμάτος/η ενέργεια σήμερα — καλή στιγμή να κινητοποιηθείς σε κάτι που σε ενθουσιάζει.",
                "Η ζωτικότητά σου είναι αυξημένη, εκμεταλλέψου την για κάτι που έχεις αναβάλει.",
            ],
            "mid": [
                "Η ενέργειά σου είναι σε σταθερά επίπεδα σήμερα — ούτε ξεχείλισμα, ούτε κόπωση.",
                "Μια ήρεμη μέρα σε επίπεδο ζωτικότητας, καλή για ρουτίνα παρά για εντάσεις.",
            ],
            "low": [
                "Πρόσεξε ιδιαίτερα την κούρασή σου σήμερα — δώσε χρόνο για ξεκούραση αν νιώσεις την ανάγκη.",
                "Μπορεί να νιώσεις πιο αργός/ή από το συνηθισμένο· μην πιέζεσαι υπερβολικά.",
            ],
        },
        ForecastCategory.mood: {
            "high": [
                "Η διάθεσή σου είναι ανοδική σήμερα — μπορεί να νιώσεις πιο ανάλαφρος/η και θετικός/ή.",
                "Είναι καλή στιγμή να απολαύσεις τη μέρα σου, η διάθεση σε ευνοεί.",
            ],
            "mid": [
                "Η διάθεσή σου κυμαίνεται ήπια σήμερα, χωρίς μεγάλες μεταπτώσεις.",
                "Μια σχετικά ουδέτερη μέρα συναισθηματικά — τίποτα ιδιαίτερο να σε απασχολήσει.",
            ],
            "low": [
                "Πρόσεξε ιδιαίτερα τη διάθεσή σου σήμερα, μπορεί να νιώσεις πιο ευαίσθητος/η από το συνηθισμένο.",
                "Μπορεί να νιώσεις μια ελαφριά μελαγχολία· δώσε στον εαυτό σου λίγο χώρο.",
            ],
        },
    },
    Language.en: {
        ForecastCategory.love: {
            "high": [
                "Today's energy favors your relationships — you may feel closer to someone important.",
                "It's a good moment to open up emotionally; communication with loved ones flows easily.",
            ],
            "mid": [
                "Your emotional life moves gently today, without particular tension or surprises.",
                "You may feel a neutral mood in your relationships — nothing that needs special attention.",
            ],
            "low": [
                "Pay extra attention to your tone in conversations with important people today.",
                "You may feel small friction in your relationships — give it space before reacting.",
            ],
        },
        ForecastCategory.career: {
            "high": [
                "It's a good moment to pitch ideas at work — you'll find an audience willing to back you.",
                "Today's energy favors your professional progress, especially anything that needs initiative.",
            ],
            "mid": [
                "The day moves steadily at work, without major turns.",
                "A good moment for organizing rather than big decisions.",
            ],
            "low": [
                "Pay extra attention to the details in work matters today — decisions are better made slowly.",
                "You may feel obstacles at work; patience helps more than rushing.",
            ],
        },
        ForecastCategory.money: {
            "high": [
                "Today's energy favors your financial plans — a good moment for a well-thought-out move.",
                "You may spot an opportunity worth examining more closely.",
            ],
            "mid": [
                "Your finances stay steady today, without major shifts.",
                "A good day for a calm review rather than big moves.",
            ],
            "low": [
                "Pay extra attention to spending today — a rushed decision could cost you.",
                "It's best to postpone major financial decisions for a calmer day.",
            ],
        },
        ForecastCategory.energy: {
            "high": [
                "You feel full of energy today — a good moment to act on something that excites you.",
                "Your vitality is boosted, put it toward something you've been postponing.",
            ],
            "mid": [
                "Your energy is at a steady level today — neither overflowing nor drained.",
                "A calm day for vitality, better for routine than for pushing hard.",
            ],
            "low": [
                "Pay extra attention to fatigue today — give yourself time to rest if you feel the need.",
                "You may feel slower than usual; don't push yourself too hard.",
            ],
        },
        ForecastCategory.mood: {
            "high": [
                "Your mood is on the rise today — you may feel lighter and more positive.",
                "It's a good moment to enjoy your day; the mood favors you.",
            ],
            "mid": [
                "Your mood moves gently today, without big swings.",
                "A fairly neutral day emotionally — nothing particular to worry about.",
            ],
            "low": [
                "Pay extra attention to your mood today, you may feel more sensitive than usual.",
                "You may feel a light heaviness; give yourself some space.",
            ],
        },
    },
}

_ADVICE = {
    Language.el: {
        "high": [
            "Εκμεταλλέψου τη σημερινή ενέργεια για κάτι που σε ενθουσιάζει — η μέρα σε ευνοεί.",
            "Είναι καλή στιγμή να κάνεις το πρώτο βήμα σε κάτι που σκεφτόσουν καιρό.",
        ],
        "mid": [
            "Μια ήρεμη μέρα για να προχωρήσεις σταθερά στα σχέδιά σου, χωρίς βιασύνη.",
            "Καλή στιγμή για μικρές, καθημερινές νίκες παρά για μεγάλες αποφάσεις.",
        ],
        "low": [
            "Πρόσεξε ιδιαίτερα τις αντιδράσεις σου σήμερα και δώσε στον εαυτό σου χρόνο πριν αποφασίσεις.",
            "Μια μέρα που ζητά υπομονή — μην πιέζεσαι να τα λύσεις όλα σήμερα.",
        ],
    },
    Language.en: {
        "high": [
            "Make the most of today's energy for something that excites you — the day favors you.",
            "It's a good moment to take the first step on something you've been considering.",
        ],
        "mid": [
            "A calm day to move steadily on your plans, without rushing.",
            "A good moment for small, everyday wins rather than big decisions.",
        ],
        "low": [
            "Pay extra attention to your reactions today and give yourself time before deciding.",
            "A day that calls for patience — don't push yourself to solve everything today.",
        ],
    },
}


def _tier(score: int) -> str:
    if score >= 65:
        return "high"
    if score >= 40:
        return "mid"
    return "low"


class MockAIProvider(AIProvider):
    name = "mock"

    def generate_daily_forecast(self, context: DailyForecastContext, language: Language) -> DailyForecastText:
        category_texts = {}
        for category, score in context.scores.items():
            tier = _tier(score)
            phrases = _CATEGORY_PHRASES[language][category][tier]
            seed = f"{context.date_iso}|{context.zodiac_sign.value}|{category.value}|{score}"
            category_texts[category] = pick_from(seed, phrases)

        average_score = sum(context.scores.values()) / max(1, len(context.scores))
        overall_tier = _tier(round(average_score))
        advice_seed = f"{context.date_iso}|{context.zodiac_sign.value}|advice"
        advice = pick_from(advice_seed, _ADVICE[language][overall_tier])

        summary = self._summary(context, language)
        return DailyForecastText(summary=summary, advice=advice, category_texts=category_texts)

    def _summary(self, context: DailyForecastContext, language: Language) -> str:
        if not context.key_transits:
            return (
                "Μια ήρεμη μέρα χωρίς ιδιαίτερα σημαντικές πλανητικές όψεις για εσένα σήμερα."
                if language == Language.el
                else "A calm day with no particularly notable planetary aspects for you today."
            )

        top = min(context.key_transits, key=lambda t: t["orb"])
        aspect_type = AspectType(top["aspect"])
        transiting_body = CelestialBody(top["body_a"])
        natal_body = CelestialBody(top["body_b"])

        names = _BODY_NAMES[language]
        phrase = _ASPECT_PHRASES[language][aspect_type]

        if language == Language.el:
            return (
                f"{names[transiting_body]} βρίσκεται σήμερα {phrase} τη γεννητική θέση "
                f"{_BODY_NAMES_GENITIVE_EL[natal_body]}, επηρεάζοντας ήπια τη διάθεση της ημέρας."
            )
        return f"{names[transiting_body]} is today {phrase} your natal {names[natal_body]}, gently coloring the tone of the day."

    def generate_compatibility_report(self, context: CompatibilityContext, language: Language) -> CompatibilityText:
        overall = context.scores.get("overall_score", 50)
        tier = _tier(overall)

        if language == Language.el:
            strengths_bank = [
                "Υπάρχει φυσική ροή στην επικοινωνία σας.",
                "Μοιράζεστε παρόμοιο ρυθμό ζωής, κάτι που φέρνει σταθερότητα.",
                "Η έλξη ανάμεσά σας παραμένει ζωντανή.",
                "Καταλαβαίνετε διαισθητικά τις ανάγκες ο ένας του άλλου.",
            ]
            challenges_bank = [
                "Μπορεί να διαφωνείτε στον τρόπο διαχείρισης συγκρούσεων.",
                "Οι διαφορετικοί ρυθμοί σας μπορεί περιστασιακά να δημιουργούν τριβές.",
                "Χρειάζεται προσπάθεια και από τους δύο για να συντονίσετε προσδοκίες.",
            ]
            advice_bank = [
                "Η ειλικρινής επικοινωνία είναι το κλειδί για να χτίσετε κάτι σταθερό μαζί.",
                "Δώστε χώρο ο ένας στον άλλο για να εκφράσετε διαφορετικές ανάγκες, χωρίς κριτική.",
            ]
            key_message_bank = {
                "high": "Ο συνδυασμός σας έχει πραγματικά δυνατά σημεία — χτίστε πάνω σε αυτά.",
                "mid": "Μια σχέση με σταθερές βάσεις, που χρειάζεται συνειδητή προσπάθεια για να ανθίσει.",
                "low": "Η σχέση αυτή απαιτεί υπομονή και κατανόηση και από τις δύο πλευρές.",
            }
        else:
            strengths_bank = [
                "There's a natural flow in how you communicate.",
                "You share a similar pace of life, which brings stability.",
                "The attraction between you stays alive.",
                "You intuitively understand each other's needs.",
            ]
            challenges_bank = [
                "You may disagree on how to handle conflict.",
                "Your differing paces may occasionally create friction.",
                "It takes effort from both of you to align expectations.",
            ]
            advice_bank = [
                "Honest communication is the key to building something stable together.",
                "Give each other room to express different needs, without judgment.",
            ]
            key_message_bank = {
                "high": "Your combination has real strengths — build on them.",
                "mid": "A relationship with a stable foundation that needs conscious effort to bloom.",
                "low": "This relationship calls for patience and understanding from both sides.",
            }

        seed_base = f"{context.user_sign.value}|{context.partner_sign.value}"
        strengths = [
            pick_from(f"{seed_base}|strength|{i}", strengths_bank) for i in range(2)
        ]
        challenges = [pick_from(f"{seed_base}|challenge|{i}", challenges_bank) for i in range(1)]
        advice = pick_from(f"{seed_base}|advice", advice_bank)
        key_message = key_message_bank[tier]

        return CompatibilityText(
            strengths=list(dict.fromkeys(strengths)),
            challenges=list(dict.fromkeys(challenges)),
            advice=advice,
            key_message=key_message,
        )
