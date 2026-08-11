from functools import lru_cache

from app.core.config import get_settings
from app.services.ai.provider import AIProvider


@lru_cache
def get_ai_provider() -> AIProvider:
    settings = get_settings()
    if settings.AI_PROVIDER == "openai":
        from app.services.ai.llm_provider import OpenAIProvider

        return OpenAIProvider()
    if settings.AI_PROVIDER == "anthropic":
        from app.services.ai.llm_provider import AnthropicProvider

        return AnthropicProvider()

    from app.services.ai.mock_provider import MockAIProvider

    return MockAIProvider()
