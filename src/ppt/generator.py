import math
from datetime import datetime
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

from src.ppt.template import (
    SLIDE_WIDTH,
    SLIDE_HEIGHT,
    PRIMARY_COLOR,
    ACCENT_COLOR,
    TEXT_DARK,
    TEXT_LIGHT,
    BG_WHITE,
    FONT_CN,
    FONT_EN,
    TITLE_SIZE,
    SUBTITLE_SIZE,
    BODY_SIZE,
    SMALL_SIZE,
    COVER_TITLE_SIZE,
    COVER_SUBTITLE_SIZE,
    MARGIN_LEFT,
    MARGIN_TOP,
    CONTENT_WIDTH,
    ACCENT_LINE_THICKNESS,
)
from src.ppt.content_planner import PresentationPlan, SlidePlan


def _hex_to_rgb(hex_color: str) -> RGBColor:
    """Convert hex color string (e.g. '2B579A') to RGBColor."""
    hex_color = hex_color.lstrip("#")
    return RGBColor(
        int(hex_color[0:2], 16),
        int(hex_color[2:4], 16),
        int(hex_color[4:6], 16),
    )


def _estimate_textbox_height(text: str, font_size_pt: int, width_inches: float) -> float:
    """Estimate required textbox height in inches for text at given font size and width.

    Accounts for CJK characters being roughly double-width compared to ASCII.
    Returns a value with reasonable padding for line spacing.
    """
    line_height = font_size_pt / 72 * 1.4  # inches per line with 1.4x line spacing

    # CJK chars are ~2x wider than ASCII; estimate effective char width
    cjk_count = sum(1 for c in text if '一' <= c <= '鿿' or '　' <= c <= '〿')
    ascii_count = len(text) - cjk_count

    # At font_size pt, char width in inches ≈ font_size / 72 * 0.5 (ASCII) or * 1.0 (CJK)
    char_width_ascii = font_size_pt / 72 * 0.55
    char_width_cjk = font_size_pt / 72 * 1.0

    total_width = cjk_count * char_width_cjk + ascii_count * char_width_ascii
    chars_per_line = max(1, int(width_inches / ((char_width_cjk + char_width_ascii) / 2)))
    num_lines = max(1, math.ceil(len(text) / chars_per_line))

    return num_lines * line_height + 0.15  # padding


def _pick_font(language: str, is_title: bool = False) -> str:
    """Pick the right font based on language and text role."""
    if language == "zh":
        return FONT_CN
    return FONT_EN


def _add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_name: str,
    font_size: int,
    color_hex: str,
    bold: bool = False,
    alignment: PP_ALIGN = PP_ALIGN.LEFT,
):
    """Helper: add a text box to a slide."""
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.name = font_name
    p.font.size = Pt(font_size)
    p.font.color.rgb = _hex_to_rgb(color_hex)
    p.font.bold = bold
    p.alignment = alignment
    return tf


def _add_accent_line(slide, left: float, top: float, width: float):
    """Add a thin colored line (used under titles)."""
    line = slide.shapes.add_shape(
        1,  # MSO_SHAPE.RECTANGLE
        Inches(left),
        Inches(top),
        Inches(width),
        Pt(ACCENT_LINE_THICKNESS),
    )
    line.fill.solid()
    line.fill.fore_color.rgb = _hex_to_rgb(PRIMARY_COLOR)
    line.line.fill.background()


def _build_cover(slide, plan: PresentationPlan, font_name: str):
    """Build the cover slide."""
    # Title centered
    _add_textbox(
        slide,
        MARGIN_LEFT,
        2.0,
        CONTENT_WIDTH,
        1.5,
        plan.title,
        font_name,
        COVER_TITLE_SIZE,
        PRIMARY_COLOR,
        bold=True,
        alignment=PP_ALIGN.CENTER,
    )

    # Subtitle
    subtitle_text = plan.subtitle or _level_label(plan)
    _add_textbox(
        slide,
        MARGIN_LEFT,
        3.6,
        CONTENT_WIDTH,
        0.6,
        subtitle_text,
        font_name,
        COVER_SUBTITLE_SIZE,
        TEXT_LIGHT,
        alignment=PP_ALIGN.CENTER,
    )

    # Date in bottom-right
    date_str = datetime.now().strftime("%Y-%m-%d")
    _add_textbox(
        slide,
        SLIDE_WIDTH - 2.5,
        SLIDE_HEIGHT - 0.6,
        2.0,
        0.4,
        date_str,
        font_name,
        SMALL_SIZE,
        TEXT_LIGHT,
        alignment=PP_ALIGN.RIGHT,
    )


def _build_toc(slide, slide_plan: SlidePlan, font_name: str):
    """Build the table of contents slide with dynamic spacing."""
    _add_textbox(
        slide,
        MARGIN_LEFT,
        MARGIN_TOP,
        CONTENT_WIDTH,
        0.8,
        slide_plan.title,
        font_name,
        TITLE_SIZE,
        PRIMARY_COLOR,
        bold=True,
    )
    _add_accent_line(slide, MARGIN_LEFT, MARGIN_TOP + 0.75, 2.5)

    y = MARGIN_TOP + 1.3
    max_y = SLIDE_HEIGHT - 0.5
    for i, point in enumerate(slide_plan.points):
        label = f"  {i + 1}.  {point}"
        height = _estimate_textbox_height(label, BODY_SIZE, CONTENT_WIDTH - 1.0)
        height = max(0.45, min(height, 0.9))

        if y + height > max_y:
            break

        _add_textbox(
            slide,
            MARGIN_LEFT + 0.5,
            y,
            CONTENT_WIDTH - 1.0,
            height,
            label,
            font_name,
            BODY_SIZE,
            TEXT_DARK,
        )
        y += height + 0.1


def _build_content(slide, slide_plan: SlidePlan, font_name: str, language: str):
    """Build a regular content slide with dynamically sized bullet points."""
    # Title bar
    _add_textbox(
        slide,
        MARGIN_LEFT,
        MARGIN_TOP,
        CONTENT_WIDTH,
        0.8,
        slide_plan.title,
        font_name,
        TITLE_SIZE,
        PRIMARY_COLOR,
        bold=True,
    )
    _add_accent_line(slide, MARGIN_LEFT, MARGIN_TOP + 0.75, 3.0)

    # Bullet points with dynamic spacing
    y = MARGIN_TOP + 1.3
    marker = ">" if language == "en" else "■"
    max_y = SLIDE_HEIGHT - 0.6  # leave room for page number

    for point in slide_plan.points:
        bullet = f"{marker}  {point}"
        height = _estimate_textbox_height(bullet, BODY_SIZE, CONTENT_WIDTH - 0.6)
        height = max(0.55, min(height, 1.4))  # clamp: min 0.55in, max 1.4in

        # Skip if we'd overflow the slide
        if y + height > max_y:
            break

        _add_textbox(
            slide,
            MARGIN_LEFT + 0.3,
            y,
            CONTENT_WIDTH - 0.6,
            height,
            bullet,
            font_name,
            BODY_SIZE,
            TEXT_DARK,
        )
        y += height + 0.12  # spacing between bullets

    # Page number in bottom-right
    _add_textbox(
        slide,
        SLIDE_WIDTH - 1.5,
        SLIDE_HEIGHT - 0.5,
        1.0,
        0.3,
        str(slide_plan.section_index),
        font_name,
        SMALL_SIZE,
        TEXT_LIGHT,
        alignment=PP_ALIGN.RIGHT,
    )


def _build_summary(slide, slide_plan: SlidePlan, font_name: str, language: str):
    """Build the summary slide with dynamically sized bullet points."""
    _add_textbox(
        slide,
        MARGIN_LEFT,
        MARGIN_TOP,
        CONTENT_WIDTH,
        0.8,
        slide_plan.title,
        font_name,
        TITLE_SIZE,
        ACCENT_COLOR,
        bold=True,
    )
    _add_accent_line(slide, MARGIN_LEFT, MARGIN_TOP + 0.75, 3.0)

    y = MARGIN_TOP + 1.3
    marker = "*"
    max_y = SLIDE_HEIGHT - 0.6

    for point in slide_plan.points:
        bullet = f"{marker}  {point}"
        height = _estimate_textbox_height(bullet, BODY_SIZE, CONTENT_WIDTH - 0.6)
        height = max(0.55, min(height, 1.4))

        if y + height > max_y:
            break

        _add_textbox(
            slide,
            MARGIN_LEFT + 0.3,
            y,
            CONTENT_WIDTH - 0.6,
            height,
            bullet,
            font_name,
            BODY_SIZE,
            TEXT_DARK,
        )
        y += height + 0.12


def _build_ending(slide, slide_plan: SlidePlan, font_name: str):
    """Build the ending/thank-you slide."""
    _add_textbox(
        slide,
        MARGIN_LEFT,
        2.5,
        CONTENT_WIDTH,
        1.2,
        slide_plan.title,
        font_name,
        COVER_TITLE_SIZE,
        PRIMARY_COLOR,
        bold=True,
        alignment=PP_ALIGN.CENTER,
    )
    _add_textbox(
        slide,
        MARGIN_LEFT,
        3.8,
        CONTENT_WIDTH,
        0.6,
        slide_plan.subtitle,
        font_name,
        COVER_SUBTITLE_SIZE,
        TEXT_LIGHT,
        alignment=PP_ALIGN.CENTER,
    )


def _level_label(plan: PresentationPlan) -> str:
    """Return a subtitle that reflects the target knowledge level.

    The subtitle is extracted from the LLM content, not hardcoded.
    """
    return ""


# Map slide type to builder function
_BUILDERS = {
    "cover": _build_cover,
    "toc": _build_toc,
    "content": _build_content,
    "summary": _build_summary,
    "ending": _build_ending,
}


def generate_pptx(plan: PresentationPlan, output_path: str) -> str:
    """Generate a .pptx file from a PresentationPlan.

    Args:
        plan: The complete presentation plan
        output_path: Where to save the .pptx file

    Returns:
        The output_path (for chaining)
    """
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_WIDTH)
    prs.slide_height = Inches(SLIDE_HEIGHT)

    font_name = _pick_font(plan.language)

    for slide_plan in plan.slides:
        # Use blank layout for full control
        slide_layout = prs.slide_layouts[6]  # blank layout
        slide = prs.slides.add_slide(slide_layout)

        # Set white background
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = _hex_to_rgb(BG_WHITE)

        # Call the appropriate builder
        builder = _BUILDERS.get(slide_plan.slide_type)
        if builder:
            if slide_plan.slide_type == "cover" or slide_plan.slide_type == "ending":
                builder(slide, plan, font_name)
            elif slide_plan.slide_type == "content" or slide_plan.slide_type == "summary":
                builder(slide, slide_plan, font_name, plan.language)
            else:
                builder(slide, slide_plan, font_name)

    prs.save(output_path)
    return output_path
