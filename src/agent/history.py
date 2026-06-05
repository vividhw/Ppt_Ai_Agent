import json
import os
from datetime import datetime

HISTORY_DIR = "history"
HISTORY_FILE = os.path.join(HISTORY_DIR, "sessions.json")


def _ensure_dir():
    os.makedirs(HISTORY_DIR, exist_ok=True)


def load_history() -> list[dict]:
    """Load all past session records."""
    _ensure_dir()
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, IOError):
        return []


def save_history(topic: str, level: str, ppt_path: str):
    """Append a new session record to history."""
    _ensure_dir()
    sessions = load_history()
    sessions.append({
        "topic": topic,
        "level": level,
        "timestamp": datetime.now().isoformat(),
        "ppt_path": ppt_path,
    })
    # Keep only last 100 sessions
    if len(sessions) > 100:
        sessions = sessions[-100:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(sessions, f, ensure_ascii=False, indent=2)


def find_similar_topic(topic: str) -> dict | None:
    """Check if a similar topic exists in history.

    Simple keyword overlap match. Returns the most recent match, or None.
    """
    sessions = load_history()
    if not sessions:
        return None

    topic_lower = topic.lower()
    topic_chars = set(topic_lower)

    best = None
    best_score = 0

    for s in sessions:
        s_lower = s["topic"].lower()
        s_chars = set(s_lower)
        if not topic_chars or not s_chars:
            continue
        # Jaccard-like character overlap
        overlap = len(topic_chars & s_chars)
        union = len(topic_chars | s_chars)
        score = overlap / union if union > 0 else 0
        # Also check substring
        if topic_lower in s_lower or s_lower in topic_lower:
            score += 0.5
        if score > best_score:
            best_score = score
            best = s

    # Return only if reasonably similar (threshold)
    if best and best_score > 0.4:
        return best
    return None


def format_history_list(sessions: list[dict]) -> str:
    """Format history as a readable text block."""
    if not sessions:
        return "  No learning history yet."

    lines = []
    for i, s in enumerate(reversed(sessions), 1):
        lines.append(
            f"  {i}. [{s['level']:>12}] {s['topic']}\n"
            f"     {s['timestamp'][:10]}  |  {s['ppt_path']}"
        )
    return "\n".join(lines)
