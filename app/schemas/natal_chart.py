from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import AspectType, CelestialBody, PersonalizationConfidence, ZodiacSign
from app.models.natal_chart import NatalAspect, NatalChart, NatalPlanet


class NatalPlanetOut(BaseModel):
    body: CelestialBody
    sign: ZodiacSign
    degree_in_sign: float
    longitude: float
    house: int | None
    is_retrograde: bool

    model_config = ConfigDict(from_attributes=True)


class NatalAspectOut(BaseModel):
    body_a: CelestialBody
    body_b: CelestialBody
    aspect_type: AspectType
    exact_angle: float
    orb: float

    model_config = ConfigDict(from_attributes=True)


class NatalChartOut(BaseModel):
    ascendant_sign: ZodiacSign | None
    ascendant_degree: float | None
    midheaven_sign: ZodiacSign | None
    midheaven_degree: float | None
    house_system: str
    personalization_confidence: PersonalizationConfidence
    is_mock_data: bool
    calculated_at: datetime
    planets: list[NatalPlanetOut]
    aspects: list[NatalAspectOut]

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_model(cls, chart: NatalChart) -> "NatalChartOut":
        return cls(
            ascendant_sign=chart.ascendant_sign,
            ascendant_degree=chart.ascendant_degree,
            midheaven_sign=chart.midheaven_sign,
            midheaven_degree=chart.midheaven_degree,
            house_system=chart.house_system,
            personalization_confidence=chart.personalization_confidence,
            is_mock_data=chart.is_mock_data,
            calculated_at=chart.calculated_at,
            planets=[NatalPlanetOut.model_validate(p) for p in chart.planets],
            aspects=[NatalAspectOut.model_validate(a) for a in chart.aspects],
        )
