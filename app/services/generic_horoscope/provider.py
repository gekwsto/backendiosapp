"""GenericHoroscopeProvider: the FREE, non-personalized horoscope source.

Deliberately isolated from everything else — the iOS app never calls this
(or any external horoscope source) directly; only our backend does, and
only the nightly job calls it, once per sign per day. See app.jobs.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.models.enums import HoroscopePeriod, Language, ZodiacSign


@dataclass(frozen=True)
class GenericHoroscopeText:
    title: str
    summary: str
    prediction: str


class GenericHoroscopeProvider(ABC):
    name: str

    @abstractmethod
    def get_horoscope(self, sign: ZodiacSign, period: HoroscopePeriod, language: Language) -> GenericHoroscopeText:
        raise NotImplementedError
