/**
 * 24/7 Serverless Telegram Referral & Vault Gatekeeper Bot — PRODUCTION CORE
 * ==========================================================================
 * This file is the SOURCE. `build_worker.py` injects the Vault page into it and
 * writes the deployable `worker.js`. Edit this file, then run:
 *     python3 build_worker.py
 *
 * Cloudflare Worker settings required (Settings -> Variables and Secrets):
 *   Binding : KV namespace         -> variable name REFERRAL_KV   (required)
 *   Text    : TARGET_CHANNEL_ID    -> -1005976225416  (or @publicusername)
 *   Text    : TARGET_CHANNEL_USERNAME -> @yourairadar
 *   Text    : REQUIRED_INVITES     -> 3
 *   Text    : VAULT_REWARD_TITLE   -> The Ultimate Free AI Vault (132 tools)
 *   Text    : VAULT_REWARD_URL     -> optional. If unset, defaults to <this worker>/vault
 *   Secret  : BOT_TOKEN            -> your BotFather token
 *   Secret  : WEBHOOK_SECRET       -> random string you also pass to /setup-webhook
 *
 * Routes:
 *   /                 status page + config health summary
 *   /vault            the 132-tool Vault page (public, no secrets)
 *   /health           JSON config audit — use this to prove nothing is missing
 *   /setup-webhook    register the Telegram webhook: /setup-webhook?key=WEBHOOK_SECRET
 *   /webhook          Telegram updates (POST, secret header verified)
 */

const BUILD = "1.10.10";   // bump when you paste a new worker.js — visible at /health
const ROUTES = ["/", "/vault", "/health", "/selftest", "/setup-webhook", "/webhook", "/cron-selftest", "/cron-run"];

const VAULT_HTML = "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n<title>The Ultimate Free AI Vault — 132 Tools, Repos &amp; Prompts (2026)</title>\n<meta name=\"description\" content=\"A curated vault of 132 genuinely free AI GitHub repos, free LLM APIs, local AI tools, agents and prompt libraries — plus a monetization playbook.\">\n<style>\n  *,*::before,*::after{box-sizing:border-box}\n  :root{\n    --bg:#07090f; --bg2:#0c1018; --card:#101623; --card2:#141c2c;\n    --line:#1e2738; --txt:#e8edf7; --mut:#8b98ad;\n    --acc:#4ade9b; --acc2:#5b8cff; --gold:#f2c45a;\n  }\n  html{scroll-behavior:smooth}\n  body{\n    margin:0; background:\n      radial-gradient(1100px 620px at 12% -12%, rgba(91,140,255,.20), transparent 62%),\n      radial-gradient(900px 520px at 92% 4%, rgba(74,222,155,.14), transparent 60%),\n      var(--bg);\n    color:var(--txt); font-family:ui-sans-serif,-apple-system,\"Segoe UI\",Inter,Roboto,Helvetica,Arial,sans-serif;\n    line-height:1.62; -webkit-font-smoothing:antialiased;\n  }\n  .wrap{max-width:1180px; margin:0 auto; padding:0 20px 90px}\n  header.hero{padding:74px 0 34px; text-align:center}\n  .eyebrow{\n    display:inline-flex; align-items:center; gap:8px; font-size:12.5px; letter-spacing:.14em;\n    text-transform:uppercase; color:var(--acc); border:1px solid rgba(74,222,155,.32);\n    background:rgba(74,222,155,.08); padding:7px 15px; border-radius:999px; font-weight:700;\n  }\n  h1{\n    font-size:clamp(2rem,5.2vw,3.5rem); line-height:1.08; margin:22px auto 16px; max-width:900px;\n    letter-spacing:-.03em; font-weight:800;\n  }\n  h1 .grad{\n    background:linear-gradient(100deg,var(--acc) 8%,#7ce0d0 38%,var(--acc2) 92%);\n    -webkit-background-clip:text; background-clip:text; color:transparent;\n  }\n  .sub{color:var(--mut); font-size:clamp(1rem,1.5vw,1.13rem); max-width:720px; margin:0 auto 26px}\n  .stats{display:flex; flex-wrap:wrap; gap:10px; justify-content:center; margin-bottom:26px}\n  .stat{\n    background:var(--card); border:1px solid var(--line); border-radius:12px; padding:10px 17px;\n    font-size:13.5px; color:var(--mut);\n  }\n  .stat b{color:var(--txt); font-size:15px}\n  .searchbox{max-width:560px; margin:0 auto 26px; position:relative}\n  .searchbox input{\n    width:100%; padding:15px 18px 15px 46px; border-radius:13px; background:var(--card);\n    border:1px solid var(--line); color:var(--txt); font-size:15px; outline:none;\n  }\n  .searchbox input:focus{border-color:rgba(91,140,255,.65); box-shadow:0 0 0 4px rgba(91,140,255,.13)}\n  .searchbox svg{position:absolute; left:16px; top:50%; transform:translateY(-50%); opacity:.5}\n  nav.cats{display:flex; flex-wrap:wrap; gap:8px; justify-content:center; margin-bottom:52px}\n  .navchip{\n    display:inline-flex; align-items:center; gap:7px; text-decoration:none; color:var(--mut);\n    border:1px solid var(--line); background:var(--card); border-radius:999px;\n    padding:8px 14px; font-size:13px; font-weight:600; transition:.16s;\n  }\n  .navchip:hover{color:var(--txt); border-color:rgba(91,140,255,.55); transform:translateY(-1px)}\n  .navcount{\n    background:rgba(91,140,255,.16); color:#a8c2ff; border-radius:999px;\n    padding:1px 7px; font-size:11.5px; font-weight:700;\n  }\n  .section{margin-bottom:54px; scroll-margin-top:24px}\n  .sec-head{display:flex; align-items:baseline; justify-content:space-between; gap:14px; flex-wrap:wrap}\n  .sec-head h2{font-size:clamp(1.28rem,2.4vw,1.62rem); margin:0 0 4px; letter-spacing:-.02em}\n  .sec-head .ico{margin-right:4px}\n  .count{font-size:12px; color:var(--mut); border:1px solid var(--line); border-radius:999px; padding:3px 11px}\n  .blurb{color:var(--mut); font-size:14.5px; margin:6px 0 20px; max-width:760px}\n  .grid{display:grid; grid-template-columns:repeat(auto-fill,minmax(285px,1fr)); gap:13px}\n  .card{\n    background:linear-gradient(180deg,var(--card2),var(--card)); border:1px solid var(--line);\n    border-radius:14px; padding:15px 16px; transition:.18s;\n  }\n  .card:hover{transform:translateY(-2px); border-color:rgba(91,140,255,.5); box-shadow:0 14px 34px -18px rgba(0,0,0,.9)}\n  .card-top{display:flex; align-items:baseline; justify-content:space-between; gap:10px; margin-bottom:6px}\n  .card h3{font-size:15.5px; margin:0; letter-spacing:-.01em}\n  .card h3 a{color:var(--txt); text-decoration:none}\n  .card h3 a:hover{color:var(--acc)}\n  .host{font-size:11px; color:#61708a; font-family:ui-monospace,Menlo,Consolas,monospace; white-space:nowrap}\n  .card p{margin:0; font-size:13.4px; color:#a7b4c8; line-height:1.58}\n  .empty{display:none; text-align:center; color:var(--mut); padding:34px 0; font-size:15px}\n  .mono-wrap{\n    background:linear-gradient(180deg,rgba(242,196,90,.09),rgba(16,22,35,.7));\n    border:1px solid rgba(242,196,90,.26); border-radius:18px; padding:26px 24px; margin-top:14px;\n  }\n  .mono-wrap h2{margin:0 0 6px; font-size:1.34rem; letter-spacing:-.02em}\n  .mono-wrap > p.lead{color:var(--mut); font-size:14.5px; margin:0 0 20px; max-width:760px}\n  .mono-grid{display:grid; grid-template-columns:repeat(auto-fill,minmax(290px,1fr)); gap:14px}\n  .mono{background:rgba(8,11,18,.6); border:1px solid var(--line); border-radius:12px; padding:14px 16px}\n  .mono h3{margin:0 0 5px; font-size:14.5px; color:var(--gold)}\n  .mono p{margin:0; font-size:13.2px; color:#a7b4c8}\n  .cta{\n    margin-top:56px; text-align:center; border:1px solid var(--line); border-radius:18px;\n    padding:34px 24px; background:linear-gradient(180deg,rgba(91,140,255,.12),transparent);\n  }\n  .cta h2{margin:0 0 8px; font-size:1.4rem}\n  .cta p{color:var(--mut); margin:0 auto 18px; max-width:560px; font-size:14.5px}\n  .btn{\n    display:inline-block; text-decoration:none; font-weight:700; font-size:14.5px;\n    padding:12px 24px; border-radius:11px; background:linear-gradient(100deg,var(--acc),#39c9c0);\n    color:#04120c; border:0;\n  }\n  .btn:hover{filter:brightness(1.08)}\n  footer{margin-top:52px; text-align:center; color:#5d6b82; font-size:12.5px; line-height:1.9}\n  footer a{color:#8294ae}\n  @media (max-width:560px){\n    header.hero{padding:52px 0 26px} .wrap{padding:0 15px 70px}\n    .grid{grid-template-columns:1fr}\n  }\n</style>\n</head>\n<body>\n<div class=\"wrap\">\n\n  <header class=\"hero\">\n    <span class=\"eyebrow\">● Curated for AI builders · Updated 2026</span>\n    <h1>The Ultimate <span class=\"grad\">Free AI Vault</span></h1>\n    <p class=\"sub\">132 hand-picked GitHub repos, free API keys, local-model runtimes, agent frameworks and\n    prompt libraries — every single one free to use today, plus the playbook to turn them into income.</p>\n\n    <div class=\"stats\">\n      <div class=\"stat\"><b>132</b> resources</div>\n      <div class=\"stat\"><b>9</b> categories</div>\n      <div class=\"stat\"><b>$0</b> to start</div>\n      <div class=\"stat\"><b>6</b> monetization channels</div>\n    </div>\n\n    <div class=\"searchbox\">\n      <svg width=\"17\" height=\"17\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.2\">\n        <circle cx=\"11\" cy=\"11\" r=\"7\"></circle><line x1=\"16.5\" y1=\"16.5\" x2=\"21\" y2=\"21\"></line>\n      </svg>\n      <input id=\"q\" type=\"search\" placeholder=\"Search 132 tools… try 'rag', 'video', 'free api', 'telegram'\" autocomplete=\"off\">\n    </div>\n\n    <nav class=\"cats\"><a class=\"navchip\" href=\"#cat-0\" data-jump>🧠 Local AI <span class=\"navcount\">14</span></a>\n<a class=\"navchip\" href=\"#cat-1\" data-jump>🔑 Free APIs <span class=\"navcount\">10</span></a>\n<a class=\"navchip\" href=\"#cat-2\" data-jump>🤖 Agents <span class=\"navcount\">17</span></a>\n<a class=\"navchip\" href=\"#cat-3\" data-jump>💻 Coding AI <span class=\"navcount\">13</span></a>\n<a class=\"navchip\" href=\"#cat-4\" data-jump>📚 RAG &amp; Data <span class=\"navcount\">17</span></a>\n<a class=\"navchip\" href=\"#cat-5\" data-jump>🎨 Media AI <span class=\"navcount\">20</span></a>\n<a class=\"navchip\" href=\"#cat-6\" data-jump>🎓 Prompts &amp; Learning <span class=\"navcount\">16</span></a>\n<a class=\"navchip\" href=\"#cat-7\" data-jump>🏠 Self-Hosted <span class=\"navcount\">13</span></a>\n<a class=\"navchip\" href=\"#cat-8\" data-jump>☁️ Free Infra <span class=\"navcount\">12</span></a></nav>\n  </header>\n\n  <div id=\"sections\">\n    <section class=\"section\" id=\"cat-0\">\n      <div class=\"sec-head\">\n        <h2><span class=\"ico\">🧠</span> Local AI</h2>\n        <span class=\"count\">14 tools</span>\n      </div>\n      <p class=\"blurb\">Run frontier models on your own machine — no API bills, no rate limits, full privacy.</p>\n      <div class=\"grid\">\n        <article class=\"card\" data-search=\"ollama one-command local llm runner. `ollama run llama3` and you&#x27;re chatting offline. the #1 free local ai tool. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/ollama/ollama\" target=\"_blank\" rel=\"noopener\">Ollama</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>One-command local LLM runner. `ollama run llama3` and you&#x27;re chatting offline. The #1 free local AI tool.</p>\n        </article>\n        <article class=\"card\" data-search=\"llama.cpp the c/c++ engine that made local ai possible. runs gguf models on cpu, cuda, metal, vulkan. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/ggml-org/llama.cpp\" target=\"_blank\" rel=\"noopener\">llama.cpp</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>The C/C++ engine that made local AI possible. Runs GGUF models on CPU, CUDA, Metal, Vulkan.</p>\n        </article>\n        <article class=\"card\" data-search=\"llamafile single-file executable llm. download one file, run it, get a chat ui. nothing to install. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/Mozilla-Ocho/llamafile\" target=\"_blank\" rel=\"noopener\">llamafile</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Single-file executable LLM. Download one file, run it, get a chat UI. Nothing to install.</p>\n        </article>\n        <article class=\"card\" data-search=\"lm studio free desktop gui for local models with a built-in openai-compatible server on port 1234. local ai lmstudio.ai\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://lmstudio.ai\" target=\"_blank\" rel=\"noopener\">LM Studio</a></h3>\n            <span class=\"host\">lmstudio.ai</span>\n          </div>\n          <p>Free desktop GUI for local models with a built-in OpenAI-compatible server on port 1234.</p>\n        </article>\n        <article class=\"card\" data-search=\"vllm high-throughput inference server. the standard for self-hosted production apis. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/vllm-project/vllm\" target=\"_blank\" rel=\"noopener\">vLLM</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>High-throughput inference server. The standard for self-hosted production APIs.</p>\n        </article>\n        <article class=\"card\" data-search=\"sglang fast structured-generation runtime with radixattention. great for agents and tool-calling. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/sgl-project/sglang\" target=\"_blank\" rel=\"noopener\">SGLang</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Fast structured-generation runtime with RadixAttention. Great for agents and tool-calling.</p>\n        </article>\n        <article class=\"card\" data-search=\"llama-cpp-python python bindings for llama.cpp — drop-in openai-style api inside your own scripts. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/abetlen/llama-cpp-python\" target=\"_blank\" rel=\"noopener\">llama-cpp-python</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Python bindings for llama.cpp — drop-in OpenAI-style API inside your own scripts.</p>\n        </article>\n        <article class=\"card\" data-search=\"exllamav2 extremely fast quantized inference for modern gpus. best-in-class exl2 speed. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/turboderp-org/exllamav2\" target=\"_blank\" rel=\"noopener\">ExLlamaV2</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Extremely fast quantized inference for modern GPUs. Best-in-class EXL2 speed.</p>\n        </article>\n        <article class=\"card\" data-search=\"ollama webui / open webui a gorgeous self-hosted chatgpt-style ui for ollama and any openai-compatible endpoint. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/open-webui/open-webui\" target=\"_blank\" rel=\"noopener\">Ollama WebUI / Open WebUI</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>A gorgeous self-hosted ChatGPT-style UI for Ollama and any OpenAI-compatible endpoint.</p>\n        </article>\n        <article class=\"card\" data-search=\"jan open-source desktop chatgpt alternative. 100% offline, no account, one installer. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/menloresearch/jan\" target=\"_blank\" rel=\"noopener\">Jan</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Open-source desktop ChatGPT alternative. 100% offline, no account, one installer.</p>\n        </article>\n        <article class=\"card\" data-search=\"gpt4all run local llms on any laptop cpu. includes a clean desktop chat app + python sdk. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/nomic-ai/gpt4all\" target=\"_blank\" rel=\"noopener\">GPT4All</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Run local LLMs on any laptop CPU. Includes a clean desktop chat app + Python SDK.</p>\n        </article>\n        <article class=\"card\" data-search=\"text-generation-webui the classic all-in-one web ui for local models — supports every loader and quant format. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/oobabooga/text-generation-webui\" target=\"_blank\" rel=\"noopener\">text-generation-webui</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>The classic all-in-one web UI for local models — supports every loader and quant format.</p>\n        </article>\n        <article class=\"card\" data-search=\"litellm one python/openai-style interface for 100+ providers (openai, gemini, groq, ollama). swap models with one string. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/BerriAI/litellm\" target=\"_blank\" rel=\"noopener\">LiteLLM</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>One Python/OpenAI-style interface for 100+ providers (OpenAI, Gemini, Groq, Ollama). Swap models with one string.</p>\n        </article>\n        <article class=\"card\" data-search=\"one api self-hosted llm api gateway: one key, many providers, usage tracking and load balancing. local ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/songquanpeng/one-api\" target=\"_blank\" rel=\"noopener\">One API</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Self-hosted LLM API gateway: one key, many providers, usage tracking and load balancing.</p>\n        </article>\n      </div>\n    </section>\n    <section class=\"section\" id=\"cat-1\">\n      <div class=\"sec-head\">\n        <h2><span class=\"ico\">🔑</span> Free APIs</h2>\n        <span class=\"count\">10 tools</span>\n      </div>\n      <p class=\"blurb\">Free API keys and credit tiers. Never pay to prototype again.</p>\n      <div class=\"grid\">\n        <article class=\"card\" data-search=\"free llm api resources the definitive community-maintained list of every free llm api tier (updated constantly). bookmark this one. free apis github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/cheahjs/free-llm-api-resources\" target=\"_blank\" rel=\"noopener\">Free LLM API Resources</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>The definitive community-maintained list of every free LLM API tier (updated constantly). Bookmark this one.</p>\n        </article>\n        <article class=\"card\" data-search=\"google ai studio (gemini) free api key for gemini flash models with a generous daily request quota. best free vision + long context. free apis aistudio.google.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://aistudio.google.com/apikey\" target=\"_blank\" rel=\"noopener\">Google AI Studio (Gemini)</a></h3>\n            <span class=\"host\">aistudio.google.com</span>\n          </div>\n          <p>Free API key for Gemini Flash models with a generous daily request quota. Best free vision + long context.</p>\n        </article>\n        <article class=\"card\" data-search=\"groq console free tier running llama/qwen on lpus at 300+ tokens/sec. insanely fast for agents. free apis console.groq.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://console.groq.com\" target=\"_blank\" rel=\"noopener\">Groq Console</a></h3>\n            <span class=\"host\">console.groq.com</span>\n          </div>\n          <p>Free tier running Llama/Qwen on LPUs at 300+ tokens/sec. Insanely fast for agents.</p>\n        </article>\n        <article class=\"card\" data-search=\"cerebras inference free tier with ~1000+ tokens/sec inference. fastest public endpoints available. free apis cloud.cerebras.ai\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://cloud.cerebras.ai\" target=\"_blank\" rel=\"noopener\">Cerebras Inference</a></h3>\n            <span class=\"host\">cloud.cerebras.ai</span>\n          </div>\n          <p>Free tier with ~1000+ tokens/sec inference. Fastest public endpoints available.</p>\n        </article>\n        <article class=\"card\" data-search=\"openrouter (free models) dozens of `:free` models behind one key. great for prototyping without spending anything. free apis openrouter.ai\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://openrouter.ai/models?max_price=0\" target=\"_blank\" rel=\"noopener\">OpenRouter (free models)</a></h3>\n            <span class=\"host\">openrouter.ai</span>\n          </div>\n          <p>Dozens of `:free` models behind one key. Great for prototyping without spending anything.</p>\n        </article>\n        <article class=\"card\" data-search=\"github models every github account gets free access to frontier models (gpt, llama, mistral) via a pat. free apis github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/marketplace/models\" target=\"_blank\" rel=\"noopener\">GitHub Models</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Every GitHub account gets free access to frontier models (GPT, Llama, Mistral) via a PAT.</p>\n        </article>\n        <article class=\"card\" data-search=\"mistral la plateforme free experimental tier including mistral small / codestral. strong european option. free apis console.mistral.ai\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://console.mistral.ai\" target=\"_blank\" rel=\"noopener\">Mistral La Plateforme</a></h3>\n            <span class=\"host\">console.mistral.ai</span>\n          </div>\n          <p>Free experimental tier including Mistral Small / Codestral. Strong European option.</p>\n        </article>\n        <article class=\"card\" data-search=\"cloudflare workers ai free daily neuron allocation for hosted llama, whisper, embeddings and image models at the edge. free apis developers.cloudflare.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://developers.cloudflare.com/workers-ai/\" target=\"_blank\" rel=\"noopener\">Cloudflare Workers AI</a></h3>\n            <span class=\"host\">developers.cloudflare.com</span>\n          </div>\n          <p>Free daily neuron allocation for hosted Llama, Whisper, embeddings and image models at the edge.</p>\n        </article>\n        <article class=\"card\" data-search=\"hugging face inference free monthly inference credits across thousands of open models, plus free spaces hosting. free apis huggingface.co\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://huggingface.co/docs/api-inference\" target=\"_blank\" rel=\"noopener\">Hugging Face Inference</a></h3>\n            <span class=\"host\">huggingface.co</span>\n          </div>\n          <p>Free monthly inference credits across thousands of open models, plus free Spaces hosting.</p>\n        </article>\n        <article class=\"card\" data-search=\"nvidia nim free api credits for hosted open models (llama, nemotron, deepseek) with an openai-compatible endpoint. free apis build.nvidia.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://build.nvidia.com\" target=\"_blank\" rel=\"noopener\">NVIDIA NIM</a></h3>\n            <span class=\"host\">build.nvidia.com</span>\n          </div>\n          <p>Free API credits for hosted open models (Llama, Nemotron, DeepSeek) with an OpenAI-compatible endpoint.</p>\n        </article>\n      </div>\n    </section>\n    <section class=\"section\" id=\"cat-2\">\n      <div class=\"sec-head\">\n        <h2><span class=\"ico\">🤖</span> Agents</h2>\n        <span class=\"count\">17 tools</span>\n      </div>\n      <p class=\"blurb\">Frameworks and automation platforms that turn prompts into working products.</p>\n      <div class=\"grid\">\n        <article class=\"card\" data-search=\"n8n fair-code workflow automation with native ai nodes. self-host free forever — the backbone of ai side hustles. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/n8n-io/n8n\" target=\"_blank\" rel=\"noopener\">n8n</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Fair-code workflow automation with native AI nodes. Self-host free forever — the backbone of AI side hustles.</p>\n        </article>\n        <article class=\"card\" data-search=\"dify visual llm app builder: rag, agents, workflows, api + embeddable chat widget. self-host for $0. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/langgenius/dify\" target=\"_blank\" rel=\"noopener\">Dify</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Visual LLM app builder: RAG, agents, workflows, API + embeddable chat widget. Self-host for $0.</p>\n        </article>\n        <article class=\"card\" data-search=\"langflow drag-and-drop visual builder for langchain agents. exports to a real api instantly. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/langflow-ai/langflow\" target=\"_blank\" rel=\"noopener\">Langflow</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Drag-and-drop visual builder for LangChain agents. Exports to a real API instantly.</p>\n        </article>\n        <article class=\"card\" data-search=\"flowise low-code agent/chatflow builder. ship a custom ai chatbot in an afternoon. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/FlowiseAI/Flowise\" target=\"_blank\" rel=\"noopener\">Flowise</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Low-code agent/chatflow builder. Ship a custom AI chatbot in an afternoon.</p>\n        </article>\n        <article class=\"card\" data-search=\"autogpt the project that started the autonomous-agent wave. now a visual agent platform. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/Significant-Gravitas/AutoGPT\" target=\"_blank\" rel=\"noopener\">AutoGPT</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>The project that started the autonomous-agent wave. Now a visual agent platform.</p>\n        </article>\n        <article class=\"card\" data-search=\"metagpt multi-agent software company: give it a one-line spec, get prd + design + code. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/geekan/MetaGPT\" target=\"_blank\" rel=\"noopener\">MetaGPT</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Multi-agent software company: give it a one-line spec, get PRD + design + code.</p>\n        </article>\n        <article class=\"card\" data-search=\"crewai role-based multi-agent framework. define a crew of specialists and let them collaborate. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/crewAIInc/crewAI\" target=\"_blank\" rel=\"noopener\">CrewAI</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Role-based multi-agent framework. Define a crew of specialists and let them collaborate.</p>\n        </article>\n        <article class=\"card\" data-search=\"autogen microsoft&#x27;s framework for conversable multi-agent systems and tool use. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/microsoft/autogen\" target=\"_blank\" rel=\"noopener\">AutoGen</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Microsoft&#x27;s framework for conversable multi-agent systems and tool use.</p>\n        </article>\n        <article class=\"card\" data-search=\"langgraph stateful, cyclic agent graphs with checkpointing. what most production agents actually run on. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/langchain-ai/langgraph\" target=\"_blank\" rel=\"noopener\">LangGraph</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Stateful, cyclic agent graphs with checkpointing. What most production agents actually run on.</p>\n        </article>\n        <article class=\"card\" data-search=\"smolagents tiny code-writing agents in ~1k lines. best repo to actually *read* to learn agents. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/huggingface/smolagents\" target=\"_blank\" rel=\"noopener\">smolagents</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Tiny code-writing agents in ~1k lines. Best repo to actually *read* to learn agents.</p>\n        </article>\n        <article class=\"card\" data-search=\"pydanticai type-safe agent framework from the pydantic team. structured outputs that never break. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/pydantic/pydantic-ai\" target=\"_blank\" rel=\"noopener\">PydanticAI</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Type-safe agent framework from the Pydantic team. Structured outputs that never break.</p>\n        </article>\n        <article class=\"card\" data-search=\"agno blazing-fast agent framework with memory, knowledge and multi-modal tools built in. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/agno-agi/agno\" target=\"_blank\" rel=\"noopener\">Agno</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Blazing-fast agent framework with memory, knowledge and multi-modal tools built in.</p>\n        </article>\n        <article class=\"card\" data-search=\"openai agents sdk official lightweight agents + handoffs + guardrails + tracing. provider-agnostic. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/openai/openai-agents-python\" target=\"_blank\" rel=\"noopener\">OpenAI Agents SDK</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Official lightweight agents + handoffs + guardrails + tracing. Provider-agnostic.</p>\n        </article>\n        <article class=\"card\" data-search=\"semantic kernel enterprise-grade llm orchestration for c#, python and java. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/microsoft/semantic-kernel\" target=\"_blank\" rel=\"noopener\">Semantic Kernel</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Enterprise-grade LLM orchestration for C#, Python and Java.</p>\n        </article>\n        <article class=\"card\" data-search=\"activepieces mit-licensed zapier alternative with ai pieces. unlimited self-hosted automations, free. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/activepieces/activepieces\" target=\"_blank\" rel=\"noopener\">Activepieces</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>MIT-licensed Zapier alternative with AI pieces. Unlimited self-hosted automations, free.</p>\n        </article>\n        <article class=\"card\" data-search=\"browser-use let an llm drive a real browser. the fastest way to automate any website with ai. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/browser-use/browser-use\" target=\"_blank\" rel=\"noopener\">browser-use</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Let an LLM drive a real browser. The fastest way to automate any website with AI.</p>\n        </article>\n        <article class=\"card\" data-search=\"stagehand ai browser automation that mixes playwright code with natural-language actions. agents github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/browserbase/stagehand\" target=\"_blank\" rel=\"noopener\">Stagehand</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>AI browser automation that mixes Playwright code with natural-language actions.</p>\n        </article>\n      </div>\n    </section>\n    <section class=\"section\" id=\"cat-3\">\n      <div class=\"sec-head\">\n        <h2><span class=\"ico\">💻</span> Coding AI</h2>\n        <span class=\"count\">13 tools</span>\n      </div>\n      <p class=\"blurb\">Free coding copilots and autonomous software engineers.</p>\n      <div class=\"grid\">\n        <article class=\"card\" data-search=\"cline autonomous coding agent inside vs code. reads files, writes code, runs terminal commands. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/cline/cline\" target=\"_blank\" rel=\"noopener\">Cline</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Autonomous coding agent inside VS Code. Reads files, writes code, runs terminal commands.</p>\n        </article>\n        <article class=\"card\" data-search=\"continue open-source ide copilot. point it at ollama or any api — free forever, fully local option. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/continuedev/continue\" target=\"_blank\" rel=\"noopener\">Continue</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Open-source IDE copilot. Point it at Ollama or any API — free forever, fully local option.</p>\n        </article>\n        <article class=\"card\" data-search=\"aider ai pair-programming in your terminal with automatic git commits. best git-aware coding agent. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/Aider-AI/aider\" target=\"_blank\" rel=\"noopener\">Aider</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>AI pair-programming in your terminal with automatic git commits. Best git-aware coding agent.</p>\n        </article>\n        <article class=\"card\" data-search=\"openhands open platform for ai software engineers (formerly opendevin). browses, codes, tests. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/All-Hands-AI/OpenHands\" target=\"_blank\" rel=\"noopener\">OpenHands</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Open platform for AI software engineers (formerly OpenDevin). Browses, codes, tests.</p>\n        </article>\n        <article class=\"card\" data-search=\"goose block&#x27;s open-source local ai agent that installs, executes and edits code on your machine. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/block/goose\" target=\"_blank\" rel=\"noopener\">Goose</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Block&#x27;s open-source local AI agent that installs, executes and edits code on your machine.</p>\n        </article>\n        <article class=\"card\" data-search=\"roo code vs code agent with custom modes (architect / coder / debugger) and multi-model support. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/RooCodeInc/Roo-Code\" target=\"_blank\" rel=\"noopener\">Roo Code</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>VS Code agent with custom modes (architect / coder / debugger) and multi-model support.</p>\n        </article>\n        <article class=\"card\" data-search=\"gemini cli google&#x27;s open-source terminal agent with a very large free-tier quota. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/google-gemini/gemini-cli\" target=\"_blank\" rel=\"noopener\">Gemini CLI</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Google&#x27;s open-source terminal agent with a very large free-tier quota.</p>\n        </article>\n        <article class=\"card\" data-search=\"qwen code free cli coding agent tuned for qwen3-coder with generous hosted limits. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/QwenLM/qwen-code\" target=\"_blank\" rel=\"noopener\">Qwen Code</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Free CLI coding agent tuned for Qwen3-Coder with generous hosted limits.</p>\n        </article>\n        <article class=\"card\" data-search=\"openai codex cli openai&#x27;s lightweight open-source coding agent that runs locally in your terminal. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/openai/codex\" target=\"_blank\" rel=\"noopener\">OpenAI Codex CLI</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>OpenAI&#x27;s lightweight open-source coding agent that runs locally in your terminal.</p>\n        </article>\n        <article class=\"card\" data-search=\"tabby self-hosted github copilot alternative. runs on your own gpu, zero data leaves your box. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/TabbyML/tabby\" target=\"_blank\" rel=\"noopener\">Tabby</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Self-hosted GitHub Copilot alternative. Runs on your own GPU, zero data leaves your box.</p>\n        </article>\n        <article class=\"card\" data-search=\"swe-agent princeton&#x27;s research agent that turns github issues into pull requests. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/SWE-agent/SWE-agent\" target=\"_blank\" rel=\"noopener\">SWE-agent</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Princeton&#x27;s research agent that turns GitHub issues into pull requests.</p>\n        </article>\n        <article class=\"card\" data-search=\"void open-source ai-native code editor (cursor alternative) with bring-your-own-key. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/voideditor/void\" target=\"_blank\" rel=\"noopener\">Void</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Open-source AI-native code editor (Cursor alternative) with bring-your-own-key.</p>\n        </article>\n        <article class=\"card\" data-search=\"cody sourcegraph&#x27;s free ai coding assistant with full-repo context. self-hostable for teams. coding ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/sourcegraph/cody\" target=\"_blank\" rel=\"noopener\">Cody</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Sourcegraph&#x27;s free AI coding assistant with full-repo context. Self-hostable for teams.</p>\n        </article>\n      </div>\n    </section>\n    <section class=\"section\" id=\"cat-4\">\n      <div class=\"sec-head\">\n        <h2><span class=\"ico\">📚</span> RAG &amp; Data</h2>\n        <span class=\"count\">17 tools</span>\n      </div>\n      <p class=\"blurb\">Vector databases, parsers and crawlers for giving LLMs your own data.</p>\n      <div class=\"grid\">\n        <article class=\"card\" data-search=\"ragflow deep-document-understanding rag engine with a clean ui. handles tables, scans, complex pdfs. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/infiniflow/ragflow\" target=\"_blank\" rel=\"noopener\">RAGFlow</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Deep-document-understanding RAG engine with a clean UI. Handles tables, scans, complex PDFs.</p>\n        </article>\n        <article class=\"card\" data-search=\"llamaindex the data framework for llm apps — 100+ loaders, indexes, retrievers, agents. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/run-llama/llama_index\" target=\"_blank\" rel=\"noopener\">LlamaIndex</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>The data framework for LLM apps — 100+ loaders, indexes, retrievers, agents.</p>\n        </article>\n        <article class=\"card\" data-search=\"haystack production rag pipelines from deepset. composable, evaluation-first. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/deepset-ai/haystack\" target=\"_blank\" rel=\"noopener\">Haystack</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Production RAG pipelines from deepset. Composable, evaluation-first.</p>\n        </article>\n        <article class=\"card\" data-search=\"chroma the easiest open-source vector database. `pip install chromadb` and you&#x27;re retrieving. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/chroma-core/chroma\" target=\"_blank\" rel=\"noopener\">Chroma</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>The easiest open-source vector database. `pip install chromadb` and you&#x27;re retrieving.</p>\n        </article>\n        <article class=\"card\" data-search=\"qdrant rust vector search engine with filtering, hybrid search and a free cloud tier. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/qdrant/qdrant\" target=\"_blank\" rel=\"noopener\">Qdrant</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Rust vector search engine with filtering, hybrid search and a free cloud tier.</p>\n        </article>\n        <article class=\"card\" data-search=\"milvus billion-scale vector database built for production semantic search. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/milvus-io/milvus\" target=\"_blank\" rel=\"noopener\">Milvus</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Billion-scale vector database built for production semantic search.</p>\n        </article>\n        <article class=\"card\" data-search=\"lancedb embedded vector db with zero setup — the sqlite of vector search. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/lancedb/lancedb\" target=\"_blank\" rel=\"noopener\">LanceDB</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Embedded vector DB with zero setup — the SQLite of vector search.</p>\n        </article>\n        <article class=\"card\" data-search=\"pgvector vector similarity search inside postgres. if you already run postgres, start here. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/pgvector/pgvector\" target=\"_blank\" rel=\"noopener\">pgvector</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Vector similarity search inside Postgres. If you already run Postgres, start here.</p>\n        </article>\n        <article class=\"card\" data-search=\"faiss meta&#x27;s battle-tested library for billion-scale similarity search on cpu/gpu. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/facebookresearch/faiss\" target=\"_blank\" rel=\"noopener\">FAISS</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Meta&#x27;s battle-tested library for billion-scale similarity search on CPU/GPU.</p>\n        </article>\n        <article class=\"card\" data-search=\"unstructured turn any pdf/docx/html/email into clean llm-ready chunks. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/Unstructured-IO/unstructured\" target=\"_blank\" rel=\"noopener\">Unstructured</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Turn any PDF/DOCX/HTML/email into clean LLM-ready chunks.</p>\n        </article>\n        <article class=\"card\" data-search=\"docling ibm&#x27;s document converter — pdfs to structured markdown with layout + tables preserved. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/docling-project/docling\" target=\"_blank\" rel=\"noopener\">Docling</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>IBM&#x27;s document converter — PDFs to structured markdown with layout + tables preserved.</p>\n        </article>\n        <article class=\"card\" data-search=\"markitdown microsoft&#x27;s universal-to-markdown converter. perfect pre-processing for rag. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/microsoft/markitdown\" target=\"_blank\" rel=\"noopener\">MarkItDown</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Microsoft&#x27;s universal-to-Markdown converter. Perfect pre-processing for RAG.</p>\n        </article>\n        <article class=\"card\" data-search=\"firecrawl turn any website into llm-ready markdown at scale. self-host free. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/mendableai/firecrawl\" target=\"_blank\" rel=\"noopener\">Firecrawl</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Turn any website into LLM-ready markdown at scale. Self-host free.</p>\n        </article>\n        <article class=\"card\" data-search=\"crawl4ai open-source llm-friendly crawler. free alternative to paid scraping apis. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/unclecode/crawl4ai\" target=\"_blank\" rel=\"noopener\">Crawl4AI</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Open-source LLM-friendly crawler. Free alternative to paid scraping APIs.</p>\n        </article>\n        <article class=\"card\" data-search=\"jina reader prefix any url with r.jina.ai to get clean markdown. free, no key required. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/jina-ai/reader\" target=\"_blank\" rel=\"noopener\">Jina Reader</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Prefix any URL with r.jina.ai to get clean markdown. Free, no key required.</p>\n        </article>\n        <article class=\"card\" data-search=\"mineru high-accuracy pdf → markdown for scientific papers, formulas and tables included. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/opendatalab/MinerU\" target=\"_blank\" rel=\"noopener\">MinerU</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>High-accuracy PDF → markdown for scientific papers, formulas and tables included.</p>\n        </article>\n        <article class=\"card\" data-search=\"sqlite-vec vector search in a single sqlite file. absurdly simple local rag. rag &amp; data github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/asg017/sqlite-vec\" target=\"_blank\" rel=\"noopener\">sqlite-vec</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Vector search in a single SQLite file. Absurdly simple local RAG.</p>\n        </article>\n      </div>\n    </section>\n    <section class=\"section\" id=\"cat-5\">\n      <div class=\"sec-head\">\n        <h2><span class=\"ico\">🎨</span> Media AI</h2>\n        <span class=\"count\">20 tools</span>\n      </div>\n      <p class=\"blurb\">Images, video, voice and OCR — all free and mostly local.</p>\n      <div class=\"grid\">\n        <article class=\"card\" data-search=\"comfyui node-based diffusion engine. the most powerful free image/video generation ui on earth. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/comfyanonymous/ComfyUI\" target=\"_blank\" rel=\"noopener\">ComfyUI</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Node-based diffusion engine. The most powerful free image/video generation UI on earth.</p>\n        </article>\n        <article class=\"card\" data-search=\"stable diffusion webui the classic one-click sd interface. enormous ecosystem of extensions. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/AUTOMATIC1111/stable-diffusion-webui\" target=\"_blank\" rel=\"noopener\">Stable Diffusion WebUI</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>The classic one-click SD interface. Enormous ecosystem of extensions.</p>\n        </article>\n        <article class=\"card\" data-search=\"invokeai professional creative studio for local image generation with unified canvas. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/invoke-ai/InvokeAI\" target=\"_blank\" rel=\"noopener\">InvokeAI</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Professional creative studio for local image generation with unified canvas.</p>\n        </article>\n        <article class=\"card\" data-search=\"forge optimized webui fork — faster, lower vram, same extensions. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/lllyasviel/stable-diffusion-webui-forge\" target=\"_blank\" rel=\"noopener\">Forge</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Optimized WebUI fork — faster, lower VRAM, same extensions.</p>\n        </article>\n        <article class=\"card\" data-search=\"diffusers hugging face&#x27;s library for state-of-the-art diffusion models in pytorch. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/huggingface/diffusers\" target=\"_blank\" rel=\"noopener\">Diffusers</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Hugging Face&#x27;s library for state-of-the-art diffusion models in PyTorch.</p>\n        </article>\n        <article class=\"card\" data-search=\"ltx-video fast open-source text-to-video generation that runs on consumer gpus. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/Lightricks/LTX-Video\" target=\"_blank\" rel=\"noopener\">LTX-Video</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Fast open-source text-to-video generation that runs on consumer GPUs.</p>\n        </article>\n        <article class=\"card\" data-search=\"whisper openai&#x27;s speech recognition — transcribe any language, gpu or cpu, free. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/openai/whisper\" target=\"_blank\" rel=\"noopener\">Whisper</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>OpenAI&#x27;s speech recognition — transcribe any language, GPU or CPU, free.</p>\n        </article>\n        <article class=\"card\" data-search=\"faster-whisper 4x faster whisper with lower memory using ctranslate2. what you should actually deploy. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/SYSTRAN/faster-whisper\" target=\"_blank\" rel=\"noopener\">faster-whisper</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>4x faster Whisper with lower memory using CTranslate2. What you should actually deploy.</p>\n        </article>\n        <article class=\"card\" data-search=\"whisper.cpp whisper in pure c/c++. runs on a raspberry pi, no gpu or python needed. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/ggml-org/whisper.cpp\" target=\"_blank\" rel=\"noopener\">whisper.cpp</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Whisper in pure C/C++. Runs on a Raspberry Pi, no GPU or Python needed.</p>\n        </article>\n        <article class=\"card\" data-search=\"kokoro tts 82m-parameter text-to-speech that sounds better than paid apis. runs on cpu. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/hexgrad/kokoro\" target=\"_blank\" rel=\"noopener\">Kokoro TTS</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>82M-parameter text-to-speech that sounds better than paid APIs. Runs on CPU.</p>\n        </article>\n        <article class=\"card\" data-search=\"piper fast, lightweight neural tts for home automation and edge devices. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/rhasspy/piper\" target=\"_blank\" rel=\"noopener\">Piper</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Fast, lightweight neural TTS for home automation and edge devices.</p>\n        </article>\n        <article class=\"card\" data-search=\"fish speech open multilingual tts + voice cloning with a few seconds of reference audio. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/fishaudio/fish-speech\" target=\"_blank\" rel=\"noopener\">Fish Speech</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Open multilingual TTS + voice cloning with a few seconds of reference audio.</p>\n        </article>\n        <article class=\"card\" data-search=\"openvoice instant voice cloning + tone/emotion control from myshell, mit licensed. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/myshell-ai/OpenVoice\" target=\"_blank\" rel=\"noopener\">OpenVoice</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Instant voice cloning + tone/emotion control from MyShell, MIT licensed.</p>\n        </article>\n        <article class=\"card\" data-search=\"rvc retrieval-based voice conversion — train a voice model on 10 minutes of audio. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI\" target=\"_blank\" rel=\"noopener\">RVC</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Retrieval-based voice conversion — train a voice model on 10 minutes of audio.</p>\n        </article>\n        <article class=\"card\" data-search=\"bark suno&#x27;s text-to-audio model: speech, music, laughter, sound effects. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/suno-ai/bark\" target=\"_blank\" rel=\"noopener\">Bark</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Suno&#x27;s text-to-audio model: speech, music, laughter, sound effects.</p>\n        </article>\n        <article class=\"card\" data-search=\"paddleocr best open-source ocr. 100+ languages, tables, layouts, documents. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/PaddlePaddle/PaddleOCR\" target=\"_blank\" rel=\"noopener\">PaddleOCR</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Best open-source OCR. 100+ languages, tables, layouts, documents.</p>\n        </article>\n        <article class=\"card\" data-search=\"tesseract the free ocr standard, maintained by google since 2006. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/tesseract-ocr/tesseract\" target=\"_blank\" rel=\"noopener\">Tesseract</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>The free OCR standard, maintained by Google since 2006.</p>\n        </article>\n        <article class=\"card\" data-search=\"deep-live-cam real-time face swap / deepfake with a single image. very popular, use ethically. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/hacksider/Deep-Live-Cam\" target=\"_blank\" rel=\"noopener\">Deep-Live-Cam</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Real-time face swap / deepfake with a single image. Very popular, use ethically.</p>\n        </article>\n        <article class=\"card\" data-search=\"rembg remove image backgrounds locally, free, no api limits. also a cli. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/danielgatis/rembg\" target=\"_blank\" rel=\"noopener\">rembg</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Remove image backgrounds locally, free, no API limits. Also a CLI.</p>\n        </article>\n        <article class=\"card\" data-search=\"real-esrgan free upscaling and face restoration for images and video. media ai github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/xinntao/Real-ESRGAN\" target=\"_blank\" rel=\"noopener\">Real-ESRGAN</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Free upscaling and face restoration for images and video.</p>\n        </article>\n      </div>\n    </section>\n    <section class=\"section\" id=\"cat-6\">\n      <div class=\"sec-head\">\n        <h2><span class=\"ico\">🎓</span> Prompts &amp; Learning</h2>\n        <span class=\"count\">16 tools</span>\n      </div>\n      <p class=\"blurb\">Prompt libraries, courses and the best repos to actually learn from.</p>\n      <div class=\"grid\">\n        <article class=\"card\" data-search=\"leaked system prompts actual system prompts behind chatgpt, claude, cursor, v0 and friends. best prompt-engineering study material. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/asgeirtj/system_prompts_leaks\" target=\"_blank\" rel=\"noopener\">Leaked System Prompts</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Actual system prompts behind ChatGPT, Claude, Cursor, v0 and friends. Best prompt-engineering study material.</p>\n        </article>\n        <article class=\"card\" data-search=\"fabric daniel miessler&#x27;s library of 200+ battle-tested prompt patterns, usable as a cli. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/danielmiessler/fabric\" target=\"_blank\" rel=\"noopener\">Fabric</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Daniel Miessler&#x27;s library of 200+ battle-tested prompt patterns, usable as a CLI.</p>\n        </article>\n        <article class=\"card\" data-search=\"prompt engineering guide dair.ai&#x27;s comprehensive, free course on prompting techniques. start here for the fundamentals. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/dair-ai/Prompt-Engineering-Guide\" target=\"_blank\" rel=\"noopener\">Prompt Engineering Guide</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>DAIR.AI&#x27;s comprehensive, free course on prompting techniques. Start here for the fundamentals.</p>\n        </article>\n        <article class=\"card\" data-search=\"awesome chatgpt prompts the famous prompt collection that kick-started the whole genre. 100k+ stars. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/f/awesome-chatgpt-prompts\" target=\"_blank\" rel=\"noopener\">Awesome ChatGPT Prompts</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>The famous prompt collection that kick-started the whole genre. 100k+ stars.</p>\n        </article>\n        <article class=\"card\" data-search=\"llm course maxime labonne&#x27;s roadmap + colab notebooks from theory to fine-tuning. free and world-class. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/mlabonne/llm-course\" target=\"_blank\" rel=\"noopener\">LLM Course</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Maxime Labonne&#x27;s roadmap + Colab notebooks from theory to fine-tuning. Free and world-class.</p>\n        </article>\n        <article class=\"card\" data-search=\"llms from scratch build a gpt from zero in pytorch, step by step, with the book&#x27;s code. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/rasbt/LLMs-from-scratch\" target=\"_blank\" rel=\"noopener\">LLMs From Scratch</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Build a GPT from zero in PyTorch, step by step, with the book&#x27;s code.</p>\n        </article>\n        <article class=\"card\" data-search=\"nanogpt karpathy&#x27;s 300-line gpt. the single best file to read to understand transformers. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/karpathy/nanoGPT\" target=\"_blank\" rel=\"noopener\">nanoGPT</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Karpathy&#x27;s 300-line GPT. The single best file to read to understand transformers.</p>\n        </article>\n        <article class=\"card\" data-search=\"ai for beginners microsoft&#x27;s 12-week free curriculum covering neural nets, nlp, cv and more. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/microsoft/AI-For-Beginners\" target=\"_blank\" rel=\"noopener\">AI for Beginners</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Microsoft&#x27;s 12-week free curriculum covering neural nets, NLP, CV and more.</p>\n        </article>\n        <article class=\"card\" data-search=\"generative ai for beginners 21 free lessons on building generative ai apps. comes with runnable code. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/microsoft/generative-ai-for-beginners\" target=\"_blank\" rel=\"noopener\">Generative AI for Beginners</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>21 free lessons on building generative AI apps. Comes with runnable code.</p>\n        </article>\n        <article class=\"card\" data-search=\"anthropic cookbook official recipes for tool use, rag, vision and agent design patterns. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/anthropics/anthropic-cookbook\" target=\"_blank\" rel=\"noopener\">Anthropic Cookbook</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Official recipes for tool use, RAG, vision and agent design patterns.</p>\n        </article>\n        <article class=\"card\" data-search=\"openai cookbook production-grade examples for embeddings, function calling, evals and structured output. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/openai/openai-cookbook\" target=\"_blank\" rel=\"noopener\">OpenAI Cookbook</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Production-grade examples for embeddings, function calling, evals and structured output.</p>\n        </article>\n        <article class=\"card\" data-search=\"hugging face agents course free certified course on building ai agents with smolagents, llamaindex and langgraph. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/huggingface/agents-course\" target=\"_blank\" rel=\"noopener\">Hugging Face Agents Course</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Free certified course on building AI agents with smolagents, LlamaIndex and LangGraph.</p>\n        </article>\n        <article class=\"card\" data-search=\"made with ml end-to-end mlops course: data, training, serving, monitoring. extremely practical. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/GokuMohandas/Made-With-ML\" target=\"_blank\" rel=\"noopener\">Made With ML</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>End-to-end MLOps course: data, training, serving, monitoring. Extremely practical.</p>\n        </article>\n        <article class=\"card\" data-search=\"designing ml systems chip huyen&#x27;s free guide to ml system design interviews and architecture. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/chiphuyen/machine-learning-systems-design\" target=\"_blank\" rel=\"noopener\">Designing ML Systems</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Chip Huyen&#x27;s free guide to ML system design interviews and architecture.</p>\n        </article>\n        <article class=\"card\" data-search=\"applied ml case studies of how real companies put ml into production. great for credibility fast. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/eugeneyan/applied-ml\" target=\"_blank\" rel=\"noopener\">Applied ML</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Case studies of how real companies put ML into production. Great for credibility fast.</p>\n        </article>\n        <article class=\"card\" data-search=\"awesome llm curated map of every important llm paper, framework and tool. prompts &amp; learning github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/Hannibal046/Awesome-LLM\" target=\"_blank\" rel=\"noopener\">Awesome LLM</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Curated map of every important LLM paper, framework and tool.</p>\n        </article>\n      </div>\n    </section>\n    <section class=\"section\" id=\"cat-7\">\n      <div class=\"sec-head\">\n        <h2><span class=\"ico\">🏠</span> Self-Hosted</h2>\n        <span class=\"count\">13 tools</span>\n      </div>\n      <p class=\"blurb\">Free open-source replacements that cancel paid subscriptions.</p>\n      <div class=\"grid\">\n        <article class=\"card\" data-search=\"supabase open-source firebase alternative: postgres, auth, storage, edge functions. self-host free. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/supabase/supabase\" target=\"_blank\" rel=\"noopener\">Supabase</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Open-source Firebase alternative: Postgres, auth, storage, edge functions. Self-host free.</p>\n        </article>\n        <article class=\"card\" data-search=\"appwrite all-in-one backend (auth, db, storage, functions) with a generous free cloud tier. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/appwrite/appwrite\" target=\"_blank\" rel=\"noopener\">Appwrite</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>All-in-one backend (auth, DB, storage, functions) with a generous free cloud tier.</p>\n        </article>\n        <article class=\"card\" data-search=\"cal.com open-source calendly. free scheduling plus a paid-tier saas you could resell. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/calcom/cal.com\" target=\"_blank\" rel=\"noopener\">Cal.com</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Open-source Calendly. Free scheduling plus a paid-tier SaaS you could resell.</p>\n        </article>\n        <article class=\"card\" data-search=\"twenty modern open-source crm (salesforce alternative). self-host free. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/twentyhq/twenty\" target=\"_blank\" rel=\"noopener\">Twenty</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Modern open-source CRM (Salesforce alternative). Self-host free.</p>\n        </article>\n        <article class=\"card\" data-search=\"hoppscotch free postman alternative that runs in a browser tab. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/hoppscotch/hoppscotch\" target=\"_blank\" rel=\"noopener\">Hoppscotch</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Free Postman alternative that runs in a browser tab.</p>\n        </article>\n        <article class=\"card\" data-search=\"stirling pdf 50+ pdf tools (merge, ocr, sign, compress) fully local. kills a paid subscription instantly. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/Stirling-Tools/Stirling-PDF\" target=\"_blank\" rel=\"noopener\">Stirling PDF</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>50+ PDF tools (merge, OCR, sign, compress) fully local. Kills a paid subscription instantly.</p>\n        </article>\n        <article class=\"card\" data-search=\"immich google photos replacement with ai search and face recognition, self-hosted. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/immich-app/immich\" target=\"_blank\" rel=\"noopener\">Immich</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Google Photos replacement with AI search and face recognition, self-hosted.</p>\n        </article>\n        <article class=\"card\" data-search=\"it-tools 80+ hand-crafted developer utilities (hashes, jwt, cron, converters) in one page. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/CorentinTh/it-tools\" target=\"_blank\" rel=\"noopener\">IT-Tools</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>80+ hand-crafted developer utilities (hashes, JWT, cron, converters) in one page.</p>\n        </article>\n        <article class=\"card\" data-search=\"umami privacy-first google analytics alternative. free and cookieless. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/umami-software/umami\" target=\"_blank\" rel=\"noopener\">Umami</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Privacy-first Google Analytics alternative. Free and cookieless.</p>\n        </article>\n        <article class=\"card\" data-search=\"plausible lightweight open-source web analytics. self-host or use their cheap ce tier. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/plausible/analytics\" target=\"_blank\" rel=\"noopener\">Plausible</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Lightweight open-source web analytics. Self-host or use their cheap CE tier.</p>\n        </article>\n        <article class=\"card\" data-search=\"listmonk self-hosted newsletter + mailing list manager. run a paid newsletter for $0. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/knadh/listmonk\" target=\"_blank\" rel=\"noopener\">Listmonk</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Self-hosted newsletter + mailing list manager. Run a paid newsletter for $0.</p>\n        </article>\n        <article class=\"card\" data-search=\"ghost professional publishing platform with memberships and paid subscriptions built in. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/TryGhost/Ghost\" target=\"_blank\" rel=\"noopener\">Ghost</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Professional publishing platform with memberships and paid subscriptions built in.</p>\n        </article>\n        <article class=\"card\" data-search=\"postiz open-source social media scheduler — queue your ai tips to x, linkedin and telegram at once. self-hosted github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/gitroomhq/postiz-app\" target=\"_blank\" rel=\"noopener\">Postiz</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Open-source social media scheduler — queue your AI tips to X, LinkedIn and Telegram at once.</p>\n        </article>\n      </div>\n    </section>\n    <section class=\"section\" id=\"cat-8\">\n      <div class=\"sec-head\">\n        <h2><span class=\"ico\">☁️</span> Free Infra</h2>\n        <span class=\"count\">12 tools</span>\n      </div>\n      <p class=\"blurb\">Where to run everything 24/7 without paying or needing home internet.</p>\n      <div class=\"grid\">\n        <article class=\"card\" data-search=\"github actions 2,000 free compute minutes/month for automated scraping, posting and cron jobs. free forever for public repos. free infra docs.github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://docs.github.com/en/actions\" target=\"_blank\" rel=\"noopener\">GitHub Actions</a></h3>\n            <span class=\"host\">docs.github.com</span>\n          </div>\n          <p>2,000 free compute minutes/month for automated scraping, posting and cron jobs. Free forever for public repos.</p>\n        </article>\n        <article class=\"card\" data-search=\"cloudflare workers 100,000 free requests/day serverless functions + kv storage. the best free bot hosting on the internet. free infra workers.cloudflare.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://workers.cloudflare.com\" target=\"_blank\" rel=\"noopener\">Cloudflare Workers</a></h3>\n            <span class=\"host\">workers.cloudflare.com</span>\n          </div>\n          <p>100,000 free requests/day serverless functions + KV storage. The best free bot hosting on the internet.</p>\n        </article>\n        <article class=\"card\" data-search=\"cloudflare pages free static hosting with unlimited bandwidth. perfect for your vault page. free infra pages.cloudflare.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://pages.cloudflare.com\" target=\"_blank\" rel=\"noopener\">Cloudflare Pages</a></h3>\n            <span class=\"host\">pages.cloudflare.com</span>\n          </div>\n          <p>Free static hosting with unlimited bandwidth. Perfect for your Vault page.</p>\n        </article>\n        <article class=\"card\" data-search=\"github pages free static site hosting straight from a repo. zero config, custom domain supported. free infra pages.github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://pages.github.com\" target=\"_blank\" rel=\"noopener\">GitHub Pages</a></h3>\n            <span class=\"host\">pages.github.com</span>\n          </div>\n          <p>Free static site hosting straight from a repo. Zero config, custom domain supported.</p>\n        </article>\n        <article class=\"card\" data-search=\"vercel free hobby tier for next.js apps and serverless endpoints (non-commercial use). free infra vercel.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://vercel.com\" target=\"_blank\" rel=\"noopener\">Vercel</a></h3>\n            <span class=\"host\">vercel.com</span>\n          </div>\n          <p>Free hobby tier for Next.js apps and serverless endpoints (non-commercial use).</p>\n        </article>\n        <article class=\"card\" data-search=\"hugging face spaces free hosting for gradio/streamlit ai demos, including free cpu and some gpu time. free infra huggingface.co\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://huggingface.co/spaces\" target=\"_blank\" rel=\"noopener\">Hugging Face Spaces</a></h3>\n            <span class=\"host\">huggingface.co</span>\n          </div>\n          <p>Free hosting for Gradio/Streamlit AI demos, including free CPU and some GPU time.</p>\n        </article>\n        <article class=\"card\" data-search=\"google colab free gpu notebooks. run fine-tuning and batch ai jobs without owning hardware. free infra colab.research.google.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://colab.research.google.com\" target=\"_blank\" rel=\"noopener\">Google Colab</a></h3>\n            <span class=\"host\">colab.research.google.com</span>\n          </div>\n          <p>Free GPU notebooks. Run fine-tuning and batch AI jobs without owning hardware.</p>\n        </article>\n        <article class=\"card\" data-search=\"kaggle notebooks free 30 hours/week of gpu time (t4/p100) plus free datasets and competitions. free infra kaggle.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://www.kaggle.com/code\" target=\"_blank\" rel=\"noopener\">Kaggle Notebooks</a></h3>\n            <span class=\"host\">kaggle.com</span>\n          </div>\n          <p>Free 30 hours/week of GPU time (T4/P100) plus free datasets and competitions.</p>\n        </article>\n        <article class=\"card\" data-search=\"oracle cloud always free genuinely free-forever arm vms (up to 4 ocpu / 24gb ram). the best free vpn/bot server. free infra oracle.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://www.oracle.com/cloud/free/\" target=\"_blank\" rel=\"noopener\">Oracle Cloud Always Free</a></h3>\n            <span class=\"host\">oracle.com</span>\n          </div>\n          <p>Genuinely free-forever ARM VMs (up to 4 OCPU / 24GB RAM). The best free VPN/bot server.</p>\n        </article>\n        <article class=\"card\" data-search=\"uptime kuma self-hosted uptime monitor so you know the second your bot or site dies. free infra github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/louislam/uptime-kuma\" target=\"_blank\" rel=\"noopener\">Uptime Kuma</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Self-hosted uptime monitor so you know the second your bot or site dies.</p>\n        </article>\n        <article class=\"card\" data-search=\"dozzle free real-time web log viewer for docker — debug your self-hosted stack fast. free infra github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/amir20/dozzle\" target=\"_blank\" rel=\"noopener\">Dozzle</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Free real-time web log viewer for Docker — debug your self-hosted stack fast.</p>\n        </article>\n        <article class=\"card\" data-search=\"caddy automatic https with one line of config. free tls for every self-hosted app. free infra github.com\">\n          <div class=\"card-top\">\n            <h3><a href=\"https://github.com/caddyserver/caddy\" target=\"_blank\" rel=\"noopener\">Caddy</a></h3>\n            <span class=\"host\">github.com</span>\n          </div>\n          <p>Automatic HTTPS with one line of config. Free TLS for every self-hosted app.</p>\n        </article>\n      </div>\n    </section>\n  </div>\n  <p class=\"empty\" id=\"empty\">No matches. Try a shorter keyword.</p>\n\n  <div class=\"mono-wrap\">\n    <h2>💰 How to actually make money with this</h2>\n    <p class=\"lead\">The Vault is the bait; these are the six revenue channels that AI-niche Telegram channels\n    realistically run in 2026. Start with the first two, add the rest once you pass ~1,000 subscribers.</p>\n    <div class=\"mono-grid\">\n      <div class=\"mono\"><h3>Affiliate links</h3><p>Every post includes a VPS / domain / course affiliate link. Telegram channels in the AI niche commonly convert 1–3% of clicks; 1,000 views/day can produce real monthly income.</p></div>\n      <div class=\"mono\"><h3>Sponsored posts</h3><p>Once you pass ~2,000 subscribers, AI tool founders pay for a single post or a pinned week. Publish a simple rate card: per post, per week pinned, per month bundle.</p></div>\n      <div class=\"mono\"><h3>Freemium Vault</h3><p>Free Vault tier via referrals (what this bot does) → paid Pro pack with 300+ repos, prompt packs and a Notion tracker. Sell via Gumroad, Lemon Squeezy or PayPal.</p></div>\n      <div class=\"mono\"><h3>Consulting / builds</h3><p>Your scraper + bot setup is itself a product. Offer &#x27;done-for-you Telegram growth bot&#x27; for $150–500 per client. One client beats months of affiliate clicks.</p></div>\n      <div class=\"mono\"><h3>Paid private channel</h3><p>Keep the main channel free for reach and run a paid private group for build-alongs, code reviews and weekly office hours.</p></div>\n      <div class=\"mono\"><h3>Newsletter cross-sell</h3><p>Push Vault users into a free email list (Listmonk/Ghost) and monetize the list later with sponsorships and your own products.</p></div>\n    </div>\n  </div>\n\n  <div class=\"cta\">\n    <h2>Want the daily version?</h2>\n    <p>New free AI repos, local tools and free API drops posted every day — no fluff, no paywall.</p>\n    <a class=\"btn\" href=\"__CHANNEL_URL__\">Join __CHANNEL_HANDLE__ →</a>\n    <p style=\"margin:14px 0 0\"><a href=\"#top\" style=\"color:#8b98ad;font-size:13px\">↑ Back to the top</a></p>\n  </div>\n\n  <footer>\n    Every link points to the official project page or repository. Nothing here is paid placement.<br>\n    Built with the AI Telegram Growth Suite · Free to share, remix and host anywhere.\n  </footer>\n</div>\n\n<script type=\"application/json\" id=\"vault-data\">[{\"c\": \"Local AI\", \"n\": \"Ollama\", \"u\": \"https://github.com/ollama/ollama\", \"d\": \"One-command local LLM runner. `ollama run llama3` and you're chatting offline. The #1 free local AI tool.\"}, {\"c\": \"Local AI\", \"n\": \"llama.cpp\", \"u\": \"https://github.com/ggml-org/llama.cpp\", \"d\": \"The C/C++ engine that made local AI possible. Runs GGUF models on CPU, CUDA, Metal, Vulkan.\"}, {\"c\": \"Local AI\", \"n\": \"llamafile\", \"u\": \"https://github.com/Mozilla-Ocho/llamafile\", \"d\": \"Single-file executable LLM. Download one file, run it, get a chat UI. Nothing to install.\"}, {\"c\": \"Local AI\", \"n\": \"LM Studio\", \"u\": \"https://lmstudio.ai\", \"d\": \"Free desktop GUI for local models with a built-in OpenAI-compatible server on port 1234.\"}, {\"c\": \"Local AI\", \"n\": \"vLLM\", \"u\": \"https://github.com/vllm-project/vllm\", \"d\": \"High-throughput inference server. The standard for self-hosted production APIs.\"}, {\"c\": \"Local AI\", \"n\": \"SGLang\", \"u\": \"https://github.com/sgl-project/sglang\", \"d\": \"Fast structured-generation runtime with RadixAttention. Great for agents and tool-calling.\"}, {\"c\": \"Local AI\", \"n\": \"llama-cpp-python\", \"u\": \"https://github.com/abetlen/llama-cpp-python\", \"d\": \"Python bindings for llama.cpp — drop-in OpenAI-style API inside your own scripts.\"}, {\"c\": \"Local AI\", \"n\": \"ExLlamaV2\", \"u\": \"https://github.com/turboderp-org/exllamav2\", \"d\": \"Extremely fast quantized inference for modern GPUs. Best-in-class EXL2 speed.\"}, {\"c\": \"Local AI\", \"n\": \"Ollama WebUI / Open WebUI\", \"u\": \"https://github.com/open-webui/open-webui\", \"d\": \"A gorgeous self-hosted ChatGPT-style UI for Ollama and any OpenAI-compatible endpoint.\"}, {\"c\": \"Local AI\", \"n\": \"Jan\", \"u\": \"https://github.com/menloresearch/jan\", \"d\": \"Open-source desktop ChatGPT alternative. 100% offline, no account, one installer.\"}, {\"c\": \"Local AI\", \"n\": \"GPT4All\", \"u\": \"https://github.com/nomic-ai/gpt4all\", \"d\": \"Run local LLMs on any laptop CPU. Includes a clean desktop chat app + Python SDK.\"}, {\"c\": \"Local AI\", \"n\": \"text-generation-webui\", \"u\": \"https://github.com/oobabooga/text-generation-webui\", \"d\": \"The classic all-in-one web UI for local models — supports every loader and quant format.\"}, {\"c\": \"Local AI\", \"n\": \"LiteLLM\", \"u\": \"https://github.com/BerriAI/litellm\", \"d\": \"One Python/OpenAI-style interface for 100+ providers (OpenAI, Gemini, Groq, Ollama). Swap models with one string.\"}, {\"c\": \"Local AI\", \"n\": \"One API\", \"u\": \"https://github.com/songquanpeng/one-api\", \"d\": \"Self-hosted LLM API gateway: one key, many providers, usage tracking and load balancing.\"}, {\"c\": \"Free APIs\", \"n\": \"Free LLM API Resources\", \"u\": \"https://github.com/cheahjs/free-llm-api-resources\", \"d\": \"The definitive community-maintained list of every free LLM API tier (updated constantly). Bookmark this one.\"}, {\"c\": \"Free APIs\", \"n\": \"Google AI Studio (Gemini)\", \"u\": \"https://aistudio.google.com/apikey\", \"d\": \"Free API key for Gemini Flash models with a generous daily request quota. Best free vision + long context.\"}, {\"c\": \"Free APIs\", \"n\": \"Groq Console\", \"u\": \"https://console.groq.com\", \"d\": \"Free tier running Llama/Qwen on LPUs at 300+ tokens/sec. Insanely fast for agents.\"}, {\"c\": \"Free APIs\", \"n\": \"Cerebras Inference\", \"u\": \"https://cloud.cerebras.ai\", \"d\": \"Free tier with ~1000+ tokens/sec inference. Fastest public endpoints available.\"}, {\"c\": \"Free APIs\", \"n\": \"OpenRouter (free models)\", \"u\": \"https://openrouter.ai/models?max_price=0\", \"d\": \"Dozens of `:free` models behind one key. Great for prototyping without spending anything.\"}, {\"c\": \"Free APIs\", \"n\": \"GitHub Models\", \"u\": \"https://github.com/marketplace/models\", \"d\": \"Every GitHub account gets free access to frontier models (GPT, Llama, Mistral) via a PAT.\"}, {\"c\": \"Free APIs\", \"n\": \"Mistral La Plateforme\", \"u\": \"https://console.mistral.ai\", \"d\": \"Free experimental tier including Mistral Small / Codestral. Strong European option.\"}, {\"c\": \"Free APIs\", \"n\": \"Cloudflare Workers AI\", \"u\": \"https://developers.cloudflare.com/workers-ai/\", \"d\": \"Free daily neuron allocation for hosted Llama, Whisper, embeddings and image models at the edge.\"}, {\"c\": \"Free APIs\", \"n\": \"Hugging Face Inference\", \"u\": \"https://huggingface.co/docs/api-inference\", \"d\": \"Free monthly inference credits across thousands of open models, plus free Spaces hosting.\"}, {\"c\": \"Free APIs\", \"n\": \"NVIDIA NIM\", \"u\": \"https://build.nvidia.com\", \"d\": \"Free API credits for hosted open models (Llama, Nemotron, DeepSeek) with an OpenAI-compatible endpoint.\"}, {\"c\": \"Agents\", \"n\": \"n8n\", \"u\": \"https://github.com/n8n-io/n8n\", \"d\": \"Fair-code workflow automation with native AI nodes. Self-host free forever — the backbone of AI side hustles.\"}, {\"c\": \"Agents\", \"n\": \"Dify\", \"u\": \"https://github.com/langgenius/dify\", \"d\": \"Visual LLM app builder: RAG, agents, workflows, API + embeddable chat widget. Self-host for $0.\"}, {\"c\": \"Agents\", \"n\": \"Langflow\", \"u\": \"https://github.com/langflow-ai/langflow\", \"d\": \"Drag-and-drop visual builder for LangChain agents. Exports to a real API instantly.\"}, {\"c\": \"Agents\", \"n\": \"Flowise\", \"u\": \"https://github.com/FlowiseAI/Flowise\", \"d\": \"Low-code agent/chatflow builder. Ship a custom AI chatbot in an afternoon.\"}, {\"c\": \"Agents\", \"n\": \"AutoGPT\", \"u\": \"https://github.com/Significant-Gravitas/AutoGPT\", \"d\": \"The project that started the autonomous-agent wave. Now a visual agent platform.\"}, {\"c\": \"Agents\", \"n\": \"MetaGPT\", \"u\": \"https://github.com/geekan/MetaGPT\", \"d\": \"Multi-agent software company: give it a one-line spec, get PRD + design + code.\"}, {\"c\": \"Agents\", \"n\": \"CrewAI\", \"u\": \"https://github.com/crewAIInc/crewAI\", \"d\": \"Role-based multi-agent framework. Define a crew of specialists and let them collaborate.\"}, {\"c\": \"Agents\", \"n\": \"AutoGen\", \"u\": \"https://github.com/microsoft/autogen\", \"d\": \"Microsoft's framework for conversable multi-agent systems and tool use.\"}, {\"c\": \"Agents\", \"n\": \"LangGraph\", \"u\": \"https://github.com/langchain-ai/langgraph\", \"d\": \"Stateful, cyclic agent graphs with checkpointing. What most production agents actually run on.\"}, {\"c\": \"Agents\", \"n\": \"smolagents\", \"u\": \"https://github.com/huggingface/smolagents\", \"d\": \"Tiny code-writing agents in ~1k lines. Best repo to actually *read* to learn agents.\"}, {\"c\": \"Agents\", \"n\": \"PydanticAI\", \"u\": \"https://github.com/pydantic/pydantic-ai\", \"d\": \"Type-safe agent framework from the Pydantic team. Structured outputs that never break.\"}, {\"c\": \"Agents\", \"n\": \"Agno\", \"u\": \"https://github.com/agno-agi/agno\", \"d\": \"Blazing-fast agent framework with memory, knowledge and multi-modal tools built in.\"}, {\"c\": \"Agents\", \"n\": \"OpenAI Agents SDK\", \"u\": \"https://github.com/openai/openai-agents-python\", \"d\": \"Official lightweight agents + handoffs + guardrails + tracing. Provider-agnostic.\"}, {\"c\": \"Agents\", \"n\": \"Semantic Kernel\", \"u\": \"https://github.com/microsoft/semantic-kernel\", \"d\": \"Enterprise-grade LLM orchestration for C#, Python and Java.\"}, {\"c\": \"Agents\", \"n\": \"Activepieces\", \"u\": \"https://github.com/activepieces/activepieces\", \"d\": \"MIT-licensed Zapier alternative with AI pieces. Unlimited self-hosted automations, free.\"}, {\"c\": \"Agents\", \"n\": \"browser-use\", \"u\": \"https://github.com/browser-use/browser-use\", \"d\": \"Let an LLM drive a real browser. The fastest way to automate any website with AI.\"}, {\"c\": \"Agents\", \"n\": \"Stagehand\", \"u\": \"https://github.com/browserbase/stagehand\", \"d\": \"AI browser automation that mixes Playwright code with natural-language actions.\"}, {\"c\": \"Coding AI\", \"n\": \"Cline\", \"u\": \"https://github.com/cline/cline\", \"d\": \"Autonomous coding agent inside VS Code. Reads files, writes code, runs terminal commands.\"}, {\"c\": \"Coding AI\", \"n\": \"Continue\", \"u\": \"https://github.com/continuedev/continue\", \"d\": \"Open-source IDE copilot. Point it at Ollama or any API — free forever, fully local option.\"}, {\"c\": \"Coding AI\", \"n\": \"Aider\", \"u\": \"https://github.com/Aider-AI/aider\", \"d\": \"AI pair-programming in your terminal with automatic git commits. Best git-aware coding agent.\"}, {\"c\": \"Coding AI\", \"n\": \"OpenHands\", \"u\": \"https://github.com/All-Hands-AI/OpenHands\", \"d\": \"Open platform for AI software engineers (formerly OpenDevin). Browses, codes, tests.\"}, {\"c\": \"Coding AI\", \"n\": \"Goose\", \"u\": \"https://github.com/block/goose\", \"d\": \"Block's open-source local AI agent that installs, executes and edits code on your machine.\"}, {\"c\": \"Coding AI\", \"n\": \"Roo Code\", \"u\": \"https://github.com/RooCodeInc/Roo-Code\", \"d\": \"VS Code agent with custom modes (architect / coder / debugger) and multi-model support.\"}, {\"c\": \"Coding AI\", \"n\": \"Gemini CLI\", \"u\": \"https://github.com/google-gemini/gemini-cli\", \"d\": \"Google's open-source terminal agent with a very large free-tier quota.\"}, {\"c\": \"Coding AI\", \"n\": \"Qwen Code\", \"u\": \"https://github.com/QwenLM/qwen-code\", \"d\": \"Free CLI coding agent tuned for Qwen3-Coder with generous hosted limits.\"}, {\"c\": \"Coding AI\", \"n\": \"OpenAI Codex CLI\", \"u\": \"https://github.com/openai/codex\", \"d\": \"OpenAI's lightweight open-source coding agent that runs locally in your terminal.\"}, {\"c\": \"Coding AI\", \"n\": \"Tabby\", \"u\": \"https://github.com/TabbyML/tabby\", \"d\": \"Self-hosted GitHub Copilot alternative. Runs on your own GPU, zero data leaves your box.\"}, {\"c\": \"Coding AI\", \"n\": \"SWE-agent\", \"u\": \"https://github.com/SWE-agent/SWE-agent\", \"d\": \"Princeton's research agent that turns GitHub issues into pull requests.\"}, {\"c\": \"Coding AI\", \"n\": \"Void\", \"u\": \"https://github.com/voideditor/void\", \"d\": \"Open-source AI-native code editor (Cursor alternative) with bring-your-own-key.\"}, {\"c\": \"Coding AI\", \"n\": \"Cody\", \"u\": \"https://github.com/sourcegraph/cody\", \"d\": \"Sourcegraph's free AI coding assistant with full-repo context. Self-hostable for teams.\"}, {\"c\": \"RAG & Data\", \"n\": \"RAGFlow\", \"u\": \"https://github.com/infiniflow/ragflow\", \"d\": \"Deep-document-understanding RAG engine with a clean UI. Handles tables, scans, complex PDFs.\"}, {\"c\": \"RAG & Data\", \"n\": \"LlamaIndex\", \"u\": \"https://github.com/run-llama/llama_index\", \"d\": \"The data framework for LLM apps — 100+ loaders, indexes, retrievers, agents.\"}, {\"c\": \"RAG & Data\", \"n\": \"Haystack\", \"u\": \"https://github.com/deepset-ai/haystack\", \"d\": \"Production RAG pipelines from deepset. Composable, evaluation-first.\"}, {\"c\": \"RAG & Data\", \"n\": \"Chroma\", \"u\": \"https://github.com/chroma-core/chroma\", \"d\": \"The easiest open-source vector database. `pip install chromadb` and you're retrieving.\"}, {\"c\": \"RAG & Data\", \"n\": \"Qdrant\", \"u\": \"https://github.com/qdrant/qdrant\", \"d\": \"Rust vector search engine with filtering, hybrid search and a free cloud tier.\"}, {\"c\": \"RAG & Data\", \"n\": \"Milvus\", \"u\": \"https://github.com/milvus-io/milvus\", \"d\": \"Billion-scale vector database built for production semantic search.\"}, {\"c\": \"RAG & Data\", \"n\": \"LanceDB\", \"u\": \"https://github.com/lancedb/lancedb\", \"d\": \"Embedded vector DB with zero setup — the SQLite of vector search.\"}, {\"c\": \"RAG & Data\", \"n\": \"pgvector\", \"u\": \"https://github.com/pgvector/pgvector\", \"d\": \"Vector similarity search inside Postgres. If you already run Postgres, start here.\"}, {\"c\": \"RAG & Data\", \"n\": \"FAISS\", \"u\": \"https://github.com/facebookresearch/faiss\", \"d\": \"Meta's battle-tested library for billion-scale similarity search on CPU/GPU.\"}, {\"c\": \"RAG & Data\", \"n\": \"Unstructured\", \"u\": \"https://github.com/Unstructured-IO/unstructured\", \"d\": \"Turn any PDF/DOCX/HTML/email into clean LLM-ready chunks.\"}, {\"c\": \"RAG & Data\", \"n\": \"Docling\", \"u\": \"https://github.com/docling-project/docling\", \"d\": \"IBM's document converter — PDFs to structured markdown with layout + tables preserved.\"}, {\"c\": \"RAG & Data\", \"n\": \"MarkItDown\", \"u\": \"https://github.com/microsoft/markitdown\", \"d\": \"Microsoft's universal-to-Markdown converter. Perfect pre-processing for RAG.\"}, {\"c\": \"RAG & Data\", \"n\": \"Firecrawl\", \"u\": \"https://github.com/mendableai/firecrawl\", \"d\": \"Turn any website into LLM-ready markdown at scale. Self-host free.\"}, {\"c\": \"RAG & Data\", \"n\": \"Crawl4AI\", \"u\": \"https://github.com/unclecode/crawl4ai\", \"d\": \"Open-source LLM-friendly crawler. Free alternative to paid scraping APIs.\"}, {\"c\": \"RAG & Data\", \"n\": \"Jina Reader\", \"u\": \"https://github.com/jina-ai/reader\", \"d\": \"Prefix any URL with r.jina.ai to get clean markdown. Free, no key required.\"}, {\"c\": \"RAG & Data\", \"n\": \"MinerU\", \"u\": \"https://github.com/opendatalab/MinerU\", \"d\": \"High-accuracy PDF → markdown for scientific papers, formulas and tables included.\"}, {\"c\": \"RAG & Data\", \"n\": \"sqlite-vec\", \"u\": \"https://github.com/asg017/sqlite-vec\", \"d\": \"Vector search in a single SQLite file. Absurdly simple local RAG.\"}, {\"c\": \"Media AI\", \"n\": \"ComfyUI\", \"u\": \"https://github.com/comfyanonymous/ComfyUI\", \"d\": \"Node-based diffusion engine. The most powerful free image/video generation UI on earth.\"}, {\"c\": \"Media AI\", \"n\": \"Stable Diffusion WebUI\", \"u\": \"https://github.com/AUTOMATIC1111/stable-diffusion-webui\", \"d\": \"The classic one-click SD interface. Enormous ecosystem of extensions.\"}, {\"c\": \"Media AI\", \"n\": \"InvokeAI\", \"u\": \"https://github.com/invoke-ai/InvokeAI\", \"d\": \"Professional creative studio for local image generation with unified canvas.\"}, {\"c\": \"Media AI\", \"n\": \"Forge\", \"u\": \"https://github.com/lllyasviel/stable-diffusion-webui-forge\", \"d\": \"Optimized WebUI fork — faster, lower VRAM, same extensions.\"}, {\"c\": \"Media AI\", \"n\": \"Diffusers\", \"u\": \"https://github.com/huggingface/diffusers\", \"d\": \"Hugging Face's library for state-of-the-art diffusion models in PyTorch.\"}, {\"c\": \"Media AI\", \"n\": \"LTX-Video\", \"u\": \"https://github.com/Lightricks/LTX-Video\", \"d\": \"Fast open-source text-to-video generation that runs on consumer GPUs.\"}, {\"c\": \"Media AI\", \"n\": \"Whisper\", \"u\": \"https://github.com/openai/whisper\", \"d\": \"OpenAI's speech recognition — transcribe any language, GPU or CPU, free.\"}, {\"c\": \"Media AI\", \"n\": \"faster-whisper\", \"u\": \"https://github.com/SYSTRAN/faster-whisper\", \"d\": \"4x faster Whisper with lower memory using CTranslate2. What you should actually deploy.\"}, {\"c\": \"Media AI\", \"n\": \"whisper.cpp\", \"u\": \"https://github.com/ggml-org/whisper.cpp\", \"d\": \"Whisper in pure C/C++. Runs on a Raspberry Pi, no GPU or Python needed.\"}, {\"c\": \"Media AI\", \"n\": \"Kokoro TTS\", \"u\": \"https://github.com/hexgrad/kokoro\", \"d\": \"82M-parameter text-to-speech that sounds better than paid APIs. Runs on CPU.\"}, {\"c\": \"Media AI\", \"n\": \"Piper\", \"u\": \"https://github.com/rhasspy/piper\", \"d\": \"Fast, lightweight neural TTS for home automation and edge devices.\"}, {\"c\": \"Media AI\", \"n\": \"Fish Speech\", \"u\": \"https://github.com/fishaudio/fish-speech\", \"d\": \"Open multilingual TTS + voice cloning with a few seconds of reference audio.\"}, {\"c\": \"Media AI\", \"n\": \"OpenVoice\", \"u\": \"https://github.com/myshell-ai/OpenVoice\", \"d\": \"Instant voice cloning + tone/emotion control from MyShell, MIT licensed.\"}, {\"c\": \"Media AI\", \"n\": \"RVC\", \"u\": \"https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI\", \"d\": \"Retrieval-based voice conversion — train a voice model on 10 minutes of audio.\"}, {\"c\": \"Media AI\", \"n\": \"Bark\", \"u\": \"https://github.com/suno-ai/bark\", \"d\": \"Suno's text-to-audio model: speech, music, laughter, sound effects.\"}, {\"c\": \"Media AI\", \"n\": \"PaddleOCR\", \"u\": \"https://github.com/PaddlePaddle/PaddleOCR\", \"d\": \"Best open-source OCR. 100+ languages, tables, layouts, documents.\"}, {\"c\": \"Media AI\", \"n\": \"Tesseract\", \"u\": \"https://github.com/tesseract-ocr/tesseract\", \"d\": \"The free OCR standard, maintained by Google since 2006.\"}, {\"c\": \"Media AI\", \"n\": \"Deep-Live-Cam\", \"u\": \"https://github.com/hacksider/Deep-Live-Cam\", \"d\": \"Real-time face swap / deepfake with a single image. Very popular, use ethically.\"}, {\"c\": \"Media AI\", \"n\": \"rembg\", \"u\": \"https://github.com/danielgatis/rembg\", \"d\": \"Remove image backgrounds locally, free, no API limits. Also a CLI.\"}, {\"c\": \"Media AI\", \"n\": \"Real-ESRGAN\", \"u\": \"https://github.com/xinntao/Real-ESRGAN\", \"d\": \"Free upscaling and face restoration for images and video.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Leaked System Prompts\", \"u\": \"https://github.com/asgeirtj/system_prompts_leaks\", \"d\": \"Actual system prompts behind ChatGPT, Claude, Cursor, v0 and friends. Best prompt-engineering study material.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Fabric\", \"u\": \"https://github.com/danielmiessler/fabric\", \"d\": \"Daniel Miessler's library of 200+ battle-tested prompt patterns, usable as a CLI.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Prompt Engineering Guide\", \"u\": \"https://github.com/dair-ai/Prompt-Engineering-Guide\", \"d\": \"DAIR.AI's comprehensive, free course on prompting techniques. Start here for the fundamentals.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Awesome ChatGPT Prompts\", \"u\": \"https://github.com/f/awesome-chatgpt-prompts\", \"d\": \"The famous prompt collection that kick-started the whole genre. 100k+ stars.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"LLM Course\", \"u\": \"https://github.com/mlabonne/llm-course\", \"d\": \"Maxime Labonne's roadmap + Colab notebooks from theory to fine-tuning. Free and world-class.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"LLMs From Scratch\", \"u\": \"https://github.com/rasbt/LLMs-from-scratch\", \"d\": \"Build a GPT from zero in PyTorch, step by step, with the book's code.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"nanoGPT\", \"u\": \"https://github.com/karpathy/nanoGPT\", \"d\": \"Karpathy's 300-line GPT. The single best file to read to understand transformers.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"AI for Beginners\", \"u\": \"https://github.com/microsoft/AI-For-Beginners\", \"d\": \"Microsoft's 12-week free curriculum covering neural nets, NLP, CV and more.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Generative AI for Beginners\", \"u\": \"https://github.com/microsoft/generative-ai-for-beginners\", \"d\": \"21 free lessons on building generative AI apps. Comes with runnable code.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Anthropic Cookbook\", \"u\": \"https://github.com/anthropics/anthropic-cookbook\", \"d\": \"Official recipes for tool use, RAG, vision and agent design patterns.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"OpenAI Cookbook\", \"u\": \"https://github.com/openai/openai-cookbook\", \"d\": \"Production-grade examples for embeddings, function calling, evals and structured output.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Hugging Face Agents Course\", \"u\": \"https://github.com/huggingface/agents-course\", \"d\": \"Free certified course on building AI agents with smolagents, LlamaIndex and LangGraph.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Made With ML\", \"u\": \"https://github.com/GokuMohandas/Made-With-ML\", \"d\": \"End-to-end MLOps course: data, training, serving, monitoring. Extremely practical.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Designing ML Systems\", \"u\": \"https://github.com/chiphuyen/machine-learning-systems-design\", \"d\": \"Chip Huyen's free guide to ML system design interviews and architecture.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Applied ML\", \"u\": \"https://github.com/eugeneyan/applied-ml\", \"d\": \"Case studies of how real companies put ML into production. Great for credibility fast.\"}, {\"c\": \"Prompts & Learning\", \"n\": \"Awesome LLM\", \"u\": \"https://github.com/Hannibal046/Awesome-LLM\", \"d\": \"Curated map of every important LLM paper, framework and tool.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Supabase\", \"u\": \"https://github.com/supabase/supabase\", \"d\": \"Open-source Firebase alternative: Postgres, auth, storage, edge functions. Self-host free.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Appwrite\", \"u\": \"https://github.com/appwrite/appwrite\", \"d\": \"All-in-one backend (auth, DB, storage, functions) with a generous free cloud tier.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Cal.com\", \"u\": \"https://github.com/calcom/cal.com\", \"d\": \"Open-source Calendly. Free scheduling plus a paid-tier SaaS you could resell.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Twenty\", \"u\": \"https://github.com/twentyhq/twenty\", \"d\": \"Modern open-source CRM (Salesforce alternative). Self-host free.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Hoppscotch\", \"u\": \"https://github.com/hoppscotch/hoppscotch\", \"d\": \"Free Postman alternative that runs in a browser tab.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Stirling PDF\", \"u\": \"https://github.com/Stirling-Tools/Stirling-PDF\", \"d\": \"50+ PDF tools (merge, OCR, sign, compress) fully local. Kills a paid subscription instantly.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Immich\", \"u\": \"https://github.com/immich-app/immich\", \"d\": \"Google Photos replacement with AI search and face recognition, self-hosted.\"}, {\"c\": \"Self-Hosted\", \"n\": \"IT-Tools\", \"u\": \"https://github.com/CorentinTh/it-tools\", \"d\": \"80+ hand-crafted developer utilities (hashes, JWT, cron, converters) in one page.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Umami\", \"u\": \"https://github.com/umami-software/umami\", \"d\": \"Privacy-first Google Analytics alternative. Free and cookieless.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Plausible\", \"u\": \"https://github.com/plausible/analytics\", \"d\": \"Lightweight open-source web analytics. Self-host or use their cheap CE tier.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Listmonk\", \"u\": \"https://github.com/knadh/listmonk\", \"d\": \"Self-hosted newsletter + mailing list manager. Run a paid newsletter for $0.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Ghost\", \"u\": \"https://github.com/TryGhost/Ghost\", \"d\": \"Professional publishing platform with memberships and paid subscriptions built in.\"}, {\"c\": \"Self-Hosted\", \"n\": \"Postiz\", \"u\": \"https://github.com/gitroomhq/postiz-app\", \"d\": \"Open-source social media scheduler — queue your AI tips to X, LinkedIn and Telegram at once.\"}, {\"c\": \"Free Infra\", \"n\": \"GitHub Actions\", \"u\": \"https://docs.github.com/en/actions\", \"d\": \"2,000 free compute minutes/month for automated scraping, posting and cron jobs. Free forever for public repos.\"}, {\"c\": \"Free Infra\", \"n\": \"Cloudflare Workers\", \"u\": \"https://workers.cloudflare.com\", \"d\": \"100,000 free requests/day serverless functions + KV storage. The best free bot hosting on the internet.\"}, {\"c\": \"Free Infra\", \"n\": \"Cloudflare Pages\", \"u\": \"https://pages.cloudflare.com\", \"d\": \"Free static hosting with unlimited bandwidth. Perfect for your Vault page.\"}, {\"c\": \"Free Infra\", \"n\": \"GitHub Pages\", \"u\": \"https://pages.github.com\", \"d\": \"Free static site hosting straight from a repo. Zero config, custom domain supported.\"}, {\"c\": \"Free Infra\", \"n\": \"Vercel\", \"u\": \"https://vercel.com\", \"d\": \"Free hobby tier for Next.js apps and serverless endpoints (non-commercial use).\"}, {\"c\": \"Free Infra\", \"n\": \"Hugging Face Spaces\", \"u\": \"https://huggingface.co/spaces\", \"d\": \"Free hosting for Gradio/Streamlit AI demos, including free CPU and some GPU time.\"}, {\"c\": \"Free Infra\", \"n\": \"Google Colab\", \"u\": \"https://colab.research.google.com\", \"d\": \"Free GPU notebooks. Run fine-tuning and batch AI jobs without owning hardware.\"}, {\"c\": \"Free Infra\", \"n\": \"Kaggle Notebooks\", \"u\": \"https://www.kaggle.com/code\", \"d\": \"Free 30 hours/week of GPU time (T4/P100) plus free datasets and competitions.\"}, {\"c\": \"Free Infra\", \"n\": \"Oracle Cloud Always Free\", \"u\": \"https://www.oracle.com/cloud/free/\", \"d\": \"Genuinely free-forever ARM VMs (up to 4 OCPU / 24GB RAM). The best free VPN/bot server.\"}, {\"c\": \"Free Infra\", \"n\": \"Uptime Kuma\", \"u\": \"https://github.com/louislam/uptime-kuma\", \"d\": \"Self-hosted uptime monitor so you know the second your bot or site dies.\"}, {\"c\": \"Free Infra\", \"n\": \"Dozzle\", \"u\": \"https://github.com/amir20/dozzle\", \"d\": \"Free real-time web log viewer for Docker — debug your self-hosted stack fast.\"}, {\"c\": \"Free Infra\", \"n\": \"Caddy\", \"u\": \"https://github.com/caddyserver/caddy\", \"d\": \"Automatic HTTPS with one line of config. Free TLS for every self-hosted app.\"}]</script>\n<script>\n(function () {\n  var q = document.getElementById('q');\n  var cards = Array.prototype.slice.call(document.querySelectorAll('.card'));\n  var sections = Array.prototype.slice.call(document.querySelectorAll('.section'));\n  var empty = document.getElementById('empty');\n\n  function run() {\n    var term = (q.value || '').trim().toLowerCase();\n    var shown = 0;\n    cards.forEach(function (c) {\n      var hit = !term || c.getAttribute('data-search').indexOf(term) !== -1;\n      c.style.display = hit ? '' : 'none';\n      if (hit) shown++;\n    });\n    sections.forEach(function (s) {\n      var any = s.querySelectorAll('.card:not([style*=\"none\"])').length > 0;\n      s.style.display = any ? '' : 'none';\n    });\n    empty.style.display = shown ? 'none' : 'block';\n  }\n  q.addEventListener('input', run);\n  q.addEventListener('keydown', function (e) { if (e.key === 'Escape') { q.value = ''; run(); } });\n  document.addEventListener('keydown', function (e) {\n    if ((e.key === '/' || (e.key === 'k' && (e.metaKey || e.ctrlKey))) && e.target !== q) {\n      e.preventDefault(); q.focus(); q.select();\n    }\n  });\n})();\n</script>\n</body>\n</html>\n";

/* ---------------------------------------------------------------- helpers */

function isNumericId(value) {
  return /^-?\d{5,}$/.test(String(value || "").trim());
}

function channelHandle(env) {
  const raw = String(env.TARGET_CHANNEL_USERNAME || "").trim().replace(/^@/, "");
  return raw;
}

function channelUrl(env) {
  const handle = channelHandle(env);
  return handle ? `https://t.me/${handle}` : "";
}

/** Every static misconfiguration we can detect without calling Telegram. */
function configIssues(env) {
  const issues = [];
  const token = String(env.BOT_TOKEN || "").trim();
  if (!token) {
    issues.push("BOT_TOKEN is missing (add it as a Secret)");
  } else if (!/^\d{6,}:[A-Za-z0-9_-]{20,}$/.test(token)) {
    issues.push("BOT_TOKEN does not look like a BotFather token (expected 123456789:AAH...)");
  }

  if (!String(env.WEBHOOK_SECRET || "").trim()) {
    issues.push("WEBHOOK_SECRET is missing (any random string)");
  }

  const target = String(env.TARGET_CHANNEL_ID || env.TARGET_CHANNEL_USERNAME || "").trim();
  if (!target) {
    issues.push("TARGET_CHANNEL_ID is missing (numeric -100... id or @username)");
  }

  const handle = channelHandle(env);
  if (handle && /YourAIChannel/i.test(handle)) {
    issues.push("TARGET_CHANNEL_USERNAME still holds the example value");
  }

  const required = String(env.REQUIRED_INVITES ?? "").trim();
  if (required && !/^\d+$/.test(required)) {
    issues.push("REQUIRED_INVITES must be a whole number");
  }

  if (!env.REFERRAL_KV) {
    issues.push("KV binding REFERRAL_KV is missing (Settings -> Bindings)");
  }

  return issues;
}

function escapeHtml(str = "") {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function tgApi(botToken, method, body) {
  let resp;
  try {
    resp = await fetch(`https://api.telegram.org/bot${botToken}/${method}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch (err) {
    // A DNS/TLS/network failure must look like a normal API failure, otherwise
    // the whole command dies before the user gets any reply.
    // Never include err.message: it contains the bot-token URL.
    return { ok: false, description: `network error calling ${method}` };
  }
  try {
    return await resp.json();
  } catch {
    return { ok: false, description: `HTTP ${resp.status}` };
  }
}

/**
 * Resolves the channel to a numeric id.
 * Accepts: -1001234567890 | @publicusername | publicusername | https://t.me/publicusername
 * The Bot API accepts @username for public channels, but chat_member events only
 * carry numeric ids — so we resolve once and cache it in KV.
 */
async function resolveChannelId(env) {
  const raw = String(env.TARGET_CHANNEL_ID || env.TARGET_CHANNEL_USERNAME || "").trim();
  if (!raw) throw new Error("TARGET_CHANNEL_ID / TARGET_CHANNEL_USERNAME is not set");

  if (isNumericId(raw)) return raw; // already numeric, nothing to look up

  const cached = await env.REFERRAL_KV?.get("resolved:channel_id");
  if (cached) return cached;

  let want = raw;
  const m = raw.match(/(?:t\.me|telegram\.me|telegram\.dog)\/([A-Za-z][A-Za-z0-9_]{3,})/);
  if (m) want = "@" + m[1];
  else if (!want.startsWith("@")) want = "@" + want;

  const res = await tgApi(env.BOT_TOKEN, "getChat", { chat_id: want });
  if (!res.ok || !res.result?.id) {
    throw new Error(
      `Could not resolve channel ${want}: ${res.description || "unknown error"}. ` +
        "Check the username is public and that the bot was added to the channel."
    );
  }
  const id = String(res.result.id);
  await env.REFERRAL_KV?.put("resolved:channel_id", id);
  return id;
}

/** Vault link used in messages: explicit env value, else this worker's own /vault page. */
function vaultUrlFor(env, origin, strict = true) {
  const explicit = String(env.VAULT_REWARD_URL || "").trim();
  if (explicit && !/(example\.com|your-username|your-github-username)/i.test(explicit)) {
    return explicit;
  }
  if (strict && explicit && /(example\.com|your-username|your-github-username)/i.test(explicit)) {
    // A placeholder URL would send users nowhere useful; fall back to the built-in page.
    return `${origin}/vault`;
  }
  return `${origin}/vault`;
}

/* ------------------------------------------------------------- status page */

function statusPage(env, origin) {
  const issues = configIssues(env);
  const rows = issues.length
    ? issues.map((i) => `<li style="color:#ff8b7a">${escapeHtml(i)}</li>`).join("")
    : `<li style="color:#4ade9b">All required settings present</li>`;
  return `<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>AI Radar Bot — Status</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
 body{margin:0;background:#07090f;color:#e8edf7;font-family:ui-sans-serif,system-ui,sans-serif;
      display:grid;place-items:center;min-height:100vh;padding:24px}
 .card{max-width:620px;width:100%;background:#101623;border:1px solid #1e2738;border-radius:16px;padding:26px 28px}
 h1{margin:0 0 4px;font-size:1.25rem} p{color:#8b98ad;margin:0 0 18px;font-size:14px}
 code{background:#0b1220;border:1px solid #1e2738;border-radius:6px;padding:2px 6px;font-size:12.5px}
 ul{padding-left:20px;margin:0 0 18px;font-size:13.5px;line-height:1.8}
 a{color:#7cc4ff;text-decoration:none} a:hover{text-decoration:underline}
 .ok{color:#4ade9b;font-weight:700}
</style></head><body>
 <div class="card">
  <h1>🚀 AI Radar Referral Bot</h1>
  <p>Engine 2 is deployed and reachable at <code>${escapeHtml(origin)}</code><br>
     build <b>${BUILD}</b> · routes: ${ROUTES.map((r) => `<code>${escapeHtml(r)}</code>`).join(" ")}</p>
  <ul>${rows}</ul>
  <p>
    <a href="/vault">📂 Open the Vault page</a> ·
    <a href="/health">🩺 /health JSON</a> ·
    <a href="/selftest?key=WEBHOOK_SECRET&chat=YOUR_USER_ID">🧪 /selftest</a> ·
    <a href="${escapeHtml(channelUrl(env) || "#")}">📢 Channel</a>
  </p>
  <p style="margin-top:16px">${issues.length ? "⚠️ Finish the settings above, then compare with <code>/health</code>." : '<span class="ok">Ready.</span> Register the webhook once: <code>/setup-webhook?key=YOUR_WEBHOOK_SECRET</code>'}</p>
 </div>
</body></html>`;
}


/* ----------------------------------------------------------------- cron dispatch
 * GitHub's own `schedule:` trigger has never fired for this repo, and even when
 * it works it drifts 5-20 minutes. This Worker's cron trigger fires on time, so
 * it dispatches the workflow itself:
 *
 *   Cloudflare cron  ->  POST /repos/{repo}/actions/workflows/{file}/dispatches
 *                    ->  GitHub runs auto_radar.yml immediately
 *
 * Needs: var GITHUB_DISPATCH_REPO ("owner/repo"), optional GITHUB_WORKFLOW_FILE
 * (default auto_radar.yml), optional GITHUB_REF (default main), and secret
 * GITHUB_DISPATCH_TOKEN (fine-grained PAT, Actions: write).
 * ---------------------------------------------------------------- */

function cronConfig(env) {
  return {
    repo: String(env.GITHUB_DISPATCH_REPO || "").trim(),
    workflow: String(env.GITHUB_WORKFLOW_FILE || "auto_radar.yml").trim(),
    ref: String(env.GITHUB_REF || "main").trim(),
    token: String(env.GITHUB_DISPATCH_TOKEN || "").trim(),
  };
}

function cronIssues(env) {
  const c = cronConfig(env);
  const issues = [];
  if (!c.repo || !/^[\w.-]+\/[\w.-]+$/.test(c.repo)) issues.push('GITHUB_DISPATCH_REPO must look like "owner/repo"');
  if (!c.token) issues.push("GITHUB_DISPATCH_TOKEN secret is missing (needs Actions: write)");
  if (!c.workflow.endsWith(".yml") && !c.workflow.endsWith(".yaml")) issues.push("GITHUB_WORKFLOW_FILE should end in .yml");
  return issues;
}

async function dispatchWorkflow(env, note = "", mode = "auto") {
  const c = cronConfig(env);
  const issues = cronIssues(env);
  if (issues.length) return { ok: false, error: issues.join("; ") };

  const res = await fetch(
    `https://api.github.com/repos/${c.repo}/actions/workflows/${encodeURIComponent(c.workflow)}/dispatches`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${c.token}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "airadar-cron",
        "Content-Type": "application/json",
      },
      // `inputs` only when needed: a workflow without declared inputs rejects
      // any payload containing them (HTTP 422).
      body: JSON.stringify(mode === "digest" ? { ref: c.ref, inputs: { mode: "digest" } } : { ref: c.ref }),
    },
  );

  if (res.status === 204) return { ok: true, status: 204, repo: c.repo, workflow: c.workflow, ref: c.ref, mode, note };
  let detail = "";
  try { detail = (await res.text()).slice(0, 300); } catch (e) { detail = ""; }
  return { ok: false, status: res.status, error: dispatchHint(res.status, detail), detail };
}

function dispatchHint(status, detail) {
  if (status === 401) return "PAT rejected — regenerate it (expired or wrong token)";
  if (status === 403) return "PAT lacks permission — fine-grained token needs Actions: write on this repo";
  if (status === 404) return "repo/workflow not found, or the token cannot see it (private repo needs repo access)";
  if (status === 422) return "ref not found — check GITHUB_REF matches your default branch";
  return `HTTP ${status} ${detail}`.trim();
}

/* ------------------------------------------------------------------ worker */

export default {
  /* Cloudflare Cron Trigger entry point — see [triggers] in wrangler.toml */
  async scheduled(event, env, ctx) {
    if (env.AIRADAR_CRON_ENABLED === "false") {
      console.log("[cron] disabled by AIRADAR_CRON_ENABLED=false");
      return;
    }
    // the Sunday-digest cron needs inputs.mode=digest; workflow_dispatch carries
    // no `github.event.schedule`, so the workflow cannot tell on its own
    const digestCron = String(env.GITHUB_DIGEST_CRON || "23 17 * * 0").trim();
    const isDigest = String(event.cron || "").trim() === digestCron;
    const out = await dispatchWorkflow(env, `cron ${event.cron || "?"}`, isDigest ? "digest" : "auto");
    if (out.ok) console.log(`[cron] dispatched ${out.repo}/${out.workflow}@${out.ref} (${event.cron})`);
    else console.error(`[cron] dispatch failed: ${out.error}`);
  },

  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";

    /* ---- public Vault page (no secrets, safe to share) ------------------ */
    if (path === "/vault" || path === "/vault/index.html") {
      const html = VAULT_HTML
        .split("__CHANNEL_URL__").join(channelUrl(env) || "https://t.me")
        .split("__CHANNEL_HANDLE__").join(channelHandle(env) ? "@" + channelHandle(env) : "our channel");
      return new Response(html, {
        headers: {
          "Content-Type": "text/html; charset=utf-8",
          "Cache-Control": "public, max-age=300",
        },
      });
    }

    /* ---- which build is actually live? --------------------------------- */
    if (path === "/version") {
      return new Response(JSON.stringify({ build: BUILD, routes: ROUTES }, null, 2), {
        headers: { "Content-Type": "application/json" },
      });
    }

    /* ---- is the cron dispatcher wired up? (fires nothing) -------------- */
    if (path === "/cron-selftest") {
      const issues = cronIssues(env);
      const c = cronConfig(env);
      return new Response(JSON.stringify({
        ok: issues.length === 0,
        build: BUILD,
        repo: c.repo || "(missing)",
        workflow: c.workflow,
        ref: c.ref,
        token: c.token ? "set" : "missing",
        issues,
        fires: env.AIRADAR_CRON_ENABLED === "false" ? "DISABLED by AIRADAR_CRON_ENABLED=false" : "enabled",
        note: "This endpoint never dispatches. Use POST /cron-run (with ?key=WEBHOOK_SECRET) to test a real dispatch.",
      }, null, 2), { headers: { "Content-Type": "application/json" } });
    }

    /* ---- fire the workflow once, by hand (auth required) --------------- */
    if (path === "/cron-run") {
      if (url.searchParams.get("key") !== env.WEBHOOK_SECRET) {
        return new Response(JSON.stringify({ ok: false, error: "unauthorized" }), {
          status: 401, headers: { "Content-Type": "application/json" },
        });
      }
      const out = await dispatchWorkflow(env, "manual");
      return new Response(JSON.stringify(out, null, 2), {
        status: out.ok ? 200 : 502, headers: { "Content-Type": "application/json" },
      });
    }

    /* ---- config health audit ------------------------------------------- */
    if (path === "/health") {
      const issues = configIssues(env);
      const report = {
        ok: issues.length === 0,
        build: BUILD,
        routes: ROUTES,
        issues,
        settings: {
          target_channel_id: env.TARGET_CHANNEL_ID ? "set" : "missing",
          target_channel_username: channelHandle(env) ? "@" + channelHandle(env) : "missing",
          required_invites: String(env.REQUIRED_INVITES || "3 (default)"),
          vault_reward_url: vaultUrlFor(env, url.origin, false),
          note: String(env.VAULT_REWARD_URL || "").match(/example\.com|your-username|your-github-username/i)
            ? "VAULT_REWARD_URL looks like a placeholder — messages will use the built-in /vault page instead"
            : undefined,
          deployed_at_hint: "if 'build' is missing from this response, an OLD worker.js is live",
          kv_binding: env.REFERRAL_KV ? "bound" : "missing",
          bot_token: String(env.BOT_TOKEN || "") ? "set" : "missing",
          cron_dispatch: cronIssues(env).length === 0 ? "ready" : cronIssues(env).join("; "),
          webhook_secret: env.WEBHOOK_SECRET ? "set" : "missing",
        },
      };
      if (env.REFERRAL_KV && issues.length === 0) {
        try {
          report.settings.resolved_channel_id = await resolveChannelId(env);
        } catch (err) {
          report.ok = false;
          report.issues = [...issues, err.message];
        }
      }
      return new Response(JSON.stringify(report, null, 2), {
        status: report.ok ? 200 : 503,
        headers: { "Content-Type": "application/json" },
      });
    }

    /* ---- self-test: exercise the exact /start path, step by step -------- */
    if (path === "/selftest") {
      if (!env.WEBHOOK_SECRET || url.searchParams.get("key") !== env.WEBHOOK_SECRET) {
        return new Response("Unauthorized — pass ?key=YOUR_WEBHOOK_SECRET", { status: 401 });
      }
      const chat = (url.searchParams.get("chat") || "").trim();
      const steps = [];

      let channelId = null;
      try {
        channelId = await resolveChannelId(env);
        steps.push({ step: "resolve channel", ok: true, channel_id: channelId });
      } catch (err) {
        steps.push({ step: "resolve channel", ok: false, error: err.message });
      }

      if (channelId) {
        const inv = await tgApi(env.BOT_TOKEN, "createChatInviteLink", {
          chat_id: channelId,
          name: `selftest_${Date.now()}`,
        });
        steps.push({
          step: "createChatInviteLink (the /start step that usually fails)",
          ok: Boolean(inv.ok),
          description: inv.description,
          link_created: inv.result?.invite_link || null,
        });
        if (inv.ok && inv.result?.invite_link) {
          const del = await tgApi(env.BOT_TOKEN, "revokeChatInviteLink", {
            chat_id: channelId,
            invite_link: inv.result.invite_link,
          });
          steps.push({ step: "revoked the test link (keeps channel tidy)", ok: Boolean(del.ok), description: del.description });
        }
      }

      try {
        await env.REFERRAL_KV.put("selftest", "1");
        const v = await env.REFERRAL_KV.get("selftest");
        steps.push({ step: "KV write + read", ok: v === "1" });
      } catch (err) {
        steps.push({ step: "KV write + read", ok: false, error: err.message });
      }

      if (chat) {
        const dm = await tgApi(env.BOT_TOKEN, "sendMessage", {
          chat_id: chat,
          text: "✅ selftest: the exact /start code path can message you. Nothing is blocked.",
        });
        steps.push({ step: "sendMessage to your chat", ok: Boolean(dm.ok), description: dm.description });
      } else {
        steps.push({ step: "sendMessage to your chat", ok: null, note: "add &chat=YOUR_USER_ID (e.g. 7641647208) to test this" });
      }

      const failed = steps.filter((s) => s.ok === false);
      return new Response(
        JSON.stringify({ ok: failed.length === 0, verdict: failed.length ? failed[0] : "all steps passed", steps }, null, 2),
        { status: failed.length ? 500 : 200, headers: { "Content-Type": "application/json" } }
      );
    }

    /* ---- one-click webhook registration -------------------------------- */
    if (path === "/setup-webhook") {
      if (!env.WEBHOOK_SECRET || url.searchParams.get("key") !== env.WEBHOOK_SECRET) {
        return new Response(
          "Unauthorized — open /setup-webhook?key=YOUR_WEBHOOK_SECRET using the WEBHOOK_SECRET you set in the Worker.",
          { status: 401 }
        );
      }

      const issues = configIssues(env);
      if (issues.length) {
        return new Response(
          JSON.stringify({ ok: false, error: "Fix these settings first", issues }, null, 2),
          { status: 400, headers: { "Content-Type": "application/json" } }
        );
      }

      let channelCheck;
      try {
        channelCheck = { ok: true, numeric_id: await resolveChannelId(env) };
      } catch (err) {
        channelCheck = { ok: false, error: err.message };
      }

      const webhookUrl = `${url.origin}/webhook`;
      const res = await tgApi(env.BOT_TOKEN, "setWebhook", {
        url: webhookUrl,
        secret_token: env.WEBHOOK_SECRET,
        allowed_updates: ["message", "chat_member"],
        drop_pending_updates: true,
      });

      return new Response(
        JSON.stringify(
          {
            ok: Boolean(res.ok) && channelCheck.ok,
            webhookUrl,
            channel: channelCheck,
            vault_url: vaultUrlFor(env, url.origin, false),
            telegram_response: res,
          },
          null,
          2
        ),
        {
          status: res.ok && channelCheck.ok ? 200 : 400,
          headers: { "Content-Type": "application/json" },
        }
      );
    }

    /* ---- unknown path: say so instead of pretending --------------------- */
    if (!ROUTES.includes(path) ) {
      return new Response(
        JSON.stringify({
          build: BUILD,
          error: `unknown route ${path}`,
          routes: ROUTES,
          hint: "If you expected /selftest or /version here, the DEPLOYED worker.js is older than this build. Paste the new file and click Deploy.",
        }, null, 2),
        { status: 404, headers: { "Content-Type": "application/json" } }
      );
    }

    /* ---- webhook receiver ---------------------------------------------- */
    if (path !== "/webhook" || request.method !== "POST") {
      return new Response(statusPage(env, url.origin), {
        headers: { "Content-Type": "text/html; charset=utf-8" },
      });
    }

    const headerSecret = request.headers.get("X-Telegram-Bot-Api-Secret-Token");
    if (env.WEBHOOK_SECRET && headerSecret !== env.WEBHOOK_SECRET) {
      return new Response("Forbidden", { status: 403 });
    }

    const issues = configIssues(env);
    if (issues.length) {
      return new Response(`Config error: ${issues.join("; ")}`, { status: 500 });
    }

    let update;
    try {
      update = await request.json();
    } catch {
      return new Response("invalid JSON", { status: 400 });
    }
    // JSON.parse("null") / "5" / "\"str\"" all succeed but are not updates.
    if (!update || typeof update !== "object" || Array.isArray(update)) {
      return new Response("ignored: not an update object", { status: 200 });
    }

    try {
      return await handleUpdate(update, env, url);
    } catch (err) {
      // Log it, but answer 200. A 5xx makes Telegram re-deliver the same
      // update, so one blocked user / one 429 becomes an endless retry storm.
      console.error("update handler failed:", err && err.stack ? err.stack : err);
      // Do NOT echo err.message: a failed fetch puts the bot-token URL in it.
      return new Response("ok: error logged", { status: 200 });
    }
  },
};

/* --------------------------------------------------------- update handling */
async function handleUpdate(update, env, url) {
    const needed = parseInt(env.REQUIRED_INVITES || "3", 10);
    const vaultTitle = env.VAULT_REWARD_TITLE || "The Ultimate Free AI Vault";
    const vaultUrl = vaultUrlFor(env, url.origin);
    const handle = channelHandle(env);

    async function reply(chatId, payload) {
      const res = await tgApi(env.BOT_TOKEN, "sendMessage", { chat_id: chatId, ...payload });
      if (!res.ok) {
        // Loud on purpose: a silent failure is why /start can appear to do nothing.
        // Throwing here makes Telegram show the reason in getWebhookInfo.last_error_message.
        throw new Error(`sendMessage failed for ${chatId}: ${res.description || "unknown"} (${res.error_code || "?"})`);
      }
      return res;
    }

    /* =====================================================================
       A. /start, /stats, /leaderboard
       ===================================================================== */
    if (update.message && update.message.text) {
      const msg = update.message;
      const text = msg.text.trim();
      const user = msg.from;
      if (!user || user.is_bot) return new Response("ok");
      if (msg.chat?.type !== "private") return new Response("ok");

      const userKey = `user:${user.id}`;
      let userData = await env.REFERRAL_KV.get(userKey, { type: "json" });
      if (!userData) {
        userData = {
          user_id: user.id,
          first_name: user.first_name || "Builder",
          username: user.username || "",
          invite_link: "",
          invites_count: 0,
          vault_unlocked: false,
        };
      }
      // A legacy/garbage KV value (string, number, array) would make the next
      // property assignment throw and 500 every command this user ever sends.
      if (typeof userData !== "object" || Array.isArray(userData) || userData === null) {
        userData = {
          user_id: user.id,
          first_name: user.first_name || "Builder",
          username: user.username || "",
          invite_link: "",
          invites_count: 0,
          vault_unlocked: false,
        };
      } else {
        userData.first_name = user.first_name || userData.first_name;
        userData.username = user.username || userData.username;
      }

      if (text.startsWith("/start")) {
        const targetChannelId = await resolveChannelId(env);

        if (!userData.invite_link) {
          const linkRes = await tgApi(env.BOT_TOKEN, "createChatInviteLink", {
            chat_id: targetChannelId,
            name: `ref_${user.id}`,
            creates_join_request: false,
          });
          if (linkRes.ok && linkRes.result?.invite_link) {
            userData.invite_link = linkRes.result.invite_link;
            await env.REFERRAL_KV.put(`link:${userData.invite_link}`, String(user.id));
          }
        }
        await env.REFERRAL_KV.put(userKey, JSON.stringify(userData));

        const count = userData.invites_count;
        const bar = "🟩".repeat(Math.min(count, needed)) + "⬜".repeat(Math.max(needed - count, 0));
        const linkDisplay =
          userData.invite_link || "⚠️ Could not create a link — make the bot a channel admin.";

        const keyboard = [];
        if (count >= needed) {
          keyboard.push([{ text: "🔓 OPEN YOUR UNLOCKED AI VAULT", url: vaultUrl }]);
        }
        if (userData.invite_link) {
          const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(
            userData.invite_link
          )}&text=${encodeURIComponent(
            "Daily free AI GitHub repos, local LLM tools & free API drops 🔥"
          )}`;
          keyboard.push([{ text: "🚀 Share Link With Friends (1-Tap)", url: shareUrl }]);
        }
        if (handle) {
          keyboard.push([{ text: "📢 Open Main AI Channel", url: `https://t.me/${handle}` }]);
        } else {
          keyboard.push([{ text: "📂 Open the Free AI Vault", url: vaultUrl }]);
        }

        await reply(msg.chat.id, {
          parse_mode: "HTML",
          disable_web_page_preview: true,
          text:
            `👋 <b>Welcome, ${escapeHtml(userData.first_name)}!</b>\n\n` +
            `Want instant access to <b>${escapeHtml(vaultTitle)}</b>?\n` +
            `<i>(curated free AI repos, free LLM API tiers, local AI tools &amp; prompt libraries)</i>\n\n` +
            `🎯 <b>Your Mission:</b> Invite <b>${needed} friends</b> using your personal link:\n` +
            `<code>${escapeHtml(linkDisplay)}</code>\n\n` +
            `📊 <b>Progress:</b> ${bar} (<b>${count}/${needed}</b> joined)\n\n` +
            `Commands: /stats | /leaderboard`,
          reply_markup: { inline_keyboard: keyboard },
        });
      } else if (text.startsWith("/stats")) {
        const count = userData.invites_count;
        const statusLine =
          count >= needed
            ? `✅ <b>UNLOCKED!</b> <a href="${escapeHtml(vaultUrl)}">Open ${escapeHtml(vaultTitle)}</a>`
            : `🔒 Invite <b>${needed - count}</b> more friend(s) to unlock the Vault!`;

        await reply(msg.chat.id, {
          parse_mode: "HTML",
          disable_web_page_preview: true,
          text:
            `📊 <b>Your Referral Stats</b>\n\n` +
            `• Verified invites: <b>${count}</b>\n` +
            `• Your link: <code>${escapeHtml(userData.invite_link || "Send /start first")}</code>\n\n` +
            statusLine,
        });
      } else if (text.startsWith("/leaderboard")) {
        const board = (await env.REFERRAL_KV.get("leaderboard", { type: "json" })) || [];
        if (!board.length) {
          await reply(msg.chat.id, {
            text: "🏆 No referrals yet — send /start and take the #1 spot!",
          });
        } else {
          const medals = ["🥇", "🥈", "🥉"];
          const lines = board.slice(0, 10).map((r, i) => {
            const badge = medals[i] || `<b>#${i + 1}</b>`;
            return `${badge} ${escapeHtml(r.name)} — <b>${r.count}</b> invites`;
          });
          await reply(msg.chat.id, {
            parse_mode: "HTML",
            text: `🏆 <b>Top Community Builders</b>\n\n` + lines.join("\n"),
          });
        }
      } else if (text.startsWith("/id")) {
        await reply(msg.chat.id, {
          text: `Your user id: ${user.id}\nChannel: ${channelUrl(env) || "(no username)"}`,
        });
      }
      return new Response("ok");
    }

    /* =====================================================================
       B. channel join tracking
       ===================================================================== */
    if (update.chat_member) {
      const ev = update.chat_member;
      const targetChannelId = await resolveChannelId(env);
      if (String(ev.chat?.id) !== String(targetChannelId)) return new Response("ok");

      const oldStatus = ev.old_chat_member?.status;
      const newStatus = ev.new_chat_member?.status;
      const joinedUser = ev.new_chat_member?.user;
      const usedLink = ev.invite_link?.invite_link;

      const joined =
        ["left", "kicked"].includes(oldStatus) &&
        ["member", "administrator"].includes(newStatus) &&
        joinedUser &&
        !joinedUser.is_bot &&
        usedLink;

      if (!joined) return new Response("ok");

      const referrerId = await env.REFERRAL_KV.get(`link:${usedLink}`);
      if (!referrerId || String(referrerId) === String(joinedUser.id)) return new Response("ok");

      // Anti-cheat: each invited account counts at most once, ever
      const joinKey = `joined:${joinedUser.id}`;
      if (await env.REFERRAL_KV.get(joinKey)) return new Response("ok");
      await env.REFERRAL_KV.put(joinKey, String(referrerId));

      const refUserKey = `user:${referrerId}`;
      const refData = await env.REFERRAL_KV.get(refUserKey, { type: "json" });
      if (!refData) return new Response("ok");

      refData.invites_count = (refData.invites_count || 0) + 1;

      let board = (await env.REFERRAL_KV.get("leaderboard", { type: "json" })) || [];
      board = board.filter((x) => String(x.user_id) !== String(referrerId));
      board.push({
        user_id: referrerId,
        name: refData.first_name || refData.username || "Builder",
        count: refData.invites_count,
      });
      board.sort((a, b) => b.count - a.count);
      await env.REFERRAL_KV.put("leaderboard", JSON.stringify(board.slice(0, 25)));

      if (refData.invites_count >= needed && !refData.vault_unlocked) {
        refData.vault_unlocked = true;
        await env.REFERRAL_KV.put(refUserKey, JSON.stringify(refData));
        await reply(referrerId, {
          parse_mode: "HTML",
          text:
            `🎉 <b>BOOM! Goal reached (${refData.invites_count}/${needed} invites)!</b>\n\n` +
            `You unlocked <b>${escapeHtml(vaultTitle)}</b>:\n` +
            `👉 <a href="${escapeHtml(vaultUrl)}">Open your AI Vault now</a>`,
        });
      } else {
        await env.REFERRAL_KV.put(refUserKey, JSON.stringify(refData));
        const left = Math.max(needed - refData.invites_count, 0);
        await reply(referrerId, {
          parse_mode: "HTML",
          text: `🙌 Someone just joined via your link! Progress: <b>${refData.invites_count}/${needed}</b> (${left} left to unlock the Vault).`,
        });
      }
      return new Response("ok");
    }

    return new Response("ok");
}
