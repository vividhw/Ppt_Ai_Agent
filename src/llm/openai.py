from openai import OpenAI

from src.config import get_api_key, get_base_url, get_default_model
from src.llm.base import BaseLLMProvider

REQUEST_TIMEOUT = 120
MAX_RETRIES = 2


class OpenAIProvider(BaseLLMProvider):
    """LLM provider using OpenAI's API (GPT-4o, etc.)."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None, model: str | None = None):
        key = get_api_key("openai", cli_value=api_key)
        url = get_base_url("openai", cli_value=base_url)
        client_kwargs = {"api_key": key, "timeout": REQUEST_TIMEOUT, "max_retries": MAX_RETRIES}
        if url:
            client_kwargs["base_url"] = url
        self._client = OpenAI(**client_kwargs)
        self._model = model or get_default_model("openai")

    @property
    def name(self) -> str:
        return "openai"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            max_tokens=16384,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = response.choices[0].message.content
        return content.strip() if content else ""
