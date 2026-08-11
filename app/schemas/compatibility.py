from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.compatibility import CompatibilityReport
from app.models.enums import AspectType, CelestialBody, PersonalizationConfidence


class SynastryAspectOut(BaseModel):
    user_body: CelestialBody
    partner_body: CelestialBody
    aspect_type: AspectType
    orb: float

    model_config = ConfigDict(from_attributes=True)


class CompatibilityReportOut(BaseModel):
    partner_id: UUID
    overall_score: int
    love: int
    emotional: int
    communication: int
    sexual_chemistry: int
    long_term: int
    strengths: list[str]
    challenges: list[str]
    advice: str
    confidence: PersonalizationConfidence
    synastry_aspects: list[SynastryAspectOut]
    generated_at: datetime

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "partner_id": "5f8b8b3e-2b7a-4b8e-9b1a-6f6b8b3e2b7a",
                "overall_score": 87,
                "love": 91,
                "emotional": 85,
                "communication": 73,
                "sexual_chemistry": 92,
                "long_term": 81,
                "strengths": ["Υπάρχει φυσική ροή στην επικοινωνία σας."],
                "challenges": ["Μπορεί να διαφωνείτε στον τρόπο διαχείρισης συγκρούσεων."],
                "advice": "Η ειλικρινής επικοινωνία είναι το κλειδί για να χτίσετε κάτι σταθερό μαζί.",
                "confidence": "full",
                "synastry_aspects": [
                    {"user_body": "venus", "partner_body": "moon", "aspect_type": "trine", "orb": 2.1}
                ],
                "generated_at": "2026-08-12T00:15:00Z",
            }
        }
    )

    @classmethod
    def from_model(cls, report: CompatibilityReport) -> "CompatibilityReportOut":
        return cls(
            partner_id=report.partner_id,
            overall_score=report.overall_score,
            love=report.love_score,
            emotional=report.emotional_score,
            communication=report.communication_score,
            sexual_chemistry=report.sexual_chemistry_score,
            long_term=report.long_term_score,
            strengths=report.strengths,
            challenges=report.challenges,
            advice=report.advice,
            confidence=report.confidence,
            synastry_aspects=[SynastryAspectOut.model_validate(a) for a in report.synastry_aspects],
            generated_at=report.generated_at,
        )
