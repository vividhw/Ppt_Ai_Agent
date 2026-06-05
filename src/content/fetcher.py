import re
from dataclasses import dataclass


@dataclass
class ExtractedContent:
    """Content extracted from a URL."""

    text: str               # Clean text content
    title: str              # Page / video title
    source_type: str        # "webpage" or "youtube"
    url: str                # Original URL


def detect_url_type(url: str) -> str:
    """Detect whether a URL is a YouTube video or a regular webpage.

    Returns "youtube" or "webpage".
    """
    youtube_patterns = [
        r"youtube\.com/watch",
        r"youtu\.be/",
        r"youtube\.com/embed/",
        r"m\.youtube\.com/watch",
    ]
    url_lower = url.lower()
    for pattern in youtube_patterns:
        if re.search(pattern, url_lower):
            return "youtube"
    return "webpage"


def _extract_webpage(url: str) -> ExtractedContent:
    """Extract clean text content from a regular webpage."""
    import trafilatura

    # Step 1: Download the page
    try:
        downloaded = trafilatura.fetch_url(url)
    except Exception as e:
        raise ValueError(
            f"无法访问该链接，请检查链接是否有效或网络连接是否正常。\n"
            f"原始错误：{e}"
        )

    if not downloaded:
        raise ValueError(
            "无法访问该链接。\n"
            "可能原因：链接已失效、网站屏蔽了爬虫访问、或网络连接异常。"
        )

    # Step 2: Extract title
    title = ""
    title_match = re.search(r"<title>(.*?)</title>", downloaded, re.IGNORECASE)
    if title_match:
        title = title_match.group(1).strip()

    # Step 3: Extract clean text
    try:
        text = trafilatura.extract(
            downloaded,
            include_links=False,
            include_images=False,
            include_tables=False,
            favor_precision=True,
        )
    except Exception as e:
        raise ValueError(
            f"解析网页内容时出错。\n"
            f"原始错误：{e}"
        )

    if not text:
        raise ValueError(
            "无法提取该网页的正文内容。\n"
            "可能原因：页面为纯图片或视频、需要登录才能查看、"
            "或正文由 JavaScript 动态加载（当前不支持 JS 渲染页面）。"
        )

    return ExtractedContent(
        text=text.strip(),
        title=title or "Untitled Webpage",
        source_type="webpage",
        url=url,
    )


def _extract_youtube(url: str) -> ExtractedContent:
    """Extract transcript/captions from a YouTube video."""
    from youtube_transcript_api import YouTubeTranscriptApi

    # Step 1: Extract video ID from URL
    video_id = None
    patterns = [
        r"youtube\.com/watch\?v=([^&]+)",
        r"youtu\.be/([^?]+)",
        r"youtube\.com/embed/([^?]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            video_id = match.group(1)
            break

    if not video_id:
        raise ValueError(
            "无法从该链接中识别 YouTube 视频 ID。\n"
            "请确认这是一个有效的 YouTube 视频链接，"
            "格式如 https://www.youtube.com/watch?v=xxxxx"
        )

    # Step 2: Get transcript
    api = YouTubeTranscriptApi()
    transcript = None
    try:
        # Prefer Chinese subtitles, fall back to English
        transcript = api.fetch(
            video_id, languages=["zh-Hans", "zh", "en"]
        )
    except Exception:
        try:
            # Try whatever is available
            transcript = api.fetch(video_id)
        except Exception:
            raise ValueError(
                "该 YouTube 视频没有可用字幕。\n"
                "可能原因：视频创作者未上传字幕、未开启自动生成字幕功能、"
                "或该视频为纯音乐/无语音内容。\n"
                "请尝试其他有字幕的视频。"
            )

    if transcript is None:
        raise ValueError(
            "该 YouTube 视频没有可用字幕，无法提取文字内容。\n"
            "请尝试其他有字幕的视频。"
        )

    # Step 3: Build text from transcript segments
    lines = []
    for segment in transcript:
        line = segment.text.strip()
        if line:
            lines.append(line)

    full_text = " ".join(lines)

    if not full_text.strip():
        raise ValueError(
            "该视频的字幕内容为空，无法提取有效文字。"
        )

    # Generate a reasonable title from video ID and first line
    title = f"YouTube Video ({video_id})"

    # Truncate very long transcripts
    if len(full_text) > 15000:
        full_text = full_text[:15000] + " ...(transcript truncated)"

    return ExtractedContent(
        text=full_text,
        title=title,
        source_type="youtube",
        url=url,
    )


_EXTRACTORS = {
    "youtube": _extract_youtube,
    "webpage": _extract_webpage,
}


def extract_content(url: str) -> ExtractedContent:
    """Extract clean text content from any supported URL.

    Auto-detects URL type and uses the appropriate extractor.

    Args:
        url: A webpage or YouTube URL

    Returns:
        ExtractedContent with title, text, and source type

    Raises:
        ValueError: With a Chinese description of what went wrong.
    """
    # Basic URL validation
    if not re.match(r"^https?://", url.strip()):
        raise ValueError(
            "这不是一个有效的链接。\n"
            "请提供以 http:// 或 https:// 开头的完整网址。"
        )

    url_type = detect_url_type(url)
    extractor = _EXTRACTORS.get(url_type)
    if not extractor:
        raise ValueError(
            f"不支持的链接类型：{url_type}。\n"
            f"目前支持：普通网页链接 和 YouTube 视频链接。"
        )
    return extractor(url)
