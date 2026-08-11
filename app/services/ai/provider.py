"""The AIProvider abstraction: turns already-calculated structured
astrology data into human-readable text. No provider here — mock, OpenAI,
Anthropic, or a future local LLM — is allowed to decide a score or invent
an aspect; see app.services.ai.models for exactly what's handed in.
"""

from abc import ABC, abstractmethod

from app.models.enums import Language
from app.services.ai.models import CompatibilityContext, CompatibilityText, DailyForecastContext, DailyForecastText


class AIProvider(ABC):
    name: str

    @abstractmethod
    def generate_daily_forecast(self, context: DailyForecastContext, language: Language) -> DailyForecastText:
        raise NotImplementedError

    @abstractmethod
    def generate_compatibility_report(self, context: CompatibilityContext, language: Language) -> CompatibilityText:
        raise NotImplementedError
