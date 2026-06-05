import os
from dotenv import load_dotenv

load_dotenv()


def get_api_key(provider: str, cli_value: str | None = None) -> str:
    """Get API key for the given provider.

    Priority: CLI argument > environment variable > .env file
    """
    if cli_value:
        return cli_value

    env_map = {
        "claude": "ANTHROPIC_API_KEY",
        "openai": "OPENAI_API_KEY",
        "tavily": "TAVILY_API_KEY",
    }

    env_var = env_map.get(provider)
    if not env_var:
        raise ValueError(f"Unknown provider: {provider}")

    key = os.getenv(env_var, "")
    if not key:
        raise ValueError(
            f"API Key not found for {provider}. "
            f"Set the {env_var} environment variable, "
            f"create a .env file, or pass --api-key."
        )
    return key


def get_base_url(provider: str, cli_value: str | None = None) -> str:
    """Get custom Base URL for the given provider.

    Priority: CLI argument > environment variable > default (empty string).
    Returns empty string if no custom URL is set (SDK uses default).
    """
    if cli_value:
        return cli_value

    env_map = {
        "claude": "ANTHROPIC_BASE_URL",
        "openai": "OPENAI_BASE_URL",
    }

    env_var = env_map.get(provider, "")
    if env_var:
        return os.getenv(env_var, "")
    return ""


def get_default_model(provider: str) -> str:
    """Return the default model name for each provider.

    Priority: environment variable > hardcoded default.
    Set ANTHROPIC_MODEL or OPENAI_MODEL in .env to override.
    """
    env_map = {
        "claude": "ANTHROPIC_MODEL",
        "openai": "OPENAI_MODEL",
    }

    env_var = env_map.get(provider, "")
    if env_var:
        env_value = os.getenv(env_var, "")
        if env_value:
            return env_value

    hardcoded = {
        "claude": "claude-sonnet-4-20250514",
        "openai": "gpt-4o",
    }
    return hardcoded.get(provider, "claude-sonnet-4-20250514")
