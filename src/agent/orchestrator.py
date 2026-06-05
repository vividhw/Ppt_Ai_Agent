import json
import os
import re


from src.llm import create_llm
from src.llm.base import BaseLLMProvider
from src.search import create_search_engine
from src.search.base import BaseSearchEngine
from src.ppt.content_planner import plan_slides
from src.ppt.generator import generate_pptx
from src.utils import detect_language, sanitize_filename

# Project root directory (where main.py lives)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ---------------------------------------------------------------------------
# Prompt templates
# ---------------------------------------------------------------------------

_SEARCH_QUERY_PROMPT_ZH = """\
你是一个搜索引擎专家，擅长构建高效的搜索查询词。
用户会告诉你一个他们想学习的话题，你需要生成3个搜索查询词，
每个查询词覆盖该话题的不同角度（概念解释、应用案例、学习路径）。
每行输出一个查询词，不要加编号或额外解释。"""

_SEARCH_QUERY_PROMPT_EN = """\
You are a search engine expert skilled at crafting effective search queries.
The user will tell you a topic they want to learn. Generate 3 search queries,
each covering a different angle (concept explanation, practical examples, learning path).
Output one query per line. No numbering, no extra text."""

_JSON_TEMPLATE_ZH = """\
你是一位拥有20年教学经验的资深课程设计师，曾为顶尖大学和企业设计培训体系。
你的专长是把复杂知识拆解成普通人也能一听就懂的内容。

你的教学信条：
- 知识不是用来背的，是用来理解的。每个概念必须让读者真正"搞懂"。
- 好的教学像讲故事——先让人好奇（这是什么？），再给答案（为什么重要？），最后给工具（怎么用？）。
- 抽象概念必须落地。没有具体例子的知识等于没有锚的船。
- 宁可把3个点讲深讲透，绝不列10个空洞的标题。
- 你痛恨"正确的废话"。每一句话都必须提供信息增量。

请将搜索资料整理为以下 JSON 格式的 PPT 大纲。

输出严格 JSON（不要 markdown 代码块，不要额外文字）：

{
  "title": "主题标题",
  "subtitle": "副标题 / 难度说明",
  "sections": [
    {"heading": "章节标题", "points": ["要点1", "要点2", ...]},
    ...
  ],
  "summary": ["核心要点1", "核心要点2", ...]
}

内容规则：
- 全部使用中文
- 至少 4 个章节，最多 8 个
- 每个章节 3-5 个要点（不要超过5个，保证每个要点都有足够空间展开）
- 每个要点 80-150 汉字，遵循 C-W-E-C 公式（每个要点至少覆盖其中3项）：
  * Concept 概念：一句话说清"这是什么"
  * Why 意义：为什么需要了解它？解决什么痛点？
  * Example 例子：一个具体的生活/工作场景中的例子或类比
  * Connection 关联：和实际应用或其他知识点的联系
- 禁止空洞的标题式句子，每句话都要有实质信息

=== 质量标准示范 ===

差的写法（只有概念，没有深度）：
"反向传播通过链式法则计算损失函数对各层参数的梯度。"

好的写法（概念+例子+意义，讲透）：
"反向传播就像老师批改试卷——先看最终答案对不对（前向传播算出误差），再一层层倒推每步哪里扣分最多（链式法则求梯度），最后针对性调整参数（梯度下降）。这个机制让神经网络从错误中自动学习，PyTorch 等框架已内置自动求导，开发者连公式都不用记。"

一个完整章节的 JSON 示范（注意每个要点的深度和信息密度）：
{
  "heading": "什么是反向传播",
  "points": [
    "反向传播（Backpropagation）是训练神经网络的核心算法。它的作用就像给网络配了一个\"纠错教练\"——每次网络给出错误答案，它就能精准定位每层参数该往哪个方向调整、调多少，从而让下一次的答案更接近正确答案。没有它，深层网络的训练几乎不可能实现。",
    "这个算法的精妙之处在于\"反向\"二字。传统思路是从输入到输出正向计算，但反向传播巧妙地从最终误差出发，利用链式法则逐层往回推导每个参数对误差的贡献度。这一转念让计算量从暴力枚举的指数级降到了线性级——训练一个100层的网络和训练3层的网络，计算成本在同一量级。",
    "实际应用中有一个经典比喻：投篮练习。你投出一个球（前向传播），看到偏左了5厘米（计算误差），然后你会思考是手腕发力不对还是站姿有问题（反向传播），最后针对性调整每个动作（参数更新）。反复练习后，你的投篮越来越准——这就是神经网络学习的本质。几乎所有AI应用背后的训练过程，都是这个投篮故事的数学版本。"
  ]
}

请严格按照以上示范的质量、深度和信息密度来组织所有内容。"""

_JSON_TEMPLATE_EN = """\
You are a senior curriculum designer with 20 years of teaching experience, having designed training systems for top universities and corporations. Your expertise is breaking down complex knowledge into content that anyone can understand.

Your teaching principles:
- Knowledge is not for memorizing, it is for understanding. Every concept must make the reader truly "get it".
- Good teaching is like storytelling — first spark curiosity (what is this?), then provide answers (why does it matter?), then give tools (how do I use it?).
- Abstract concepts must be grounded. Knowledge without concrete examples is a ship without an anchor.
- Better to explain 3 points deeply than list 10 hollow headings.
- You hate "correct but useless" sentences. Every sentence must deliver information gain.

Turn the search results into a structured PPT outline in the following JSON format.

Output STRICT JSON only (no markdown, no extra text):

{
  "title": "Topic Title",
  "subtitle": "Subtitle / Level Description",
  "sections": [
    {"heading": "Section Heading", "points": ["Point 1", "Point 2", ...]},
    ...
  ],
  "summary": ["Key takeaway 1", "Key takeaway 2", ...]
}

Content rules:
- Write ALL content in English
- At least 4 sections, at most 8
- Each section has 3-5 bullet points (no more than 5, to allow each point room to breathe)
- Each bullet point should be 30-60 words, following the C-W-E-C formula (each point covers at least 3 of the 4):
  * Concept: One sentence stating clearly what this is
  * Why: Why does this matter? What problem does it solve?
  * Example: A concrete real-world example or analogy
  * Connection: How it relates to practical applications or other concepts
- No hollow headline-style sentences. Every sentence must be substantive.

=== Quality Benchmark ===

Weak (concept only, no depth):
"Backpropagation uses the chain rule to compute gradients of the loss with respect to each layer's parameters."

Strong (concept + example + why, fully explained):
"Backpropagation works like a teacher grading exams in reverse — first check the final answer (forward pass computes error), then trace back layer by layer to find where points were lost (chain rule computes gradients), and finally adjust each parameter accordingly (gradient descent). This mechanism enables neural networks to learn from mistakes automatically, and frameworks like PyTorch and TensorFlow now handle gradient computation behind the scenes — developers don't even need to write the derivative formulas."

A complete section JSON example (note the depth and information density of each point):
{
  "heading": "What is Backpropagation",
  "points": [
    "Backpropagation is the core algorithm that makes training deep neural networks possible. Think of it as an \"error detective\" — every time the network produces a wrong answer, backpropagation pinpoints exactly which parameters to adjust, in which direction, and by how much, so the next prediction gets closer to the target. Without it, training anything beyond a single-layer network would be computationally infeasible.",
    "The key insight is reversing the direction of computation. Instead of naively testing every parameter's effect on the error (which grows exponentially with depth), backpropagation applies the chain rule to work backwards from the final error through each layer in a single pass. This turns an exponential problem into a linear one — training a 100-layer network costs roughly the same order of computation as training a 3-layer one.",
    "A classic analogy: learning to shoot a basketball. You take a shot (forward pass), see it missed left by 5 inches (compute error), then think through whether your wrist angle or stance caused the miss (backpropagation), and adjust each body part accordingly (parameter update). After hundreds of repetitions, your shot gets more accurate — this is exactly how neural networks learn. Behind every modern AI application, from ChatGPT to self-driving cars, this same learning loop is running at massive scale."
  ]
}

Follow the quality, depth, and information density of this example for all content. Use English throughout."""

# Level adaptation directives
_LEVEL_BEGINNER_ZH = """\
[IMPORTANT] The audience is a complete beginner with zero prior knowledge.
- Avoid ALL jargon. If you must use a term, explain it in plain language first with a concrete example.
- Use everyday analogies and metaphors generously to explain each concept.
- Start from the absolute basics. Assume the audience knows nothing.
- Focus on "what" and "why it matters", not "how". But explain each point thoroughly — beginners need more detail, not less.
- Write thorough, patient explanations. Do not sacrifice depth for brevity.
- Write in Chinese."""

_LEVEL_BEGINNER_EN = """\
[IMPORTANT] The audience is a complete beginner with zero prior knowledge.
- Avoid ALL jargon. If you must use a term, explain it in plain language first with a concrete example.
- Use everyday analogies and metaphors generously to explain each concept.
- Start from the absolute basics. Assume the audience knows nothing.
- Focus on "what" and "why it matters", not "how". But explain each point thoroughly — beginners need more detail, not less.
- Write thorough, patient explanations. Do not sacrifice depth for brevity.
- Write in English."""

_LEVEL_INTERMEDIATE_ZH = """\
[IMPORTANT] The audience has some foundational knowledge but is not an expert.
- Use standard terminology with brief explanations on first use.
- Go into moderate depth with practical examples and real-world applications.
- Connect concepts logically to help build a mental framework.
- Include at least one concrete example per section. Write in Chinese."""

_LEVEL_INTERMEDIATE_EN = """\
[IMPORTANT] The audience has some foundational knowledge but is not an expert.
- Use standard terminology with brief explanations on first use.
- Go into moderate depth with practical examples and real-world applications.
- Connect concepts logically to help build a mental framework.
- Include at least one concrete example per section. Write in English."""

_LEVEL_ADVANCED_ZH = """\
[IMPORTANT] The audience is a knowledgeable professional with deep foundations.
- Use professional terminology freely. Skip basic explanations entirely.
- Dive into nuanced details, edge cases, and subtle distinctions.
- Cover cutting-edge research, ongoing debates, and industry trends.
- Content can be dense and intellectually demanding.
- Reference specific papers, frameworks, or methodologies where relevant. Write in Chinese."""

_LEVEL_ADVANCED_EN = """\
[IMPORTANT] The audience is a knowledgeable professional with deep foundations.
- Use professional terminology freely. Skip basic explanations entirely.
- Dive into nuanced details, edge cases, and subtle distinctions.
- Cover cutting-edge research, ongoing debates, and industry trends.
- Content can be dense and intellectually demanding.
- Reference specific papers, frameworks, or methodologies where relevant. Write in English."""


# URL content summarization templates
_URL_JSON_TEMPLATE_ZH = """\
你是一位拥有20年教学经验的资深课程设计师，擅长将各种来源的信息提炼为结构清晰、深入浅出的教学内容。

你的教学信条：
- 知识不是用来背的，是用来理解的。每个概念必须让读者真正"搞懂"。
- 好的教学像讲故事——先让人好奇（这是什么？），再给答案（为什么重要？），最后给工具（怎么用？）。
- 抽象概念必须落地。没有具体例子的知识等于没有锚的船。
- 宁可把3个点讲深讲透，绝不列10个空洞的标题。
- 你痛恨"正确的废话"。每一句话都必须提供信息增量。

请将以下链接内容整理为 JSON 格式的 PPT 大纲。内容来自网页或 YouTube 视频，你的任务是：
1. 理解核心信息和重要细节
2. 还原原文中的关键数据、案例和观点
3. 组织为清晰、适合演讲的幻灯片结构

输出严格 JSON（不要 markdown 代码块，不要额外文字）：

{
  "title": "主题标题",
  "subtitle": "来源说明",
  "sections": [
    {"heading": "章节标题", "points": ["详细要点1", "详细要点2", ...]},
    ...
  ],
  "summary": ["核心要点1", "核心要点2", ...]
}

内容规则：
- 全部使用中文
- 至少 3 个章节，最多 6 个
- 每个章节 3-5 个要点（不要超过5个，保证每个要点都有足够空间展开）
- 第1个章节应为原文内容的概述/核心观点
- 每个要点 80-150 汉字，遵循 C-W-E-C 公式（每个要点至少覆盖其中3项）：
  * Concept 概念：一句话说清"这是什么"
  * Why 意义：为什么重要？解决什么痛点？
  * Example 例子：原文中的具体案例、数据或类比
  * Connection 关联：和实际应用或其他知识点的联系
- 还原原文的关键数据、观点和结论，不要遗漏重要信息
- 禁止空洞的标题式句子

=== 质量标准示范 ===

差的写法（只有概念，没有深度）：
"这篇文章介绍了反向传播算法的基本原理。"

好的写法（概念+例子+意义，讲透）：
"文章用'投篮练习'类比解释了反向传播：每次投篮（前向传播）后观察偏差（计算误差），倒推是手腕还是站姿出了问题（反向求梯度），再针对性调整（参数更新）。这个类比精准地揭示了神经网络训练的本质——通过反复试错和逐层纠偏来逼近正确答案，且这一机制已被 PyTorch 等主流框架自动化实现。"

请严格按照以上示范的质量、深度和信息密度来组织所有内容。"""

_URL_JSON_TEMPLATE_EN = """\
You are a senior curriculum designer with 20 years of teaching experience, skilled at distilling information from diverse sources into clear, in-depth instructional content.

Your teaching principles:
- Knowledge is not for memorizing, it is for understanding. Every concept must make the reader truly "get it".
- Good teaching is like storytelling — first spark curiosity (what is this?), then provide answers (why does it matter?), then give tools (how do I use it?).
- Abstract concepts must be grounded. Knowledge without concrete examples is a ship without an anchor.
- Better to explain 3 points deeply than list 10 hollow headings.
- You hate "correct but useless" sentences. Every sentence must deliver information gain.

Summarize the provided URL content into a structured PPT outline. The content comes from a webpage or YouTube video. Your job is to:
1. Understand the key message and important details
2. Preserve key data points, examples, and arguments from the source
3. Organize them into clear, presentation-ready slide structure

Output STRICT JSON only (no markdown, no extra text):

{
  "title": "Topic Title",
  "subtitle": "Source description",
  "sections": [
    {"heading": "Section Heading", "points": ["Detailed point 1", "Detailed point 2", ...]},
    ...
  ],
  "summary": ["Key takeaway 1", "Key takeaway 2", ...]
}

Content rules:
- Write ALL content in English
- At least 3 sections, at most 6
- Each section has 3-5 bullet points (no more than 5)
- First section should be an overview/summary of the source content
- Each bullet point should be 30-60 words, following the C-W-E-C formula (each point covers at least 3 of the 4):
  * Concept: One sentence stating clearly what this is
  * Why: Why does this matter? What problem does it solve?
  * Example: A concrete example, data point, or analogy from the source
  * Connection: How it relates to practical applications or other concepts
- Preserve key data, arguments, and conclusions from the source — do not omit important details
- No hollow headline-style sentences

=== Quality Benchmark ===

Weak (concept only, no depth):
"This article introduces the basics of backpropagation."

Strong (concept + example + why, fully explained):
"The article uses a 'basketball shooting' analogy to explain backpropagation: every shot (forward pass) reveals an error, and you work backwards to figure out which part of your form caused the miss (gradient computation), then adjust accordingly (parameter update). This analogy captures the essence of neural network training — iterative trial-and-error with layer-by-layer correction — and highlights that modern frameworks like PyTorch have automated this entire process."

Follow the quality, depth, and information density of this example for all content. Use English throughout."""


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

def _build_search_query_prompt(language: str) -> str:
    if language == "zh":
        return _SEARCH_QUERY_PROMPT_ZH
    return _SEARCH_QUERY_PROMPT_EN


def _build_content_prompt(language: str, level: str) -> str:
    """Combine the JSON template and level-adaptation into one system prompt."""
    if language == "zh":
        template = _JSON_TEMPLATE_ZH
    else:
        template = _JSON_TEMPLATE_EN

    level_guide = _get_level_guide(language, level)
    return template + "\n\n" + level_guide


def _get_level_guide(language: str, level: str) -> str:
    guides = {
        ("zh", "beginner"): _LEVEL_BEGINNER_ZH,
        ("zh", "intermediate"): _LEVEL_INTERMEDIATE_ZH,
        ("zh", "advanced"): _LEVEL_ADVANCED_ZH,
        ("en", "beginner"): _LEVEL_BEGINNER_EN,
        ("en", "intermediate"): _LEVEL_INTERMEDIATE_EN,
        ("en", "advanced"): _LEVEL_ADVANCED_EN,
    }
    return guides.get((language, level), guides[("en", "beginner")])


def _build_url_content_prompt(language: str, level: str, source_type: str) -> str:
    """Build system prompt for URL content summarization."""
    if language == "zh":
        template = _URL_JSON_TEMPLATE_ZH
    else:
        template = _URL_JSON_TEMPLATE_EN

    source_hint = ""
    if source_type == "youtube":
        if language == "zh":
            source_hint = "\n\nNote: This content is from a YouTube video transcript. The text may contain spoken language patterns. Organize it into clean, readable slide content."
        else:
            source_hint = "\n\nNote: This content is from a YouTube video transcript. The text may contain spoken language patterns. Organize it into clean, readable slide content."

    level_guide = _get_level_guide(language, level)
    return template + source_hint + "\n\n" + level_guide


# ---------------------------------------------------------------------------
# JSON parser
# ---------------------------------------------------------------------------

def _parse_llm_json(text: str) -> dict:
    """Extract and parse JSON from LLM output.

    LLMs sometimes wrap JSON in markdown code blocks. This handles that.
    """
    # Try to extract from markdown code block
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        text = match.group(1).strip()

    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to find JSON object with regex
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Failed to parse JSON from LLM output: {text[:200]}...")


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

class AgentOrchestrator:
    """Core orchestrator that coordinates search, LLM, and PPT generation."""

    def __init__(self, llm: BaseLLMProvider, search_engine: BaseSearchEngine):
        self._llm = llm
        self._search = search_engine

    def run(
        self, topic: str, level: str = "beginner", max_slides: int = 12,
        prior_context: str = "",
    ) -> str:
        """Execute the full pipeline: search -> organize -> generate PPT.

        Returns the path to the generated .pptx file.
        """
        language = detect_language(topic)

        # Step 1: Generate search queries via LLM
        queries = self._generate_queries(topic, language)

        # Step 2: Search the web for materials
        raw_materials = self._search_materials(queries)

        # Step 3: LLM organizes content with level adaptation
        content_json = self._organize_content(
            topic, raw_materials, "zh", level, prior_context
        )

        # Step 4: Plan slides from JSON content
        slide_plan = plan_slides(content_json, "zh")

        # Step 5: Generate PPT file
        safe_topic = sanitize_filename(topic)
        output_dir = os.path.join(PROJECT_ROOT, "output")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"{safe_topic}.pptx")

        result = generate_pptx(slide_plan, output_path)
        return result

    def _generate_queries(self, topic: str, language: str) -> list[str]:
        """Use LLM to generate optimized search queries."""
        system_prompt = _build_search_query_prompt(language)
        text = self._llm.generate(system_prompt, topic)
        queries = [q.strip() for q in text.split("\n") if q.strip()]
        return queries[:3]

    def _search_materials(self, queries: list[str]) -> str:
        """Execute searches and aggregate results into a single text block."""
        all_results = []
        seen_urls = set()

        for query in queries:
            results = self._search.search(query, num_results=5)
            for r in results:
                if r.url not in seen_urls:
                    seen_urls.add(r.url)
                    all_results.append(r)

        if not all_results:
            return "(No search results found. Please rely on your own knowledge.)"

        parts = []
        for i, r in enumerate(all_results):
            parts.append(f"[{i + 1}] {r.title}\n{r.snippet}\nSource: {r.url}\n")
        text = "\n".join(parts)
        # Truncate to avoid overwhelming the LLM
        if len(text) > 12000:
            text = text[:12000] + "\n...(truncated)"
        return text

    def _organize_content(
        self, topic: str, materials: str, language: str, level: str,
        prior_context: str = "",
    ) -> dict:
        """Ask LLM to organize raw materials into structured PPT content."""
        system_prompt = _build_content_prompt(language, level)
        user_prompt = (
            f"Topic: {topic}\n\n"
            f"Search results:\n{materials}"
            f"{prior_context}\n\n"
            "Organize the above into the JSON format specified."
        )

        text = self._llm.generate(system_prompt, user_prompt)
        return _parse_llm_json(text)


    def run_from_url(
        self,
        content_text: str,
        content_title: str,
        source_type: str,
        level: str = "beginner",
        language: str | None = None,
    ) -> str:
        """Generate PPT from URL content (no web search needed).

        Args:
            content_text: Extracted text from the URL
            content_title: Title of the source
            source_type: "webpage" or "youtube"
            level: Knowledge level for adaptation
            language: Force language (auto-detected from content if None)

        Returns:
            Path to the generated .pptx file
        """
        if language is None:
            language = "zh"

        # Build prompt and organize content
        system_prompt = _build_url_content_prompt(language, level, source_type)
        user_prompt = (
            f"Source title: {content_title}\n"
            f"Source type: {source_type}\n\n"
            f"Content:\n{content_text}\n\n"
            "Summarize the above into the JSON format specified."
        )

        text = self._llm.generate(system_prompt, user_prompt)
        content_json = _parse_llm_json(text)

        # Add source info to subtitle
        if source_type == "youtube":
            content_json["subtitle"] = f"Source: YouTube - {content_title}"
        else:
            content_json["subtitle"] = f"Source: {content_title}"

        # Plan slides and generate PPT
        slide_plan = plan_slides(content_json, language)
        safe_title = sanitize_filename(content_title or "url_content")
        output_dir = os.path.join(PROJECT_ROOT, "output")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"url_{safe_title}.pptx")

        return generate_pptx(slide_plan, output_path)


# ---------------------------------------------------------------------------
# Convenience entry points
# ---------------------------------------------------------------------------

def run_pipeline_from_url(
    content_text: str,
    content_title: str,
    source_type: str,
    level: str = "beginner",
    provider: str = "claude",
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
) -> str:
    """Convenience function: generate PPT from URL content.

    Args:
        content_text: Extracted clean text from the URL
        content_title: Title of the source page/video
        source_type: "webpage" or "youtube"
        level: beginner / intermediate / advanced
        provider: claude / openai
        api_key: Optional API key override
        base_url: Optional custom API base URL
        model: Optional model name override

    Returns:
        Path to the generated .pptx file
    """
    llm = create_llm(provider, api_key=api_key, base_url=base_url, model=model)
    search = create_search_engine("duckduckgo")  # not used for URL mode
    orchestrator = AgentOrchestrator(llm, search)
    return orchestrator.run_from_url(
        content_text=content_text,
        content_title=content_title,
        source_type=source_type,
        level=level,
    )


def run_pipeline(
    topic: str,
    level: str = "beginner",
    provider: str = "claude",
    search_engine: str = "duckduckgo",
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    prior_context: str = "",
) -> str:
    """Convenience function: create components and run the full pipeline.

    Args:
        topic: What to learn about
        level: beginner / intermediate / advanced
        provider: claude / openai
        search_engine: duckduckgo / tavily
        api_key: Optional API key override
        base_url: Optional custom API base URL
        model: Optional model name override
        prior_context: Optional context from prior learning sessions

    Returns:
        Path to the generated .pptx file
    """
    llm = create_llm(provider, api_key=api_key, base_url=base_url, model=model)
    search = create_search_engine(search_engine)
    orchestrator = AgentOrchestrator(llm, search)
    return orchestrator.run(topic, level=level, prior_context=prior_context)
