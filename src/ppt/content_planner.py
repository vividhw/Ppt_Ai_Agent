from dataclasses import dataclass, field


@dataclass
class SlidePlan:
    """Describes a single slide to be generated."""

    slide_type: str  # 'cover', 'toc', 'content', 'summary', 'ending'
    title: str = ""
    subtitle: str = ""
    points: list[str] = field(default_factory=list)
    section_index: int = 0  # For ordering content slides


@dataclass
class PresentationPlan:
    """Complete plan for all slides in a presentation."""

    title: str = ""
    subtitle: str = ""
    language: str = "zh"
    slides: list[SlidePlan] = field(default_factory=list)


def plan_slides(content_json: dict, language: str) -> PresentationPlan:
    """Convert LLM-generated JSON content into a presentation slide plan.

    Args:
        content_json: Structured content from LLM with keys:
            title, subtitle (optional), sections, summary
        language: 'zh' or 'en'

    Returns:
        PresentationPlan with all slides mapped out
    """
    plan = PresentationPlan(
        title=content_json.get("title", "Untitled"),
        subtitle=content_json.get("subtitle", ""),
        language=language,
    )

    # Slide 1: Cover
    plan.slides.append(
        SlidePlan(
            slide_type="cover",
            title=content_json.get("title", "Untitled"),
            subtitle=content_json.get("subtitle", ""),
        )
    )

    # Slide 2: Table of Contents
    sections = content_json.get("sections", [])
    toc_points = [section.get("heading", "") for section in sections]
    if toc_points:
        plan.slides.append(
            SlidePlan(
                slide_type="toc",
                title="目录" if language == "zh" else "Contents",
                points=toc_points,
            )
        )

    # Content slides: one per section
    for i, section in enumerate(sections):
        points = section.get("points", [])
        plan.slides.append(
            SlidePlan(
                slide_type="content",
                title=section.get("heading", ""),
                points=points,
                section_index=i + 1,
            )
        )

    # Summary slide
    summary_points = content_json.get("summary", [])
    if summary_points:
        plan.slides.append(
            SlidePlan(
                slide_type="summary",
                title="核心要点回顾" if language == "zh" else "Key Takeaways",
                points=summary_points,
            )
        )

    # Ending slide
    plan.slides.append(
        SlidePlan(
            slide_type="ending",
            title="感谢观看" if language == "zh" else "Thank You",
            subtitle=content_json.get("title", ""),
        )
    )

    return plan
