#!/usr/bin/env python3
"""
Builds the two Vault deliverables from a single data source:
  - vault/index.html          (standalone dark-mode webpage, zero external assets)
  - ULTIMATE_AI_VAULT.md      (markdown version for GitHub README / Gist / Notion)

Run:  python3 build_vault.py
"""

import datetime as dt
import html
import json
import os
from email.utils import format_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HISTORY_FILE = ROOT / "data" / "history_cloud.json"
DEFAULT_SITE_URL = os.getenv("SITE_URL", "https://kaiz3n-ios.github.io/your-ai-radar").rstrip("/")
DEFAULT_CHANNEL_HANDLE = os.getenv("CHANNEL_HANDLE", "@yourairadar").strip()
if DEFAULT_CHANNEL_HANDLE and not DEFAULT_CHANNEL_HANDLE.startswith("@"):
    DEFAULT_CHANNEL_HANDLE = "@" + DEFAULT_CHANNEL_HANDLE
DEFAULT_CHANNEL_URL = f"https://t.me/{DEFAULT_CHANNEL_HANDLE.lstrip('@')}"
DEFAULT_BOT_USERNAME = os.getenv("BOT_USERNAME", "yourairadarbot").strip().lstrip("@")
DEFAULT_BOT_URL = f"https://t.me/{DEFAULT_BOT_USERNAME}?start=vault"
DEFAULT_REPO_URL = "https://github.com/Kaiz3n-ios/your-ai-radar"

# ---------------------------------------------------------------------------
# VAULT DATA — every entry verified as a real, public, free-to-use resource.
# Columns: (category, name, url, description)
# ---------------------------------------------------------------------------

VAULT = [
    # ======================= LOCAL AI RUNTIMES / INFERENCE =======================
    ("Local AI", "Ollama", "https://github.com/ollama/ollama",
     "One-command local LLM runner. `ollama run llama3` and you're chatting offline. The #1 free local AI tool."),
    ("Local AI", "llama.cpp", "https://github.com/ggml-org/llama.cpp",
     "The C/C++ engine that made local AI possible. Runs GGUF models on CPU, CUDA, Metal, Vulkan."),
    ("Local AI", "llamafile", "https://github.com/Mozilla-Ocho/llamafile",
     "Single-file executable LLM. Download one file, run it, get a chat UI. Nothing to install."),
    ("Local AI", "LM Studio", "https://lmstudio.ai",
     "Free desktop GUI for local models with a built-in OpenAI-compatible server on port 1234."),
    ("Local AI", "vLLM", "https://github.com/vllm-project/vllm",
     "High-throughput inference server. The standard for self-hosted production APIs."),
    ("Local AI", "SGLang", "https://github.com/sgl-project/sglang",
     "Fast structured-generation runtime with RadixAttention. Great for agents and tool-calling."),
    ("Local AI", "llama-cpp-python", "https://github.com/abetlen/llama-cpp-python",
     "Python bindings for llama.cpp — drop-in OpenAI-style API inside your own scripts."),
    ("Local AI", "ExLlamaV2", "https://github.com/turboderp-org/exllamav2",
     "Extremely fast quantized inference for modern GPUs. Best-in-class EXL2 speed."),
    ("Local AI", "Ollama WebUI / Open WebUI", "https://github.com/open-webui/open-webui",
     "A gorgeous self-hosted ChatGPT-style UI for Ollama and any OpenAI-compatible endpoint."),
    ("Local AI", "Jan", "https://github.com/menloresearch/jan",
     "Open-source desktop ChatGPT alternative. 100% offline, no account, one installer."),
    ("Local AI", "GPT4All", "https://github.com/nomic-ai/gpt4all",
     "Run local LLMs on any laptop CPU. Includes a clean desktop chat app + Python SDK."),
    ("Local AI", "text-generation-webui", "https://github.com/oobabooga/text-generation-webui",
     "The classic all-in-one web UI for local models — supports every loader and quant format."),
    ("Local AI", "LiteLLM", "https://github.com/BerriAI/litellm",
     "One Python/OpenAI-style interface for 100+ providers (OpenAI, Gemini, Groq, Ollama). Swap models with one string."),
    ("Local AI", "One API", "https://github.com/songquanpeng/one-api",
     "Self-hosted LLM API gateway: one key, many providers, usage tracking and load balancing."),

    # ======================= FREE LLM APIs & CREDITS =======================
    ("Free APIs", "Free LLM API Resources", "https://github.com/cheahjs/free-llm-api-resources",
     "The definitive community-maintained list of every free LLM API tier (updated constantly). Bookmark this one."),
    ("Free APIs", "Google AI Studio (Gemini)", "https://aistudio.google.com/apikey",
     "Free API key for Gemini Flash models with a generous daily request quota. Best free vision + long context."),
    ("Free APIs", "Groq Console", "https://console.groq.com",
     "Free tier running Llama/Qwen on LPUs at 300+ tokens/sec. Insanely fast for agents."),
    ("Free APIs", "Cerebras Inference", "https://cloud.cerebras.ai",
     "Free tier with ~1000+ tokens/sec inference. Fastest public endpoints available."),
    ("Free APIs", "OpenRouter (free models)", "https://openrouter.ai/models?max_price=0",
     "Dozens of `:free` models behind one key. Great for prototyping without spending anything."),
    ("Free APIs", "GitHub Models", "https://github.com/marketplace/models",
     "Every GitHub account gets free access to frontier models (GPT, Llama, Mistral) via a PAT."),
    ("Free APIs", "Mistral La Plateforme", "https://console.mistral.ai",
     "Free experimental tier including Mistral Small / Codestral. Strong European option."),
    ("Free APIs", "Cloudflare Workers AI", "https://developers.cloudflare.com/workers-ai/",
     "Free daily neuron allocation for hosted Llama, Whisper, embeddings and image models at the edge."),
    ("Free APIs", "Hugging Face Inference", "https://huggingface.co/docs/api-inference",
     "Free monthly inference credits across thousands of open models, plus free Spaces hosting."),
    ("Free APIs", "NVIDIA NIM", "https://build.nvidia.com",
     "Free API credits for hosted open models (Llama, Nemotron, DeepSeek) with an OpenAI-compatible endpoint."),

    # ======================= AGENTS & AUTOMATION =======================
    ("Agents", "n8n", "https://github.com/n8n-io/n8n",
     "Fair-code workflow automation with native AI nodes. Self-host free forever — the backbone of AI side hustles."),
    ("Agents", "Dify", "https://github.com/langgenius/dify",
     "Visual LLM app builder: RAG, agents, workflows, API + embeddable chat widget. Self-host for $0."),
    ("Agents", "Langflow", "https://github.com/langflow-ai/langflow",
     "Drag-and-drop visual builder for LangChain agents. Exports to a real API instantly."),
    ("Agents", "Flowise", "https://github.com/FlowiseAI/Flowise",
     "Low-code agent/chatflow builder. Ship a custom AI chatbot in an afternoon."),
    ("Agents", "AutoGPT", "https://github.com/Significant-Gravitas/AutoGPT",
     "The project that started the autonomous-agent wave. Now a visual agent platform."),
    ("Agents", "MetaGPT", "https://github.com/geekan/MetaGPT",
     "Multi-agent software company: give it a one-line spec, get PRD + design + code."),
    ("Agents", "CrewAI", "https://github.com/crewAIInc/crewAI",
     "Role-based multi-agent framework. Define a crew of specialists and let them collaborate."),
    ("Agents", "AutoGen", "https://github.com/microsoft/autogen",
     "Microsoft's framework for conversable multi-agent systems and tool use."),
    ("Agents", "LangGraph", "https://github.com/langchain-ai/langgraph",
     "Stateful, cyclic agent graphs with checkpointing. What most production agents actually run on."),
    ("Agents", "smolagents", "https://github.com/huggingface/smolagents",
     "Tiny code-writing agents in ~1k lines. Best repo to actually *read* to learn agents."),
    ("Agents", "PydanticAI", "https://github.com/pydantic/pydantic-ai",
     "Type-safe agent framework from the Pydantic team. Structured outputs that never break."),
    ("Agents", "Agno", "https://github.com/agno-agi/agno",
     "Blazing-fast agent framework with memory, knowledge and multi-modal tools built in."),
    ("Agents", "OpenAI Agents SDK", "https://github.com/openai/openai-agents-python",
     "Official lightweight agents + handoffs + guardrails + tracing. Provider-agnostic."),
    ("Agents", "Semantic Kernel", "https://github.com/microsoft/semantic-kernel",
     "Enterprise-grade LLM orchestration for C#, Python and Java."),
    ("Agents", "Activepieces", "https://github.com/activepieces/activepieces",
     "MIT-licensed Zapier alternative with AI pieces. Unlimited self-hosted automations, free."),
    ("Agents", "browser-use", "https://github.com/browser-use/browser-use",
     "Let an LLM drive a real browser. The fastest way to automate any website with AI."),
    ("Agents", "Stagehand", "https://github.com/browserbase/stagehand",
     "AI browser automation that mixes Playwright code with natural-language actions."),

    # ======================= CODING COPILOTS (FREE) =======================
    ("Coding AI", "Cline", "https://github.com/cline/cline",
     "Autonomous coding agent inside VS Code. Reads files, writes code, runs terminal commands."),
    ("Coding AI", "Continue", "https://github.com/continuedev/continue",
     "Open-source IDE copilot. Point it at Ollama or any API — free forever, fully local option."),
    ("Coding AI", "Aider", "https://github.com/Aider-AI/aider",
     "AI pair-programming in your terminal with automatic git commits. Best git-aware coding agent."),
    ("Coding AI", "OpenHands", "https://github.com/All-Hands-AI/OpenHands",
     "Open platform for AI software engineers (formerly OpenDevin). Browses, codes, tests."),
    ("Coding AI", "Goose", "https://github.com/block/goose",
     "Block's open-source local AI agent that installs, executes and edits code on your machine."),
    ("Coding AI", "Roo Code", "https://github.com/RooCodeInc/Roo-Code",
     "VS Code agent with custom modes (architect / coder / debugger) and multi-model support."),
    ("Coding AI", "Gemini CLI", "https://github.com/google-gemini/gemini-cli",
     "Google's open-source terminal agent with a very large free-tier quota."),
    ("Coding AI", "Qwen Code", "https://github.com/QwenLM/qwen-code",
     "Free CLI coding agent tuned for Qwen3-Coder with generous hosted limits."),
    ("Coding AI", "OpenAI Codex CLI", "https://github.com/openai/codex",
     "OpenAI's lightweight open-source coding agent that runs locally in your terminal."),
    ("Coding AI", "Tabby", "https://github.com/TabbyML/tabby",
     "Self-hosted GitHub Copilot alternative. Runs on your own GPU, zero data leaves your box."),
    ("Coding AI", "SWE-agent", "https://github.com/SWE-agent/SWE-agent",
     "Princeton's research agent that turns GitHub issues into pull requests."),
    ("Coding AI", "Void", "https://github.com/voideditor/void",
     "Open-source AI-native code editor (Cursor alternative) with bring-your-own-key."),
    ("Coding AI", "Cody", "https://github.com/sourcegraph/cody",
     "Sourcegraph's free AI coding assistant with full-repo context. Self-hostable for teams."),

    # ======================= RAG, SEARCH & DATA =======================
    ("RAG & Data", "RAGFlow", "https://github.com/infiniflow/ragflow",
     "Deep-document-understanding RAG engine with a clean UI. Handles tables, scans, complex PDFs."),
    ("RAG & Data", "LlamaIndex", "https://github.com/run-llama/llama_index",
     "The data framework for LLM apps — 100+ loaders, indexes, retrievers, agents."),
    ("RAG & Data", "Haystack", "https://github.com/deepset-ai/haystack",
     "Production RAG pipelines from deepset. Composable, evaluation-first."),
    ("RAG & Data", "Chroma", "https://github.com/chroma-core/chroma",
     "The easiest open-source vector database. `pip install chromadb` and you're retrieving."),
    ("RAG & Data", "Qdrant", "https://github.com/qdrant/qdrant",
     "Rust vector search engine with filtering, hybrid search and a free cloud tier."),
    ("RAG & Data", "Milvus", "https://github.com/milvus-io/milvus",
     "Billion-scale vector database built for production semantic search."),
    ("RAG & Data", "LanceDB", "https://github.com/lancedb/lancedb",
     "Embedded vector DB with zero setup — the SQLite of vector search."),
    ("RAG & Data", "pgvector", "https://github.com/pgvector/pgvector",
     "Vector similarity search inside Postgres. If you already run Postgres, start here."),
    ("RAG & Data", "FAISS", "https://github.com/facebookresearch/faiss",
     "Meta's battle-tested library for billion-scale similarity search on CPU/GPU."),
    ("RAG & Data", "Unstructured", "https://github.com/Unstructured-IO/unstructured",
     "Turn any PDF/DOCX/HTML/email into clean LLM-ready chunks."),
    ("RAG & Data", "Docling", "https://github.com/docling-project/docling",
     "IBM's document converter — PDFs to structured markdown with layout + tables preserved."),
    ("RAG & Data", "MarkItDown", "https://github.com/microsoft/markitdown",
     "Microsoft's universal-to-Markdown converter. Perfect pre-processing for RAG."),
    ("RAG & Data", "Firecrawl", "https://github.com/mendableai/firecrawl",
     "Turn any website into LLM-ready markdown at scale. Self-host free."),
    ("RAG & Data", "Crawl4AI", "https://github.com/unclecode/crawl4ai",
     "Open-source LLM-friendly crawler. Free alternative to paid scraping APIs."),
    ("RAG & Data", "Jina Reader", "https://github.com/jina-ai/reader",
     "Prefix any URL with r.jina.ai to get clean markdown. Free, no key required."),
    ("RAG & Data", "MinerU", "https://github.com/opendatalab/MinerU",
     "High-accuracy PDF → markdown for scientific papers, formulas and tables included."),
    ("RAG & Data", "sqlite-vec", "https://github.com/asg017/sqlite-vec",
     "Vector search in a single SQLite file. Absurdly simple local RAG."),

    # ======================= IMAGE / VIDEO / AUDIO =======================
    ("Media AI", "ComfyUI", "https://github.com/comfyanonymous/ComfyUI",
     "Node-based diffusion engine. The most powerful free image/video generation UI on earth."),
    ("Media AI", "Stable Diffusion WebUI", "https://github.com/AUTOMATIC1111/stable-diffusion-webui",
     "The classic one-click SD interface. Enormous ecosystem of extensions."),
    ("Media AI", "InvokeAI", "https://github.com/invoke-ai/InvokeAI",
     "Professional creative studio for local image generation with unified canvas."),
    ("Media AI", "Forge", "https://github.com/lllyasviel/stable-diffusion-webui-forge",
     "Optimized WebUI fork — faster, lower VRAM, same extensions."),
    ("Media AI", "Diffusers", "https://github.com/huggingface/diffusers",
     "Hugging Face's library for state-of-the-art diffusion models in PyTorch."),
    ("Media AI", "LTX-Video", "https://github.com/Lightricks/LTX-Video",
     "Fast open-source text-to-video generation that runs on consumer GPUs."),
    ("Media AI", "Whisper", "https://github.com/openai/whisper",
     "OpenAI's speech recognition — transcribe any language, GPU or CPU, free."),
    ("Media AI", "faster-whisper", "https://github.com/SYSTRAN/faster-whisper",
     "4x faster Whisper with lower memory using CTranslate2. What you should actually deploy."),
    ("Media AI", "whisper.cpp", "https://github.com/ggml-org/whisper.cpp",
     "Whisper in pure C/C++. Runs on a Raspberry Pi, no GPU or Python needed."),
    ("Media AI", "Kokoro TTS", "https://github.com/hexgrad/kokoro",
     "82M-parameter text-to-speech that sounds better than paid APIs. Runs on CPU."),
    ("Media AI", "Piper", "https://github.com/rhasspy/piper",
     "Fast, lightweight neural TTS for home automation and edge devices."),
    ("Media AI", "Fish Speech", "https://github.com/fishaudio/fish-speech",
     "Open multilingual TTS + voice cloning with a few seconds of reference audio."),
    ("Media AI", "OpenVoice", "https://github.com/myshell-ai/OpenVoice",
     "Instant voice cloning + tone/emotion control from MyShell, MIT licensed."),
    ("Media AI", "RVC", "https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI",
     "Retrieval-based voice conversion — train a voice model on 10 minutes of audio."),
    ("Media AI", "Bark", "https://github.com/suno-ai/bark",
     "Suno's text-to-audio model: speech, music, laughter, sound effects."),
    ("Media AI", "PaddleOCR", "https://github.com/PaddlePaddle/PaddleOCR",
     "Best open-source OCR. 100+ languages, tables, layouts, documents."),
    ("Media AI", "Tesseract", "https://github.com/tesseract-ocr/tesseract",
     "The free OCR standard, maintained by Google since 2006."),
    ("Media AI", "Deep-Live-Cam", "https://github.com/hacksider/Deep-Live-Cam",
     "Real-time face swap / deepfake with a single image. Very popular, use ethically."),
    ("Media AI", "rembg", "https://github.com/danielgatis/rembg",
     "Remove image backgrounds locally, free, no API limits. Also a CLI."),
    ("Media AI", "Real-ESRGAN", "https://github.com/xinntao/Real-ESRGAN",
     "Free upscaling and face restoration for images and video."),

    # ======================= PROMPTS & LEARNING =======================
    ("Prompts & Learning", "Leaked System Prompts", "https://github.com/asgeirtj/system_prompts_leaks",
     "Actual system prompts behind ChatGPT, Claude, Cursor, v0 and friends. Best prompt-engineering study material."),
    ("Prompts & Learning", "Fabric", "https://github.com/danielmiessler/fabric",
     "Daniel Miessler's library of 200+ battle-tested prompt patterns, usable as a CLI."),
    ("Prompts & Learning", "Prompt Engineering Guide", "https://github.com/dair-ai/Prompt-Engineering-Guide",
     "DAIR.AI's comprehensive, free course on prompting techniques. Start here for the fundamentals."),
    ("Prompts & Learning", "Awesome ChatGPT Prompts", "https://github.com/f/awesome-chatgpt-prompts",
     "The famous prompt collection that kick-started the whole genre. 100k+ stars."),
    ("Prompts & Learning", "LLM Course", "https://github.com/mlabonne/llm-course",
     "Maxime Labonne's roadmap + Colab notebooks from theory to fine-tuning. Free and world-class."),
    ("Prompts & Learning", "LLMs From Scratch", "https://github.com/rasbt/LLMs-from-scratch",
     "Build a GPT from zero in PyTorch, step by step, with the book's code."),
    ("Prompts & Learning", "nanoGPT", "https://github.com/karpathy/nanoGPT",
     "Karpathy's 300-line GPT. The single best file to read to understand transformers."),
    ("Prompts & Learning", "AI for Beginners", "https://github.com/microsoft/AI-For-Beginners",
     "Microsoft's 12-week free curriculum covering neural nets, NLP, CV and more."),
    ("Prompts & Learning", "Generative AI for Beginners", "https://github.com/microsoft/generative-ai-for-beginners",
     "21 free lessons on building generative AI apps. Comes with runnable code."),
    ("Prompts & Learning", "Anthropic Cookbook", "https://github.com/anthropics/anthropic-cookbook",
     "Official recipes for tool use, RAG, vision and agent design patterns."),
    ("Prompts & Learning", "OpenAI Cookbook", "https://github.com/openai/openai-cookbook",
     "Production-grade examples for embeddings, function calling, evals and structured output."),
    ("Prompts & Learning", "Hugging Face Agents Course", "https://github.com/huggingface/agents-course",
     "Free certified course on building AI agents with smolagents, LlamaIndex and LangGraph."),
    ("Prompts & Learning", "Made With ML", "https://github.com/GokuMohandas/Made-With-ML",
     "End-to-end MLOps course: data, training, serving, monitoring. Extremely practical."),
    ("Prompts & Learning", "Designing ML Systems", "https://github.com/chiphuyen/machine-learning-systems-design",
     "Chip Huyen's free guide to ML system design interviews and architecture."),
    ("Prompts & Learning", "Applied ML", "https://github.com/eugeneyan/applied-ml",
     "Case studies of how real companies put ML into production. Great for credibility fast."),
    ("Prompts & Learning", "Awesome LLM", "https://github.com/Hannibal046/Awesome-LLM",
     "Curated map of every important LLM paper, framework and tool."),

    # ======================= SELF-HOSTED MONEY SAVERS =======================
    ("Self-Hosted", "Supabase", "https://github.com/supabase/supabase",
     "Open-source Firebase alternative: Postgres, auth, storage, edge functions. Self-host free."),
    ("Self-Hosted", "Appwrite", "https://github.com/appwrite/appwrite",
     "All-in-one backend (auth, DB, storage, functions) with a generous free cloud tier."),
    ("Self-Hosted", "Cal.com", "https://github.com/calcom/cal.com",
     "Open-source Calendly. Free scheduling plus a paid-tier SaaS you could resell."),
    ("Self-Hosted", "Twenty", "https://github.com/twentyhq/twenty",
     "Modern open-source CRM (Salesforce alternative). Self-host free."),
    ("Self-Hosted", "Hoppscotch", "https://github.com/hoppscotch/hoppscotch",
     "Free Postman alternative that runs in a browser tab."),
    ("Self-Hosted", "Stirling PDF", "https://github.com/Stirling-Tools/Stirling-PDF",
     "50+ PDF tools (merge, OCR, sign, compress) fully local. Kills a paid subscription instantly."),
    ("Self-Hosted", "Immich", "https://github.com/immich-app/immich",
     "Google Photos replacement with AI search and face recognition, self-hosted."),
    ("Self-Hosted", "IT-Tools", "https://github.com/CorentinTh/it-tools",
     "80+ hand-crafted developer utilities (hashes, JWT, cron, converters) in one page."),
    ("Self-Hosted", "Umami", "https://github.com/umami-software/umami",
     "Privacy-first Google Analytics alternative. Free and cookieless."),
    ("Self-Hosted", "Plausible", "https://github.com/plausible/analytics",
     "Lightweight open-source web analytics. Self-host or use their cheap CE tier."),
    ("Self-Hosted", "Listmonk", "https://github.com/knadh/listmonk",
     "Self-hosted newsletter + mailing list manager. Run a paid newsletter for $0."),
    ("Self-Hosted", "Ghost", "https://github.com/TryGhost/Ghost",
     "Professional publishing platform with memberships and paid subscriptions built in."),
    ("Self-Hosted", "Postiz", "https://github.com/gitroomhq/postiz-app",
     "Open-source social media scheduler — queue your AI tips to X, LinkedIn and Telegram at once."),

    # ======================= FREE INFRA FOR 24/7 RUNNING =======================
    ("Free Infra", "GitHub Actions", "https://docs.github.com/en/actions",
     "2,000 free compute minutes/month for automated scraping, posting and cron jobs. Free forever for public repos."),
    ("Free Infra", "Cloudflare Workers", "https://workers.cloudflare.com",
     "100,000 free requests/day serverless functions + KV storage. The best free bot hosting on the internet."),
    ("Free Infra", "Cloudflare Pages", "https://pages.cloudflare.com",
     "Free static hosting with unlimited bandwidth. Perfect for your Vault page."),
    ("Free Infra", "GitHub Pages", "https://pages.github.com",
     "Free static site hosting straight from a repo. Zero config, custom domain supported."),
    ("Free Infra", "Vercel", "https://vercel.com",
     "Free hobby tier for Next.js apps and serverless endpoints (non-commercial use)."),
    ("Free Infra", "Hugging Face Spaces", "https://huggingface.co/spaces",
     "Free hosting for Gradio/Streamlit AI demos, including free CPU and some GPU time."),
    ("Free Infra", "Google Colab", "https://colab.research.google.com",
     "Free GPU notebooks. Run fine-tuning and batch AI jobs without owning hardware."),
    ("Free Infra", "Kaggle Notebooks", "https://www.kaggle.com/code",
     "Free 30 hours/week of GPU time (T4/P100) plus free datasets and competitions."),
    ("Free Infra", "Oracle Cloud Always Free", "https://www.oracle.com/cloud/free/",
     "Genuinely free-forever ARM VMs (up to 4 OCPU / 24GB RAM). The best free VPN/bot server."),
    ("Free Infra", "Uptime Kuma", "https://github.com/louislam/uptime-kuma",
     "Self-hosted uptime monitor so you know the second your bot or site dies."),
    ("Free Infra", "Dozzle", "https://github.com/amir20/dozzle",
     "Free real-time web log viewer for Docker — debug your self-hosted stack fast."),
    ("Free Infra", "Caddy", "https://github.com/caddyserver/caddy",
     "Automatic HTTPS with one line of config. Free TLS for every self-hosted app."),
]

CATEGORY_ORDER = [
    "Local AI", "Free APIs", "Agents", "Coding AI", "RAG & Data", "Media AI",
    "Prompts & Learning", "Self-Hosted", "Free Infra",
]

CATEGORY_META = {
    "Local AI": ("🧠", "Run frontier models on your own machine — no API bills, no rate limits, full privacy."),
    "Free APIs": ("🔑", "Free API keys and credit tiers. Never pay to prototype again."),
    "Agents": ("🤖", "Frameworks and automation platforms that turn prompts into working products."),
    "Coding AI": ("💻", "Free coding copilots and autonomous software engineers."),
    "RAG & Data": ("📚", "Vector databases, parsers and crawlers for giving LLMs your own data."),
    "Media AI": ("🎨", "Images, video, voice and OCR — all free and mostly local."),
    "Prompts & Learning": ("🎓", "Prompt libraries, courses and the best repos to actually learn from."),
    "Self-Hosted": ("🏠", "Free open-source replacements that cancel paid subscriptions."),
    "Free Infra": ("☁️", "Where to run everything 24/7 without paying or needing home internet."),
}

MONETIZATION = [
    ("Affiliate links", "Every post includes a VPS / domain / course affiliate link. Telegram channels in the AI niche "
                        "commonly convert 1–3% of clicks; 1,000 views/day can produce real monthly income."),
    ("Sponsored posts", "Once you pass ~2,000 subscribers, AI tool founders pay for a single post or a pinned week. "
                        "Publish a simple rate card: per post, per week pinned, per month bundle."),
    ("Freemium Vault", "Free Vault tier via referrals (what this bot does) → paid Pro pack with 300+ repos, "
                       "prompt packs and a Notion tracker. Sell via Gumroad, Lemon Squeezy or PayPal."),
    ("Consulting / builds", "Your scraper + bot setup is itself a product. Offer 'done-for-you Telegram growth bot' "
                            "for $150–500 per client. One client beats months of affiliate clicks."),
    ("Paid private channel", "Keep the main channel free for reach and run a paid private group for build-alongs, "
                             "code reviews and weekly office hours."),
    ("Newsletter cross-sell", "Push Vault users into a free email list (Listmonk/Ghost) and monetize the list later "
                              "with sponsorships and your own products."),
]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def load_recent_drops(limit: int = 12) -> list[dict]:
    if not HISTORY_FILE.exists():
        return []
    try:
        raw = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            return []
    except Exception:
        return []
    items = [e for e in raw if isinstance(e, dict) and e.get("title") and e.get("url")]
    items.sort(key=lambda e: str(e.get("ts") or ""), reverse=True)
    return items[:limit]


def build_json_ld(total: int, drops: list[dict]) -> str:
    item_list = [
        {
            "@type": "ListItem",
            "position": idx,
            "name": name,
            "url": url,
            "description": desc,
        }
        for idx, (_, name, url, desc) in enumerate(VAULT, 1)
    ]
    faqs = [
        (
            "What are the best free local LLM tools in 2026?",
            "Popular free local AI runtimes include Ollama, llama.cpp, LM Studio, Jan, Open WebUI, vLLM, and GPT4All — all linked in the Local AI section of this vault.",
        ),
        (
            "Where can I get free AI API keys without a credit card?",
            "Google AI Studio (Gemini), Groq, Cerebras, OpenRouter (:free models), GitHub Models, Mistral La Plateforme, and Cloudflare Workers AI all offer free tiers to prototype AI apps.",
        ),
        (
            "How do I get daily trending open-source AI GitHub repos?",
            f"Join {DEFAULT_CHANNEL_HANDLE} on Telegram ({DEFAULT_CHANNEL_URL}) for 3 curated free AI GitHub repo drops every day plus a Sunday weekly roundup, or subscribe to the RSS feed.",
        ),
    ]
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "Your Ai Radar — Free AI Vault",
                "url": f"{DEFAULT_SITE_URL}/",
                "description": f"{total} free AI GitHub repos, free LLM APIs, local AI tools, agent frameworks, and daily trending AI drops.",
                "potentialAction": {
                    "@type": "SearchAction",
                    "target": f"{DEFAULT_SITE_URL}/?q={{search_term_string}}",
                    "query-input": "required name=search_term_string",
                },
            },
            {
                "@type": "CollectionPage",
                "name": f"The Ultimate Free AI Vault — {total} Free AI Tools, Repos & APIs (2026)",
                "url": f"{DEFAULT_SITE_URL}/",
                "description": f"Curated directory of {total} free open-source AI tools, local LLM runners, free API tiers, coding copilots, RAG stacks, and prompt libraries.",
                "inLanguage": "en",
                "isPartOf": {"@type": "WebSite", "url": f"{DEFAULT_SITE_URL}/"},
                "dateModified": (drops[0].get("ts", "")[:10] if drops and drops[0].get("ts") else dt.date.today().isoformat()),
                "mainEntity": {
                    "@type": "ItemList",
                    "numberOfItems": total,
                    "itemListElement": item_list[:50],
                },
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in faqs
                ],
            },
        ],
    }
    return json.dumps(graph, ensure_ascii=False).replace("</", "<\\/")


def build_html() -> str:
    grouped = {c: [e[1:] for e in VAULT if e[0] == c] for c in CATEGORY_ORDER}
    total = len(VAULT)
    drops = load_recent_drops(limit=6)
    latest_date = (
        drops[0].get("ts", "")[:10]
        if drops and drops[0].get("ts")
        else dt.date.today().isoformat()
    )

    nav = "\n".join(
        f'<a class="navchip" href="#cat-{i}" data-jump>{CATEGORY_META[c][0]} {esc(c)} '
        f'<span class="navcount">{len(grouped[c])}</span></a>'
        for i, c in enumerate(CATEGORY_ORDER)
    )

    drops_html = ""
    if drops:
        drop_cards = []
        for d in drops:
            title = esc(str(d.get("title", "")))
            url = esc(str(d.get("url", "")))
            summary = esc(str(d.get("summary") or d.get("description") or "").strip()[:180])
            stars = esc(str(d.get("stars") or ""))
            lang = esc(str(d.get("language") or "Open Source"))
            day = esc(str(d.get("ts") or "")[:10])
            drop_cards.append(f"""
        <article class="drop-card">
          <div class="card-top">
            <h3><a href="{url}" target="_blank" rel="noopener">{title}</a></h3>
            <span class="host">{day}</span>
          </div>
          <p>{summary}</p>
          <div class="drop-meta"><span>⭐ {stars}</span><span>{lang}</span></div>
        </article>""")
        drops_html = f"""
    <section class="section" id="latest-drops">
      <div class="sec-head">
        <h2><span class="ico">📡</span> Latest Daily Radar Drops</h2>
        <a class="count" href="feed.xml">RSS feed →</a>
      </div>
      <p class="blurb">Fresh open-source AI repos automatically discovered and posted to <a href="{esc(DEFAULT_CHANNEL_URL)}" target="_blank" rel="noopener" style="color:var(--acc)">{esc(DEFAULT_CHANNEL_HANDLE)}</a>. Updated {esc(latest_date)}.</p>
      <div class="grid">{''.join(drop_cards)}
      </div>
    </section>"""

    sections = []
    for i, cat in enumerate(CATEGORY_ORDER):
        icon, blurb = CATEGORY_META[cat]
        cards = []
        for name, url, desc in grouped[cat]:
            host = url.split("//", 1)[-1].split("/", 1)[0].replace("www.", "")
            search_blob = esc(f"{name} {desc} {cat} {host}".lower())
            cards.append(f"""
        <article class="card" data-search="{search_blob}">
          <div class="card-top">
            <h3><a href="{esc(url)}" target="_blank" rel="noopener">{esc(name)}</a></h3>
            <span class="host">{esc(host)}</span>
          </div>
          <p>{esc(desc)}</p>
        </article>""")
        sections.append(f"""
    <section class="section" id="cat-{i}">
      <div class="sec-head">
        <h2><span class="ico">{icon}</span> {esc(cat)}</h2>
        <span class="count">{len(grouped[cat])} tools</span>
      </div>
      <p class="blurb">{esc(blurb)}</p>
      <div class="grid">{''.join(cards)}
      </div>
    </section>""")

    mono_rows = "\n".join(
        f"""      <div class="mono"><h3>{esc(t)}</h3><p>{esc(d)}</p></div>""" for t, d in MONETIZATION
    )

    data_json = json.dumps(
        [{"c": c, "n": n, "u": u, "d": d} for c, n, u, d in VAULT], ensure_ascii=False
    ).replace("</", "<\\/")
    json_ld = build_json_ld(total, drops)
    og_image_url = f"{DEFAULT_SITE_URL}/og-image.svg"
    canonical_url = f"{DEFAULT_SITE_URL}/"
    favicon_uri = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='16' fill='%230b1220'/%3E%3Ccircle cx='32' cy='32' r='18' fill='none' stroke='%234ade9b' stroke-width='5'/%3E%3Ccircle cx='32' cy='32' r='6' fill='%235b8cff'/%3E%3C/svg%3E"
    page_title = f"The Ultimate Free AI Vault — {total} Free AI Tools, Repos & APIs (2026)"
    page_desc = (
        f"Curated directory of {total} genuinely free AI GitHub repos, free LLM API keys, "
        "local AI runners, AI agents, RAG stacks, and prompt libraries — plus daily AI drops on Telegram."
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(page_title)}</title>
<meta name="description" content="{esc(page_desc)}">
<meta name="keywords" content="free AI tools, open source AI, free LLM API keys, local LLM, Ollama, AI agents, GitHub AI repos, MCP servers, RAG tools, free AI vault, 2026">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="theme-color" content="#07090f">
<link rel="canonical" href="{esc(canonical_url)}">
<link rel="icon" type="image/svg+xml" href="{favicon_uri}">
<link rel="alternate" type="application/rss+xml" title="Your Ai Radar — Daily Free AI Repos" href="feed.xml">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Your Ai Radar">
<meta property="og:title" content="{esc(page_title)}">
<meta property="og:description" content="{esc(page_desc)}">
<meta property="og:url" content="{esc(canonical_url)}">
<meta property="og:image" content="{esc(og_image_url)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(page_title)}">
<meta name="twitter:description" content="{esc(page_desc)}">
<meta name="twitter:image" content="{esc(og_image_url)}">
<script type="application/ld+json">{json_ld}</script>
<style>
  *,*::before,*::after{{box-sizing:border-box}}
  :root{{
    --bg:#07090f; --bg2:#0c1018; --card:#101623; --card2:#141c2c;
    --line:#1e2738; --txt:#e8edf7; --mut:#8b98ad;
    --acc:#4ade9b; --acc2:#5b8cff; --gold:#f2c45a;
  }}
  html{{scroll-behavior:smooth}}
  body{{
    margin:0; background:
      radial-gradient(1100px 620px at 12% -12%, rgba(91,140,255,.20), transparent 62%),
      radial-gradient(900px 520px at 92% 4%, rgba(74,222,155,.14), transparent 60%),
      var(--bg);
    color:var(--txt); font-family:ui-sans-serif,-apple-system,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif;
    line-height:1.62; -webkit-font-smoothing:antialiased;
  }}
  .wrap{{max-width:1180px; margin:0 auto; padding:0 20px 90px}}
  header.hero{{padding:68px 0 34px; text-align:center}}
  .eyebrow{{
    display:inline-flex; align-items:center; gap:8px; font-size:12.5px; letter-spacing:.14em;
    text-transform:uppercase; color:var(--acc); border:1px solid rgba(74,222,155,.32);
    background:rgba(74,222,155,.08); padding:7px 15px; border-radius:999px; font-weight:700;
  }}
  h1{{
    font-size:clamp(2rem,5.2vw,3.5rem); line-height:1.08; margin:22px auto 16px; max-width:900px;
    letter-spacing:-.03em; font-weight:800;
  }}
  h1 .grad{{
    background:linear-gradient(100deg,var(--acc) 8%,#7ce0d0 38%,var(--acc2) 92%);
    -webkit-background-clip:text; background-clip:text; color:transparent;
  }}
  .sub{{color:var(--mut); font-size:clamp(1rem,1.5vw,1.13rem); max-width:720px; margin:0 auto 24px}}
  .hero-ctas{{display:flex; flex-wrap:wrap; gap:12px; justify-content:center; margin:0 auto 26px}}
  .btn{{
    display:inline-block; text-decoration:none; font-weight:700; font-size:14.5px;
    padding:12px 24px; border-radius:11px; background:linear-gradient(100deg,var(--acc),#39c9c0);
    color:#04120c; border:0; transition:.16s;
  }}
  .btn:hover{{filter:brightness(1.08); transform:translateY(-1px)}}
  .btn-ghost{{
    display:inline-block; text-decoration:none; font-weight:600; font-size:14.5px;
    padding:12px 22px; border-radius:11px; border:1px solid var(--line);
    background:var(--card); color:var(--txt); transition:.16s;
  }}
  .btn-ghost:hover{{border-color:rgba(91,140,255,.65); transform:translateY(-1px)}}
  .stats{{display:flex; flex-wrap:wrap; gap:10px; justify-content:center; margin-bottom:26px}}
  .stat{{
    background:var(--card); border:1px solid var(--line); border-radius:12px; padding:10px 17px;
    font-size:13.5px; color:var(--mut);
  }}
  .stat b{{color:var(--txt); font-size:15px}}
  .searchbox{{max-width:560px; margin:0 auto 26px; position:relative}}
  .searchbox input{{
    width:100%; padding:15px 18px 15px 46px; border-radius:13px; background:var(--card);
    border:1px solid var(--line); color:var(--txt); font-size:15px; outline:none;
  }}
  .searchbox input:focus{{border-color:rgba(91,140,255,.65); box-shadow:0 0 0 4px rgba(91,140,255,.13)}}
  .searchbox svg{{position:absolute; left:16px; top:50%; transform:translateY(-50%); opacity:.5}}
  nav.cats{{display:flex; flex-wrap:wrap; gap:8px; justify-content:center; margin-bottom:52px}}
  .navchip{{
    display:inline-flex; align-items:center; gap:7px; text-decoration:none; color:var(--mut);
    border:1px solid var(--line); background:var(--card); border-radius:999px;
    padding:8px 14px; font-size:13px; font-weight:600; transition:.16s;
  }}
  .navchip:hover{{color:var(--txt); border-color:rgba(91,140,255,.55); transform:translateY(-1px)}}
  .navcount{{
    background:rgba(91,140,255,.16); color:#a8c2ff; border-radius:999px;
    padding:1px 7px; font-size:11.5px; font-weight:700;
  }}
  .section{{margin-bottom:54px; scroll-margin-top:24px}}
  .sec-head{{display:flex; align-items:baseline; justify-content:space-between; gap:14px; flex-wrap:wrap}}
  .sec-head h2{{font-size:clamp(1.28rem,2.4vw,1.62rem); margin:0 0 4px; letter-spacing:-.02em}}
  .sec-head .ico{{margin-right:4px}}
  .count{{font-size:12px; color:var(--mut); border:1px solid var(--line); border-radius:999px; padding:3px 11px; text-decoration:none}}
  .blurb{{color:var(--mut); font-size:14.5px; margin:6px 0 20px; max-width:760px}}
  .grid{{display:grid; grid-template-columns:repeat(auto-fill,minmax(285px,1fr)); gap:13px}}
  .card,.drop-card{{
    background:linear-gradient(180deg,var(--card2),var(--card)); border:1px solid var(--line);
    border-radius:14px; padding:15px 16px; transition:.18s;
  }}
  .drop-card{{border-color:rgba(74,222,155,.28)}}
  .card:hover,.drop-card:hover{{transform:translateY(-2px); border-color:rgba(91,140,255,.5); box-shadow:0 14px 34px -18px rgba(0,0,0,.9)}}
  .card-top{{display:flex; align-items:baseline; justify-content:space-between; gap:10px; margin-bottom:6px}}
  .card h3,.drop-card h3{{font-size:15.5px; margin:0; letter-spacing:-.01em}}
  .card h3 a,.drop-card h3 a{{color:var(--txt); text-decoration:none}}
  .card h3 a:hover,.drop-card h3 a:hover{{color:var(--acc)}}
  .host{{font-size:11px; color:#61708a; font-family:ui-monospace,Menlo,Consolas,monospace; white-space:nowrap}}
  .card p,.drop-card p{{margin:0; font-size:13.4px; color:#a7b4c8; line-height:1.58}}
  .drop-meta{{display:flex; gap:12px; margin-top:10px; font-size:12px; color:#7fe3b8}}
  .empty{{display:none; text-align:center; color:var(--mut); padding:34px 0; font-size:15px}}
  .faq-grid{{display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:13px}}
  .faq-item{{background:var(--card); border:1px solid var(--line); border-radius:14px; padding:16px}}
  .faq-item h3{{margin:0 0 6px; font-size:15px; color:var(--txt)}}
  .faq-item p{{margin:0; font-size:13.4px; color:#a7b4c8}}
  .mono-wrap{{
    background:linear-gradient(180deg,rgba(242,196,90,.09),rgba(16,22,35,.7));
    border:1px solid rgba(242,196,90,.26); border-radius:18px; padding:26px 24px; margin-top:14px;
  }}
  .mono-wrap h2{{margin:0 0 6px; font-size:1.34rem; letter-spacing:-.02em}}
  .mono-wrap > p.lead{{color:var(--mut); font-size:14.5px; margin:0 0 20px; max-width:760px}}
  .mono-grid{{display:grid; grid-template-columns:repeat(auto-fill,minmax(290px,1fr)); gap:14px}}
  .mono{{background:rgba(8,11,18,.6); border:1px solid var(--line); border-radius:12px; padding:14px 16px}}
  .mono h3{{margin:0 0 5px; font-size:14.5px; color:var(--gold)}}
  .mono p{{margin:0; font-size:13.2px; color:#a7b4c8}}
  .cta{{
    margin-top:56px; text-align:center; border:1px solid var(--line); border-radius:18px;
    padding:34px 24px; background:linear-gradient(180deg,rgba(91,140,255,.12),transparent);
  }}
  .cta h2{{margin:0 0 8px; font-size:1.4rem}}
  .cta p{{color:var(--mut); margin:0 auto 18px; max-width:560px; font-size:14.5px}}
  footer{{margin-top:52px; text-align:center; color:#5d6b82; font-size:12.5px; line-height:1.9}}
  footer a{{color:#8294ae}}
  @media (max-width:560px){{
    header.hero{{padding:48px 0 26px}} .wrap{{padding:0 15px 70px}}
    .grid,.faq-grid{{grid-template-columns:1fr}}
  }}
</style>
</head>
<body id="top">
<div class="wrap">

  <header class="hero">
    <span class="eyebrow">● Curated by {esc(DEFAULT_CHANNEL_HANDLE)} · Updated {esc(latest_date)}</span>
    <h1>The Ultimate <span class="grad">Free AI Vault</span></h1>
    <p class="sub">{total} hand-picked GitHub repos, free LLM API keys, local-model runtimes, agent frameworks and
    prompt libraries — every single one free to use today, plus daily trending AI drops on Telegram.</p>

    <div class="hero-ctas">
      <a class="btn" href="{esc(DEFAULT_CHANNEL_URL)}" target="_blank" rel="noopener">📢 Join {esc(DEFAULT_CHANNEL_HANDLE)} — Daily Free AI Drops</a>
      <a class="btn-ghost" href="{esc(DEFAULT_BOT_URL)}" target="_blank" rel="noopener">🎁 Open Free Vault Bot</a>
    </div>

    <div class="stats">
      <div class="stat"><b>{total}</b> resources</div>
      <div class="stat"><b>{len(CATEGORY_ORDER)}</b> categories</div>
      <div class="stat"><b>$0</b> to start</div>
      <div class="stat"><b>3x/day</b> live radar drops</div>
    </div>

    <div class="searchbox">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true">
        <circle cx="11" cy="11" r="7"></circle><line x1="16.5" y1="16.5" x2="21" y2="21"></line>
      </svg>
      <input id="q" type="search" aria-label="Search free AI tools" placeholder="Search {total} tools… try 'rag', 'video', 'free api', 'telegram'" autocomplete="off">
    </div>

    <nav class="cats" aria-label="Categories">{nav}</nav>
  </header>

  <main>
  {drops_html}
  <div id="sections">{''.join(sections)}
  </div>
  <p class="empty" id="empty">No matches. Try a shorter keyword.</p>

  <section class="section" id="faq">
    <div class="sec-head">
      <h2><span class="ico">❓</span> Quick Answers</h2>
    </div>
    <div class="faq-grid">
      <div class="faq-item">
        <h3>What are the best free local LLM tools in 2026?</h3>
        <p>Start with Ollama, llama.cpp, LM Studio, Jan, Open WebUI, or vLLM — all free, open-source or free-desktop, and linked in the Local AI section above.</p>
      </div>
      <div class="faq-item">
        <h3>Where can I get free AI API keys?</h3>
        <p>Google AI Studio (Gemini), Groq, Cerebras, OpenRouter free models, GitHub Models, Mistral, and Cloudflare Workers AI all provide free developer tiers.</p>
      </div>
      <div class="faq-item">
        <h3>How do I get daily trending AI repos?</h3>
        <p>Join <a href="{esc(DEFAULT_CHANNEL_URL)}" target="_blank" rel="noopener" style="color:var(--acc)">{esc(DEFAULT_CHANNEL_HANDLE)}</a> on Telegram for 3 fresh repos daily plus a Sunday digest, or subscribe via <a href="feed.xml" style="color:var(--acc)">RSS</a>.</p>
      </div>
    </div>
  </section>

  <div class="mono-wrap">
    <h2>💰 How to actually make money with this</h2>
    <p class="lead">The Vault is the bait; these are the six revenue channels that AI-niche Telegram channels
    realistically run in 2026. Start with the first two, add the rest once you pass ~1,000 subscribers.</p>
    <div class="mono-grid">
{mono_rows}
    </div>
  </div>

  <div class="cta">
    <h2>Want the daily version?</h2>
    <p>New free AI repos, local tools and free API drops posted every day — no fluff, no paywall.</p>
    <div class="hero-ctas" style="margin-bottom:0">
      <a class="btn" href="{esc(DEFAULT_CHANNEL_URL)}" target="_blank" rel="noopener">Join {esc(DEFAULT_CHANNEL_HANDLE)} →</a>
      <a class="btn-ghost" href="https://t.me/share/url?url={esc(DEFAULT_CHANNEL_URL)}&amp;text=Daily%20free%20AI%20GitHub%20repos%20%26%20132-tool%20Free%20AI%20Vault" target="_blank" rel="noopener">📤 Share Channel</a>
    </div>
    <p style="margin:14px 0 0"><a href="#top" style="color:#8b98ad;font-size:13px">↑ Back to the top</a></p>
  </div>
  </main>

  <footer>
    Every link points to the official project page or repository. Nothing here is paid placement.<br>
    <a href="{esc(DEFAULT_CHANNEL_URL)}" target="_blank" rel="noopener">Telegram {esc(DEFAULT_CHANNEL_HANDLE)}</a> ·
    <a href="feed.xml">RSS Feed</a> ·
    <a href="sitemap.xml">Sitemap</a> ·
    <a href="llms.txt">llms.txt</a> ·
    <a href="{esc(DEFAULT_REPO_URL)}" target="_blank" rel="noopener">GitHub Source</a><br>
    Built with Your Ai Radar · Free to share, remix and host anywhere.
  </footer>
</div>

<script type="application/json" id="vault-data">{data_json}</script>
<script>
(function () {{
  var q = document.getElementById('q');
  var cards = Array.prototype.slice.call(document.querySelectorAll('.card'));
  var sections = Array.prototype.slice.call(document.querySelectorAll('.section'));
  var empty = document.getElementById('empty');

  function run() {{
    var term = (q.value || '').trim().toLowerCase();
    var shown = 0;
    cards.forEach(function (c) {{
      var hit = !term || c.getAttribute('data-search').indexOf(term) !== -1;
      c.style.display = hit ? '' : 'none';
      if (hit) shown++;
    }});
    sections.forEach(function (s) {{
      if (s.id === 'latest-drops' || s.id === 'faq') {{
        s.style.display = term ? 'none' : '';
        return;
      }}
      var any = s.querySelectorAll('.card:not([style*="none"])').length > 0;
      s.style.display = any ? '' : 'none';
    }});
    empty.style.display = shown ? 'none' : 'block';
  }}
  var params = new URLSearchParams(window.location.search);
  var initial = params.get('q');
  if (initial) {{ q.value = initial; run(); }}
  q.addEventListener('input', run);
  q.addEventListener('keydown', function (e) {{ if (e.key === 'Escape') {{ q.value = ''; run(); }} }});
  document.addEventListener('keydown', function (e) {{
    if ((e.key === '/' || (e.key === 'k' && (e.metaKey || e.ctrlKey))) && e.target !== q) {{
      e.preventDefault(); q.focus(); q.select();
    }}
  }});
}})();
</script>
</body>
</html>
"""


def build_robots() -> str:
    return "\n".join([
        "User-agent: *",
        "Allow: /",
        f"Sitemap: {DEFAULT_SITE_URL}/sitemap.xml",
        "",
    ])


def build_sitemap(lastmod: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{esc(DEFAULT_SITE_URL)}/</loc>
    <lastmod>{esc(lastmod)}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>{esc(DEFAULT_SITE_URL)}/feed.xml</loc>
    <lastmod>{esc(lastmod)}</lastmod>
    <changefreq>daily</changefreq>
    <priority>0.8</priority>
  </url>
</urlset>
"""


def build_feed(drops: list[dict]) -> str:
    now_rfc = format_datetime(dt.datetime.now(dt.timezone.utc))
    items_xml = []
    for d in drops:
        title = esc(str(d.get("title", "")))
        link = esc(str(d.get("url", "")))
        summary = str(d.get("summary") or d.get("description") or "").strip()
        stars = str(d.get("stars") or "")
        lang = str(d.get("language") or "Open Source")
        desc = esc(f"{summary} (Stars/Traction: {stars} · Stack: {lang}) — via {DEFAULT_CHANNEL_HANDLE}: {DEFAULT_CHANNEL_URL}")
        ts_raw = str(d.get("ts") or "")
        try:
            ts = dt.datetime.fromisoformat(ts_raw)
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=dt.timezone.utc)
            pub = format_datetime(ts)
        except Exception:
            pub = now_rfc
        guid = esc(str(d.get("key") or d.get("url") or title))
        items_xml.append(f"""    <item>
      <title>{title}</title>
      <link>{link}</link>
      <guid isPermaLink="false">{guid}</guid>
      <pubDate>{pub}</pubDate>
      <description>{desc}</description>
    </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Your Ai Radar — Daily Free AI Repos</title>
    <link>{esc(DEFAULT_SITE_URL)}/</link>
    <description>Daily free open-source AI GitHub repos, local LLM tools, free API tiers, and Show HN launches curated by {esc(DEFAULT_CHANNEL_HANDLE)}.</description>
    <language>en-us</language>
    <lastBuildDate>{now_rfc}</lastBuildDate>
    <atom:link href="{esc(DEFAULT_SITE_URL)}/feed.xml" rel="self" type="application/rss+xml" />
{chr(10).join(items_xml)}
  </channel>
</rss>
"""


def build_llms_txt() -> str:
    grouped = {c: [e[1:] for e in VAULT if e[0] == c] for c in CATEGORY_ORDER}
    lines = [
        "# Your Ai Radar — The Ultimate Free AI Vault",
        "",
        f"> Curated directory of {len(VAULT)} genuinely free AI GitHub repositories, free LLM API keys, local AI runtimes, agent frameworks, coding copilots, and prompt libraries. Updated daily on Telegram ({DEFAULT_CHANNEL_URL}).",
        "",
        "## Links",
        f"- Web Vault: {DEFAULT_SITE_URL}/",
        f"- Telegram Channel: {DEFAULT_CHANNEL_URL} ({DEFAULT_CHANNEL_HANDLE})",
        f"- Free Vault Bot: {DEFAULT_BOT_URL}",
        f"- Daily RSS Feed: {DEFAULT_SITE_URL}/feed.xml",
        f"- Open-Source Repo: {DEFAULT_REPO_URL}",
        "",
    ]
    for cat in CATEGORY_ORDER:
        _, blurb = CATEGORY_META[cat]
        lines += [f"## {cat}", "", blurb, ""]
        for name, url, desc in grouped[cat]:
            lines.append(f"- [{name}]({url}): {desc}")
        lines.append("")
    return "\n".join(lines)


def build_og_svg(total: int) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#07090f"/>
      <stop offset="55%" stop-color="#0d1526"/>
      <stop offset="100%" stop-color="#081a18"/>
    </linearGradient>
    <linearGradient id="acc" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#4ade9b"/>
      <stop offset="100%" stop-color="#5b8cff"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="url(#bg)"/>
  <circle cx="160" cy="90" r="260" fill="#5b8cff" opacity="0.12"/>
  <circle cx="1050" cy="540" r="280" fill="#4ade9b" opacity="0.10"/>
  <rect x="70" y="70" width="1060" height="490" rx="28" fill="#101623" stroke="#1e2738" stroke-width="2"/>
  <rect x="120" y="132" width="320" height="44" rx="22" fill="#4ade9b" fill-opacity="0.14" stroke="#4ade9b" stroke-opacity="0.4"/>
  <text x="280" y="160" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="18" font-weight="700" fill="#4ade9b" text-anchor="middle" letter-spacing="1.5">DAILY FREE AI RADAR</text>
  <text x="120" y="278" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="68" font-weight="800" fill="#e8edf7">The Ultimate</text>
  <text x="120" y="360" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="72" font-weight="800" fill="url(#acc)">Free AI Vault</text>
  <text x="120" y="428" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="28" fill="#9fb0c8">{total} curated open-source AI repos, free LLM APIs, local AI &amp; agents</text>
  <text x="120" y="500" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="24" font-weight="700" fill="#4ade9b">{esc(DEFAULT_CHANNEL_HANDLE)} · t.me/{esc(DEFAULT_CHANNEL_HANDLE.lstrip('@'))}</text>
  <text x="1080" y="500" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="22" fill="#6d7f99" text-anchor="end">2026 Edition</text>
</svg>
"""


def build_md() -> str:
    grouped = {c: [e[1:] for e in VAULT if e[0] == c] for c in CATEGORY_ORDER}
    out = [
        "# 🎁 The Ultimate Free AI Vault (2026)",
        "",
        f"**{len(VAULT)} hand-picked, genuinely free resources** — GitHub repos, free LLM API tiers, local-model "
        "runtimes, agent frameworks, prompt libraries, self-hosted tools and free 24/7 hosting.",
        "",
        f"> Daily free AI repo drops on Telegram: **[{DEFAULT_CHANNEL_HANDLE}]({DEFAULT_CHANNEL_URL})** · Web Vault: **[{DEFAULT_SITE_URL}]({DEFAULT_SITE_URL}/)**",
        "",
        "**Contents**",
        "",
    ]
    for i, cat in enumerate(CATEGORY_ORDER, 1):
        icon, _ = CATEGORY_META[cat]
        anchor = cat.lower().replace(" & ", "--").replace(" ", "-").replace("--", "---")
        out.append(f"{i}. {icon} [{cat}](#{anchor}) — {len(grouped[cat])} tools")

    out += ["", "---", ""]
    for cat in CATEGORY_ORDER:
        icon, blurb = CATEGORY_META[cat]
        out += [f"## {icon} {cat}", "", f"*{blurb}*", ""]
        for name, url, desc in grouped[cat]:
            out.append(f"- **[{name}]({url})** — {desc}")
        out += ["", "---", ""]

    out += ["## 💰 The Monetization Playbook", ""]
    for title, desc in MONETIZATION:
        out += [f"### {title}", "", desc, ""]

    out += [
        "---",
        "",
        f"*Built with [Your Ai Radar]({DEFAULT_REPO_URL}) — follow [{DEFAULT_CHANNEL_HANDLE}]({DEFAULT_CHANNEL_URL}) for daily drops.*",
        "",
    ]
    return "\n".join(out)


def main() -> None:
    vault_dir = ROOT / "vault"
    vault_dir.mkdir(parents=True, exist_ok=True)
    drops = load_recent_drops(limit=20)
    lastmod = (
        drops[0].get("ts", "")[:10]
        if drops and drops[0].get("ts")
        else dt.date.today().isoformat()
    )

    (vault_dir / "index.html").write_text(build_html(), encoding="utf-8")
    (vault_dir / "robots.txt").write_text(build_robots(), encoding="utf-8")
    (vault_dir / "sitemap.xml").write_text(build_sitemap(lastmod), encoding="utf-8")
    (vault_dir / "feed.xml").write_text(build_feed(drops), encoding="utf-8")
    (vault_dir / "llms.txt").write_text(build_llms_txt(), encoding="utf-8")
    (vault_dir / "og-image.svg").write_text(build_og_svg(len(VAULT)), encoding="utf-8")
    (ROOT / "ULTIMATE_AI_VAULT.md").write_text(build_md(), encoding="utf-8")

    counts = {}
    for c, *_ in VAULT:
        counts[c] = counts.get(c, 0) + 1
    print(f"Total resources: {len(VAULT)}")
    for c in CATEGORY_ORDER:
        print(f"  {c:22s} {counts.get(c, 0)}")
    print("Wrote vault/{index.html,robots.txt,sitemap.xml,feed.xml,llms.txt,og-image.svg} and ULTIMATE_AI_VAULT.md")


if __name__ == "__main__":
    main()
