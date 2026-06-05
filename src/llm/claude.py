from anthropic import Anthropic

from src.config import get_api_key, get_base_url, get_default_model
from src.llm.base import BaseLLMProvider

REQUEST_TIMEOUT = 120
MAX_RETRIES = 2


class ClaudeProvider(BaseLLMProvider):
    """LLM provider using Anthropic's Claude API."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None, model: str | None = None):
        key = get_api_key("claude", cli_value=api_key)
        url = get_base_url("claude", cli_value=base_url)
        client_kwargs = {"api_key": key, "timeout": REQUEST_TIMEOUT, "max_retries": MAX_RETRIES}
        if url:
            client_kwargs["base_url"] = url
        self._client = Anthropic(**client_kwargs)
        self._model = model or get_default_model("claude")

    @property
    def name(self) -> str:
        return "claude"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=16384,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        content = response.content[0].text
        return content.strip()
