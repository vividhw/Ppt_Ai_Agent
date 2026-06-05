import platform

# Slide dimensions (16:9 widescreen, in inches)
SLIDE_WIDTH = 13.333
SLIDE_HEIGHT = 7.5

# Color palette
PRIMARY_COLOR = "2B579A"     # Microsoft Blue - titles, header lines
ACCENT_COLOR = "ED7D31"      # Orange - bullet markers, emphasis
TEXT_DARK = "333333"         # Dark gray - body text
TEXT_LIGHT = "999999"        # Light gray - footer, date
BG_WHITE = "FFFFFF"          # White background
ACCENT_LIGHT = "D6E4F0"      # Light blue 15% tint - decorative blocks

# Font settings
_SYSTEM = platform.system()

if _SYSTEM == "Windows":
    FONT_CN = "Microsoft YaHei"
    FONT_EN = "Calibri"
elif _SYSTEM == "Darwin":
    FONT_CN = "PingFang SC"
    FONT_EN = "Helvetica Neue"
else:
    FONT_CN = "Noto Sans CJK SC"
    FONT_EN = "DejaVu Sans"

# Sizes (in pt)
TITLE_SIZE = 28
SUBTITLE_SIZE = 18
BODY_SIZE = 16
SMALL_SIZE = 10
COVER_TITLE_SIZE = 36
COVER_SUBTITLE_SIZE = 20

# Layout margins (in inches)
MARGIN_LEFT = 1.0
MARGIN_TOP = 1.0
CONTENT_WIDTH = SLIDE_WIDTH - 2 * MARGIN_LEFT
CONTENT_HEIGHT = SLIDE_HEIGHT - 2 * MARGIN_TOP

# Accent line under title
ACCENT_LINE_THICKNESS = 3  # pt
