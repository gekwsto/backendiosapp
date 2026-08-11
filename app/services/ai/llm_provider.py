"""Real-LLM AIProvider implementations (OpenAI, Anthropic).

Both share the same shape: build a prompt that contains ONLY the
structured astrology data already calculated by
app.services.astrology (scores, transits, aspects) — never raw user PII
beyond a zodiac sign — and ask the model to write short, warm Greek/English
copy about it. The system prompt explicitly forbids inventing planetary
positions or aspects; the model is a writer, not a calculator.

These are minimal, functional implementations meant to be validated against
a real API key before production use (response parsing is intentionally
forgiving — see `_extract_json`). For local development without any key,
use AI_PROVIDER=mock instead (app.services.ai.mock_provider).
"""

import json
import logging

import httpx

from app.core.config import get_settings
from app.models.enums import ForecastCategory, Language
from app.services.ai.models import CompatibilityContext, CompatibilityText, DailyForecastContext, DailyForecastText
from app.services.ai.provider import AIProvider

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You are a warm, modern astrology writer for a Greek astrology app. You will be given "
    "ONLY already-calculated astrological data (scores 0-100, real planetary aspects). "
    "Never invent planets, aspects, or positions beyond what's given. Never state predictions "
    "as absolute certainty (avoid 'θα συμβεί σίγουρα' style phrasing) — use hedged, warm "
    "language such as 'Η σημερινή ενέργεια ευνοεί...', 'Μπορεί να νιώσεις...', 'Είναι καλή "
    "στιγμή να...', 'Πρόσεξε ιδιαίτερα...'. Respond ONLY with a single JSON object matching "
    "the schema described in the user message, no markdown fences, no commentary."
)


def _extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text)


class _BaseLLMForecastPrompting:
    def _forecast_prompt(self, context: DailyForecastContext, language: Language) -> str:
        payload = {
            "language": language.value,
            "zodiac_sign": context.zodiac_sign.value,
            "moon_sign": context.moon_sign.value if context.moon_sign else None,
            "ascendant_sign": context.ascendant_sign.value if context.ascendant_sign else None,
            "confidence": context.confidence.value,
            "scores": {k.value: v for k, v in context.scores.items()},
            "key_transits": context.key_transits,
        }
        schema = (
            '{"summary": str, "advice": str, "category_texts": '
            '{"love": str, "career": str, "money": str, "energy": str, "mood": str}}'
        )
        return (
            f"Astrology data (JSON): {json.dumps(payload, ensure_ascii=False)}\n\n"
            f"Write in language '{language.value}'. Respond with JSON matching schema: {schema}"
        )

    def _compatibility_prompt(self, context: CompatibilityContext, language: Language) -> str:
        payload = {
            "language": language.value,
            "user_sign": context.user_sign.value,
            "partner_sign": context.partner_sign.value,
            "confidence": context.confidence.value,
            "scores": context.scores,
            "synastry_aspects": context.synastry_aspects,
        }
        schema = '{"strengths": [str], "challenges": [str], "advice": str, "key_message": str}'
        return (
            f"Synastry data (JSON): {json.dumps(payload, ensure_ascii=False)}\n\n"
            f"Write in language '{language.value}'. Respond with JSON matching schema: {schema}"
        )

    def _parse_forecast(self, raw_text: str) -> DailyForecastText:
        data = _extract_json(raw_text)
        category_texts = {ForecastCategory(k): v for k, v in data["category_texts"].items()}
        return DailyForecastText(summary=data["summary"], advice=data["advice"], category_texts=category_texts)

    def _parse_compatibility(self, raw_text: str) -> CompatibilityText:
        data = _extract_json(raw_text)
        return CompatibilityText(
            strengths=data["strengths"], challenges=data["challenges"],
            advice=data["advice"], key_message=data["key_message"],
        )


class OpenAIProvider(_BaseLLMForecastPrompting, AIProvider):
    name = "openai"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.AI_API_KEY:
            raise RuntimeError("AI_PROVIDER=openai requires AI_API_KEY to be set.")
        self._api_key = settings.AI_API_KEY
        self._model = settings.AI_MODEL

    def _complete(self, user_prompt: str) -> str:
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "model": self._model,
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.7,
                "response_format": {"type": "json_object"},
            },
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    def generate_daily_forecast(self, context: DailyForecastContext, language: Language) -> DailyForecastText:
        return self._parse_forecast(self._complete(self._forecast_prompt(context, language)))

    def generate_compatibility_report(self, context: CompatibilityContext, language: Language) -> CompatibilityText:
        return self._parse_compatibility(self._complete(self._compatibility_prompt(context, language)))


class AnthropicProvider(_BaseLLMForecastPrompting, AIProvider):
    name = "anthropic"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.AI_API_KEY:
            raise RuntimeError("AI_PROVIDER=anthropic requires AI_API_KEY to be set.")
        self._api_key = settings.AI_API_KEY
        self._model = settings.AI_MODEL

    def _complete(self, user_prompt: str) -> str:
        response = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self._api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self._model,
                "max_tokens": 1024,
                "system": _SYSTEM_PROMPT,
                "messages": [{"role": "user", "content": user_prompt}],
            },
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()["content"][0]["text"]

    def generate_daily_forecast(self, context: DailyForecastContext, language: Language) -> DailyForecastText:
        return self._parse_forecast(self._complete(self._forecast_prompt(context, language)))

    def generate_compatibility_report(self, context: CompatibilityContext, language: Language) -> CompatibilityText:
        return self._parse_compatibility(self._complete(self._compatibility_prompt(context, language)))
