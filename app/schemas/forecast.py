from datetime import date

from pydantic import BaseModel, ConfigDict

from app.models.enums import ForecastCategory, PersonalizationConfidence
from app.models.forecast import DailyPersonalForecast


class ScoreBlockOut(BaseModel):
    score: int
    text: str


class DailyForecastOut(BaseModel):
    date: date
    personalized: bool
    summary: str
    love: ScoreBlockOut
    career: ScoreBlockOut
    money: ScoreBlockOut
    energy: ScoreBlockOut
    mood: ScoreBlockOut
    advice: str
    lucky_number: int
    lucky_color: str
    key_transits: list[dict]
    confidence: PersonalizationConfidence

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "date": "2026-08-12",
                "personalized": True,
                "summary": "Η Αφροδίτη βρίσκεται σήμερα σε αρμονικό τρίγωνο με τη φυσική σου θέση της Σελήνης.",
                "love": {"score": 82, "text": "Η σημερινή ενέργεια ευνοεί τις σχέσεις σου."},
                "career": {"score": 67, "text": "Καλή στιγμή για μικρές, οργανωτικές κινήσεις."},
                "money": {"score": 54, "text": "Τα οικονομικά σου παραμένουν σταθερά σήμερα."},
                "energy": {"score": 76, "text": "Νιώθεις γεμάτος/η ενέργεια σήμερα."},
                "mood": {"score": 71, "text": "Η διάθεσή σου είναι ανοδική σήμερα."},
                "advice": "Εκμεταλλέψου τη σημερινή ενέργεια για κάτι που σε ενθουσιάζει.",
                "lucky_number": 7,
                "lucky_color": "μπλε",
                "key_transits": [
                    {"body_a": "venus", "body_b": "moon", "aspect": "trine", "exact_angle": 118.6, "orb": 1.4}
                ],
                "confidence": "full",
            }
        }
    )

    @classmethod
    def from_model(cls, forecast: DailyPersonalForecast) -> "DailyForecastOut":
        def block(category: ForecastCategory) -> ScoreBlockOut:
            score = forecast.score(category)
            return ScoreBlockOut(score=score.score if score else 50, text=score.text if score else "")

        return cls(
            date=forecast.date,
            personalized=True,
            summary=forecast.summary,
            love=block(ForecastCategory.love),
            career=block(ForecastCategory.career),
            money=block(ForecastCategory.money),
            energy=block(ForecastCategory.energy),
            mood=block(ForecastCategory.mood),
            advice=forecast.advice,
            lucky_number=forecast.lucky_number,
            lucky_color=forecast.lucky_color,
            key_transits=forecast.key_transits,
            confidence=forecast.personalization_confidence,
        )
