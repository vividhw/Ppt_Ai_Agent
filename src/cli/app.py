import argparse
import os
import sys

from src.agent.orchestrator import run_pipeline, run_pipeline_from_url
from src.agent.history import (
    load_history,
    save_history,
    find_similar_topic,
    format_history_list,
)
from src.content.fetcher import extract_content
from src.config import get_api_key, get_default_model
from src.utils import mask_api_key


def _detect_available_providers() -> dict[str, bool]:
    """Check which LLM providers have API keys configured.

    Returns dict like {'claude': True, 'openai': False}.
    """
    available = {}
    for provider in ("claude", "openai"):
        try:
            get_api_key(provider)
            available[provider] = True
        except ValueError:
            available[provider] = False
    return available


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="learning",
        description="AI Learning PPT Agent - search, organize, and generate study slides",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  learning
  learning --topic "Machine Learning basics" --level beginner
  learning --topic "Quantum Computing" --level advanced --provider openai
  learning --topic "Python data analysis" --search tavily
        """,
    )

    parser.add_argument(
        "--topic", "-t",
        type=str,
        help="The topic you want to learn about (skips interactive mode)",
    )
    parser.add_argument(
        "--level", "-l",
        type=str,
        choices=["beginner", "intermediate", "advanced"],
        default="beginner",
        help="Your knowledge level (default: beginner)",
    )
    parser.add_argument(
        "--provider", "-p",
        type=str,
        choices=["claude", "openai"],
        default="claude",
        help="LLM provider to use (default: claude)",
    )
    parser.add_argument(
        "--search", "-s",
        type=str,
        choices=["duckduckgo", "tavily"],
        default="duckduckgo",
        help="Search engine to use (default: duckduckgo)",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Custom output path for the PPT file",
    )
    parser.add_argument(
        "--api-key", "-k",
        type=str,
        help="API key for the LLM provider (not recommended; use env var instead)",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        help="Custom API base URL (for proxies, DeepSeek, Qwen, etc.)",
    )
    parser.add_argument(
        "--model", "-m",
        type=str,
        help="Model name (e.g. deepseek-v4-pro, gpt-4o). Uses provider default if not set.",
    )
    parser.add_argument(
        "--max-slides",
        type=int,
        default=12,
        help="Maximum number of slides (default: 12)",
    )

    return parser


def _banner():
    print()
    print("=" * 54)
    print("    AI Learning PPT Agent")
    print("    Type :help for commands, :quit to exit")
    print("=" * 54)


def _show_help():
    print()
    print("  Commands:")
    print("    <topic>       Enter a topic to generate a learning PPT")
    print("    <URL>         Paste a webpage or YouTube link to summarize it into a PPT")
    print("    :settings     View or change current settings")
    print("    :history      View past learning sessions")
    print("    :help         Show this help message")
    print("    :quit / :q    Exit the agent")
    print()
    print("  Knowledge levels:")
    print("    1. Beginner     - No prior knowledge, start from scratch")
    print("    2. Intermediate - Some foundation, want to go deeper")
    print("    3. Advanced     - Experienced, want cutting-edge depth")
    print()


def _is_url(text: str) -> bool:
    """Check if user input looks like a URL."""
    return text.startswith("http://") or text.startswith("https://")


def _run_url_mode(url: str, settings: dict):
    """Extract content from URL and generate a summary PPT."""
    print()
    print(f"  URL      : {url}")
    print(f"  Level    : {settings['level']}")
    print(f"  LLM      : {settings['provider']}")
    print()

    # Step 1: Extract content
    print("  Extracting content from URL ...")
    content = extract_content(url)
    print(f"  Source   : {content.source_type}")
    print(f"  Title    : {content.title}")
    print(f"  Text length: {len(content.text)} chars")
    print()

    # Step 2: Generate PPT
    print("  Generating PPT from content ...")
    output_path = run_pipeline_from_url(
        content_text=content.text,
        content_title=content.title,
        source_type=content.source_type,
        level=settings["level"],
        provider=settings["provider"],
        api_key=settings.get("api_key"),
        base_url=settings.get("base_url"),
        model=settings.get("model"),
    )

    return output_path


def _show_settings(settings: dict):
    print()
    print(f"  Level    : {settings['level']}")
    print(f"  LLM      : {settings['provider']}")
    print(f"  Search   : {settings['search']}")
    if settings.get("model"):
        print(f"  Model    : {settings['model']}")
    if settings.get("base_url"):
        print(f"  Base URL : {settings['base_url']}")
    print()

    print("  Change a setting? Type the name to change, or Enter to keep:")
    print("    level / provider / search / model / baseurl")
    choice = input("  > ").strip().lower()
    if choice == "level":
        print("    1. Beginner  2. Intermediate  3. Advanced")
        lv = input("    Choose (1/2/3): ").strip()
        level_map = {"1": "beginner", "2": "intermediate", "3": "advanced"}
        if lv in level_map:
            settings["level"] = level_map[lv]
            print(f"    Level set to: {settings['level']}")
    elif choice == "provider":
        pv = input("    Provider (claude/openai): ").strip().lower()
        if pv in ("claude", "openai"):
            settings["provider"] = pv
            print(f"    Provider set to: {settings['provider']}")
    elif choice == "search":
        sv = input("    Search engine (duckduckgo/tavily): ").strip().lower()
        if sv in ("duckduckgo", "tavily"):
            settings["search"] = sv
            print(f"    Search set to: {settings['search']}")
    elif choice == "model":
        mv = input("    Model name: ").strip()
        if mv:
            settings["model"] = mv
            print(f"    Model set to: {settings['model']}")
    elif choice == "baseurl":
        bv = input("    Base URL: ").strip()
        if bv:
            settings["base_url"] = bv
            print(f"    Base URL set to: {settings['base_url']}")


def _show_history():
    sessions = load_history()
    if not sessions:
        print("\n  No learning history yet.\n")
        return
    print()
    print(format_history_list(sessions))


def _run_single_topic(topic: str, settings: dict):
    """Run the pipeline for one topic, return the output path."""
    print()
    print(f"  Topic    : {topic}")
    print(f"  Level    : {settings['level']}")
    print(f"  LLM      : {settings['provider']}")
    print(f"  Search   : {settings['search']}")
    if settings.get("model"):
        print(f"  Model    : {settings['model']}")
    if settings.get("base_url"):
        print(f"  Base URL : {settings['base_url']}")
    print()
    print("  Working... this may take 1-2 minutes.")
    print()

    # Check history for similar topics
    similar = find_similar_topic(topic)
    prior_context = ""
    if similar:
        print(f"  [Memory] You studied \"{similar['topic']}\" before at {similar['level']} level.")
        print(f"           Generated on {similar['timestamp'][:10]}, file: {similar['ppt_path']}")
        suggested = _suggest_upgrade(similar['level'])
        if suggested and suggested != settings['level']:
            print(f"           Suggest upgrading from {similar['level']} to {suggested} this time?")
            answer = input(f"           Change level to {suggested}? (y/n) [y]: ").strip().lower()
            if answer != "n":
                settings['level'] = suggested
                print(f"           Level updated to: {suggested}")
        prior_context = (
            f"\n\n[PRIOR LEARNING CONTEXT]\n"
            f"The user previously studied this related topic at {similar['level']} level on {similar['timestamp'][:10]}. "
            f"Build upon that foundation. Go deeper this time.\n"
        )

    output_path = run_pipeline(
        topic=topic,
        level=settings["level"],
        provider=settings["provider"],
        search_engine=settings["search"],
        api_key=settings.get("api_key"),
        base_url=settings.get("base_url"),
        model=settings.get("model"),
        prior_context=prior_context,
    )

    return output_path


def _suggest_upgrade(previous_level: str) -> str | None:
    """Suggest a higher knowledge level based on previous study."""
    order = {"beginner": 0, "intermediate": 1, "advanced": 2}
    reverse = {0: "beginner", 1: "intermediate", 2: "advanced"}
    prev = order.get(previous_level, 0)
    if prev < 2:
        return reverse[prev + 1]
    return None


def _interactive_loop(settings: dict, args):
    """Main interactive loop: keep asking for topics until user quits."""
    sessions = load_history()
    print(f"  Loaded {len(sessions)} past session(s) from memory.")

    while True:
        print()
        topic = input("  What do you want to learn? > ").strip()

        if not topic:
            continue

        # Commands
        if topic in (":quit", ":q", "quit", "exit"):
            print("\n  Goodbye!")
            break
        elif topic == ":help":
            _show_help()
            continue
        elif topic == ":settings":
            _show_settings(settings)
            continue
        elif topic == ":history":
            _show_history()
            continue

        # URL mode
        if _is_url(topic):
            try:
                output_path = _run_url_mode(topic, settings)
            except ValueError as e:
                print(f"\n  URL extraction error: {e}")
                continue
            except Exception as e:
                print(f"\n  Error: {e}")
                print("  Try again with a different URL.")
                continue

            save_history(f"[URL] {topic}", settings["level"], output_path)
            print()
            print("  " + "=" * 50)
            print(f"  PPT generated successfully!")
            print(f"  File: {output_path}")
            print("  " + "=" * 50)
            print(f"  (Session saved to memory. Type :history to view all.)")
            continue

        # Topic mode
        try:
            output_path = _run_single_topic(topic, settings)
        except ValueError as e:
            print(f"\n  Configuration error: {e}")
            print("  Tips:")
            print("    - Create a .env file based on .env.example")
            print("    - Set environment variables: ANTHROPIC_API_KEY / OPENAI_API_KEY")
            print("    - Or pass --api-key when launching")
            continue
        except Exception as e:
            print(f"\n  Error: {e}")
            print("  Try again with a different topic.")
            continue

        # Custom output path
        if args.output:
            import shutil
            os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
            shutil.move(output_path, args.output)
            output_path = args.output

        # Save to history
        save_history(topic, settings["level"], output_path)

        print()
        print("  " + "=" * 50)
        print(f"  PPT generated successfully!")
        print(f"  File: {output_path}")
        print("  " + "=" * 50)
        print(f"  (Session saved to memory. Type :history to view all.)")


def _initial_setup(settings: dict):
    """First-time setup: auto-detect provider/model, ask for level only."""
    print()
    print("  Detecting configuration from .env ...")
    available = _detect_available_providers()

    # Auto-pick provider
    if not available.get("claude") and not available.get("openai"):
        print("  [WARNING] No API key found. Set OPENAI_API_KEY or ANTHROPIC_API_KEY in .env")
        print()
        return

    # Use what's available (prefer openai if both set and user didn't specify)
    if available.get("openai") and not available.get("claude"):
        settings["provider"] = "openai"
    elif available.get("claude") and not available.get("openai"):
        settings["provider"] = "claude"

    # Auto-pick model from env
    try:
        default_model = get_default_model(settings["provider"])
        settings["model"] = settings.get("model") or default_model
    except Exception:
        pass

    print(f"  Provider : {settings['provider']} (auto-detected)")
    print(f"  Model    : {settings.get('model', 'default')}")

    # Ask for level
    print()
    print("  Your knowledge level:")
    print("    1. Beginner     - No prior knowledge, start from scratch")
    print("    2. Intermediate - Some foundation, want to go deeper")
    print("    3. Advanced     - Experienced, want cutting-edge depth")
    choice = input("  Choose (1/2/3) [1]: ").strip()
    level_map = {"1": "beginner", "2": "intermediate", "3": "advanced"}
    if choice in level_map:
        settings["level"] = level_map[choice]
    print(f"  Level set to: {settings['level']}")


def main():
    parser = _build_parser()
    args = parser.parse_args()

    # Collect initial settings
    settings = {
        "level": args.level,
        "provider": args.provider,
        "search": args.search,
        "api_key": args.api_key,
        "base_url": args.base_url,
        "model": args.model,
    }

    # Single-run mode (--topic provided)
    if args.topic:
        try:
            output_path = _run_single_topic(args.topic, settings)
        except ValueError as e:
            print(f"Configuration error: {e}")
            sys.exit(1)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

        if args.output:
            import shutil
            os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
            shutil.move(output_path, args.output)
            output_path = args.output

        save_history(args.topic, settings["level"], output_path)

        print()
        print("=" * 50)
        print(f"  PPT generated successfully!")
        print(f"  File: {output_path}")
        print("=" * 50)
        return

    # Interactive loop mode
    _banner()
    _initial_setup(settings)
    try:
        _interactive_loop(settings, args)
    except KeyboardInterrupt:
        print("\n\n  Goodbye!")
