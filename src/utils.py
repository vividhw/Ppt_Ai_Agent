import re
import unicodedata


def detect_language(text: str) -> str:
    """Detect whether text is Chinese or English.

    Returns 'zh' if text contains Chinese characters, otherwise 'en'.
    """
    for char in text:
        if "一" <= char <= "鿿":
            return "zh"
    return "en"


def sanitize_filename(name: str) -> str:
    """Make a string safe to use as a filename.

    Removes or replaces characters that are invalid in Windows/Linux filenames.
    """
    # Characters not allowed in filenames
    forbidden = r'[<>:"/\\|?*]'
    name = re.sub(forbidden, "_", name)

    # Remove control characters
    name = "".join(ch for ch in name if not unicodedata.category(ch).startswith("C"))

    # Limit length
    if len(name) > 100:
        name = name[:100]

    # Strip whitespace and dots from ends
    name = name.strip(". ")

    if not name:
        name = "untitled"

    return name


def mask_api_key(key: str) -> str:
    """Mask an API key for safe logging, showing only first 4 and last 4 chars."""
    if not key or len(key) <= 8:
        return "****"
    return f"{key[:4]}****{key[-4:]}"


def truncate_text(text: str, max_length: int = 500) -> str:
    """Truncate text to max_length characters, adding '...' if truncated."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."
