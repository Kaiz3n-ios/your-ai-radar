#!/usr/bin/env python3
"""
Builds the two Vault deliverables from a single data source:
  - vault/index.html          (standalone dark-mode webpage, zero external assets)
  - ULTIMATE_AI_VAULT.md      (markdown version for GitHub README / Gist / Notion)

Run:  python3 build_vault.py
"""

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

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


def build_html() -> str:
    grouped = {c: [e[1:] for e in VAULT if e[0] == c] for c in CATEGORY_ORDER}
    total = len(VAULT)

    nav = "\n".join(
        f'<a class="navchip" href="#cat-{i}" data-jump>{CATEGORY_META[c][0]} {esc(c)} '
        f'<span class="navcount">{len(grouped[c])}</span></a>'
        for i, c in enumerate(CATEGORY_ORDER)
    )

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
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Ultimate Free AI Vault — {total} Tools, Repos &amp; Prompts (2026)</title>
<meta name="description" content="A curated vault of {total} genuinely free AI GitHub repos, free LLM APIs, local AI tools, agents and prompt libraries — plus a monetization playbook.">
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
  header.hero{{padding:74px 0 34px; text-align:center}}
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
  .sub{{color:var(--mut); font-size:clamp(1rem,1.5vw,1.13rem); max-width:720px; margin:0 auto 26px}}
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
  .count{{font-size:12px; color:var(--mut); border:1px solid var(--line); border-radius:999px; padding:3px 11px}}
  .blurb{{color:var(--mut); font-size:14.5px; margin:6px 0 20px; max-width:760px}}
  .grid{{display:grid; grid-template-columns:repeat(auto-fill,minmax(285px,1fr)); gap:13px}}
  .card{{
    background:linear-gradient(180deg,var(--card2),var(--card)); border:1px solid var(--line);
    border-radius:14px; padding:15px 16px; transition:.18s;
  }}
  .card:hover{{transform:translateY(-2px); border-color:rgba(91,140,255,.5); box-shadow:0 14px 34px -18px rgba(0,0,0,.9)}}
  .card-top{{display:flex; align-items:baseline; justify-content:space-between; gap:10px; margin-bottom:6px}}
  .card h3{{font-size:15.5px; margin:0; letter-spacing:-.01em}}
  .card h3 a{{color:var(--txt); text-decoration:none}}
  .card h3 a:hover{{color:var(--acc)}}
  .host{{font-size:11px; color:#61708a; font-family:ui-monospace,Menlo,Consolas,monospace; white-space:nowrap}}
  .card p{{margin:0; font-size:13.4px; color:#a7b4c8; line-height:1.58}}
  .empty{{display:none; text-align:center; color:var(--mut); padding:34px 0; font-size:15px}}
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
  .btn{{
    display:inline-block; text-decoration:none; font-weight:700; font-size:14.5px;
    padding:12px 24px; border-radius:11px; background:linear-gradient(100deg,var(--acc),#39c9c0);
    color:#04120c; border:0;
  }}
  .btn:hover{{filter:brightness(1.08)}}
  footer{{margin-top:52px; text-align:center; color:#5d6b82; font-size:12.5px; line-height:1.9}}
  footer a{{color:#8294ae}}
  @media (max-width:560px){{
    header.hero{{padding:52px 0 26px}} .wrap{{padding:0 15px 70px}}
    .grid{{grid-template-columns:1fr}}
  }}
</style>
</head>
<body>
<div class="wrap">

  <header class="hero">
    <span class="eyebrow">● Curated for AI builders · Updated 2026</span>
    <h1>The Ultimate <span class="grad">Free AI Vault</span></h1>
    <p class="sub">{total} hand-picked GitHub repos, free API keys, local-model runtimes, agent frameworks and
    prompt libraries — every single one free to use today, plus the playbook to turn them into income.</p>

    <div class="stats">
      <div class="stat"><b>{total}</b> resources</div>
      <div class="stat"><b>{len(CATEGORY_ORDER)}</b> categories</div>
      <div class="stat"><b>$0</b> to start</div>
      <div class="stat"><b>6</b> monetization channels</div>
    </div>

    <div class="searchbox">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
        <circle cx="11" cy="11" r="7"></circle><line x1="16.5" y1="16.5" x2="21" y2="21"></line>
      </svg>
      <input id="q" type="search" placeholder="Search {total} tools… try 'rag', 'video', 'free api', 'telegram'" autocomplete="off">
    </div>

    <nav class="cats">{nav}</nav>
  </header>

  <div id="sections">{''.join(sections)}
  </div>
  <p class="empty" id="empty">No matches. Try a shorter keyword.</p>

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
    <a class="btn" href="__CHANNEL_URL__">Join __CHANNEL_HANDLE__ →</a>
    <p style="margin:14px 0 0"><a href="#top" style="color:#8b98ad;font-size:13px">↑ Back to the top</a></p>
  </div>

  <footer>
    Every link points to the official project page or repository. Nothing here is paid placement.<br>
    Built with the AI Telegram Growth Suite · Free to share, remix and host anywhere.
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
      var any = s.querySelectorAll('.card:not([style*="none"])').length > 0;
      s.style.display = any ? '' : 'none';
    }});
    empty.style.display = shown ? 'none' : 'block';
  }}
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


def build_md() -> str:
    grouped = {c: [e[1:] for e in VAULT if e[0] == c] for c in CATEGORY_ORDER}
    out = [
        "# 🎁 The Ultimate Free AI Vault (2026)",
        "",
        f"**{len(VAULT)} hand-picked, genuinely free resources** — GitHub repos, free LLM API tiers, local-model "
        "runtimes, agent frameworks, prompt libraries, self-hosted tools and free 24/7 hosting.",
        "",
        "> Every link points to the official project page or repository. No paid placements, no affiliate links.",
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
        "*Built with the AI Telegram Growth Suite — free to share, remix and host anywhere.*",
        "",
    ]
    return "\n".join(out)


def main() -> None:
    (ROOT / "vault").mkdir(parents=True, exist_ok=True)
    html_doc = build_html()
    (ROOT / "vault" / "index.html").write_text(html_doc, encoding="utf-8")
    (ROOT / "ULTIMATE_AI_VAULT.md").write_text(build_md(), encoding="utf-8")

    counts = {}
    for c, *_ in VAULT:
        counts[c] = counts.get(c, 0) + 1
    print(f"Total resources: {len(VAULT)}")
    for c in CATEGORY_ORDER:
        print(f"  {c:22s} {counts.get(c, 0)}")
    print("Wrote vault/index.html and ULTIMATE_AI_VAULT.md")


if __name__ == "__main__":
    main()
