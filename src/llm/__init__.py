from src.llm.base import BaseLLMProvider
from src.llm.claude import ClaudeProvider
from src.llm.openai import OpenAIProvider


def create_llm(provider: str, api_key: str | None = None, base_url: str | None = None, model: str | None = None) -> BaseLLMProvider:
    """Factory function: create an LLM provider instance by name.

    Args:
        provider: 'claude' or 'openai'
        api_key: Optional API key (overrides environment variable)
        base_url: Optional custom API base URL (overrides environment variable)
        model: Optional model name (overrides provider default)
    """
    providers = {
        "claude": ClaudeProvider,
        "openai": OpenAIProvider,
    }
    cls = providers.get(provider)
    if not cls:
        raise ValueError(
            f"Unknown LLM provider: {provider}. " f"Choose from: {', '.join(providers)}"
        )
    return cls(api_key=api_key, base_url=base_url, model=model)
