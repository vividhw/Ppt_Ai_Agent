from abc import ABC, abstractmethod


class BaseLLMProvider(ABC):
    """Abstract base class for all LLM providers."""

    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Send prompts to the LLM and return the generated text."""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider name, e.g. 'claude' or 'openai'."""
        ...
