# AI Learning PPT Agent

输入一个话题或链接，AI 自动搜索资料、整理内容、生成一份根据你知识水平定制的学习 PPT。

## 核心功能

- **话题学习** — 输入任意想学的话题（如"反向传播原理"），AI 自动搜索网络资料并生成教学 PPT
- **链接总结** — 粘贴网页文章或 YouTube 视频链接，AI 提取内容并生成摘要 PPT
- **知识水平适配** — 支持 Beginner / Intermediate / Advanced 三档，内容深度自动调整
- **记忆功能** — 记录每次学习历史，下次遇到相似话题会提示升级难度
- **多模型支持** — Claude、OpenAI、DeepSeek、通义千问、智谱 GLM、自定义代理，配 Base URL 即可
- **持续对话** — 一次启动可多次生成，不需要反复重启

## 环境配置

### 1. 安装 Python

需要 Python 3.12+，[官网下载](https://www.python.org/downloads/)。

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API Key

复制 `.env.example` 为 `.env`，填入你的 API Key：

```env
# 二选一即可，程序会自动检测你配了哪个
ANTHROPIC_API_KEY=sk-ant-api-你的Key       # Claude
OPENAI_API_KEY=sk-你的Key                  # OpenAI / 兼容接口

# 如果用 DeepSeek 等兼容接口，还需配 Base URL 和模型名：
OPENAI_BASE_URL=https://api.deepseek.com
OPENAI_MODEL=deepseek-v4-pro
```

## 启动

```bash
# 方式一：交互模式（推荐）
python main.py

# 方式二：直接指定话题
python main.py --topic "机器学习基础" --level beginner

# 方式三：配好 PATH 后，终端任意位置输入
learning
```

> **配 PATH**：把项目目录 `D:\vide_coding\Studing_Agent` 加到系统 PATH 环境变量中，之后任意位置输入 `learning` 即可启动。

## 使用示例

### 话题学习

```
What do you want to learn? > 我想了解 Transformer 注意力机制

  Topic    : 我想了解 Transformer 注意力机制
  Level    : beginner
  LLM      : openai
  Search   : duckduckgo

  Working...

==================================================
  PPT generated successfully!
  File: output/Transformer注意力机制_20260524_143000.pptx
==================================================
```

### 链接总结

```
What do you want to learn? > https://www.youtube.com/watch?v=xxxxx

  URL      : https://www.youtube.com/watch?v=xxxxx
  Level    : intermediate

  Extracting content from URL ...
  Source   : youtube
  Title    : YouTube Video (xxxxx)
  Text length: 8421 chars

  Generating PPT from content ...

==================================================
  PPT generated successfully!
  File: output/url_YouTube_Video_20260524_150000.pptx
==================================================
```

### 记忆提示

```
What do you want to learn? > Transformer 深入理解

  [Memory] You studied "Transformer 注意力机制" before at beginner level.
           Suggest upgrading from beginner to intermediate this time?
           Change level to intermediate? (y/n) [y]:
```

## 命令参考

| 命令 | 说明 |
|---|---|
| `<话题>` | 输入一个想学的话题，生成 PPT |
| `<URL>` | 粘贴网页或 YouTube 链接，提取内容生成 PPT |
| `:settings` | 查看/修改当前设置（知识水平、模型等） |
| `:history` | 查看历史学习记录 |
| `:help` | 显示帮助 |
| `:quit` / `:q` | 退出 |

## CLI 参数

| 参数 | 简写 | 说明 | 默认值 |
|---|---|---|---|
| `--topic` | `-t` | 学习话题 | — |
| `--level` | `-l` | 知识水平：beginner / intermediate / advanced | beginner |
| `--provider` | `-p` | LLM 提供商：claude / openai | 自动检测 |
| `--model` | `-m` | 模型名（如 deepseek-v4-pro） | 从 .env 读取 |
| `--base-url` | — | 自定义 API 地址 | 从 .env 读取 |
| `--api-key` | `-k` | API Key（不推荐，建议用 .env） | 从 .env 读取 |
| `--search` | `-s` | 搜索引擎：duckduckgo / tavily | duckduckgo |
| `--output` | `-o` | 自定义输出路径 | 自动生成 |

## 国内模型配置示例

### DeepSeek

```env
OPENAI_API_KEY=你的DeepSeek Key
OPENAI_BASE_URL=https://api.deepseek.com
OPENAI_MODEL=deepseek-v4-pro
```

### 通义千问

```env
OPENAI_API_KEY=你的DashScope Key
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
OPENAI_MODEL=qwen-plus
```

### 智谱 GLM

```env
OPENAI_API_KEY=你的智谱 Key
OPENAI_BASE_URL=https://open.bigmodel.cn/api/paas/v4
OPENAI_MODEL=glm-4
```

## 项目结构

```
Studing_Agent/
├── main.py                    # 程序入口
├── learning.bat               # 一键启动脚本
├── requirements.txt           # Python 依赖
├── .env.example               # 配置模板
├── src/
│   ├── config.py              # 配置管理（Key、URL、模型）
│   ├── utils.py               # 工具（语言检测、文件名安全处理）
│   ├── cli/app.py             # CLI 交互界面
│   ├── llm/                   # LLM 适配层
│   │   ├── base.py            # 抽象接口
│   │   ├── claude.py          # Claude 适配器
│   │   └── openai.py          # OpenAI / 兼容接口适配器
│   ├── search/                # 网络搜索
│   │   ├── base.py            # 搜索抽象接口
│   │   ├── duckduckgo.py      # 免费搜索（默认）
│   │   └── tavily.py          # 付费搜索（可选）
│   ├── content/               # 内容提取
│   │   └── fetcher.py         # 网页正文 / YouTube 字幕提取
│   ├── ppt/                   # PPT 生成
│   │   ├── template.py        # 配色、字体、布局
│   │   ├── content_planner.py # 内容 → 幻灯片方案
│   │   └── generator.py       # python-pptx 生成 .pptx
│   └── agent/                 # 核心编排
│       ├── orchestrator.py    # 搜索 → 整理 → 生成全流程
│       └── history.py         # 学习记录与记忆匹配
├── output/                    # PPT 输出目录
└── history/                   # 学习记录（自动生成）
```

## 技术栈

- **LLM**：`anthropic` + `openai` SDK，支持所有 OpenAI 兼容接口
- **搜索**：`ddgs`（免费）+ `tavily-python`（可选付费）
- **内容提取**：`trafilatura`（网页）+ `youtube-transcript-api`（YouTube 字幕）
- **PPT 生成**：`python-pptx`
- **CLI 美化**：`rich`
