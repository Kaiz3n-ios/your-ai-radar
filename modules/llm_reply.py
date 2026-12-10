"""Parsing of LLM replies — stdlib only, no third-party imports.

Extracted from cloud_runner.py so it can be tested on any machine, including one
where httpx/bs4 are not installed (e.g. a fresh antiX box before setup_antix.sh).
"""
from __future__ import annotations

import json
import re

QUOTES = chr(34) + chr(39)

# Words the prompt bans. If one survives, we keep the line but log it.
JARGON = (
    "inference", "transformer", "gradient", "embedding", "quantized", "fine-tune",
    "finetune", "quantization", "orchestration", "agentic", "vectorstore",
)

MIN_SUMMARY_LEN = 20
MAX_SUMMARY_LEN = 200
MAX_WHO_FOR_LEN = 80


def clean_reply(value: str) -> str:
    """Strip markdown/quote wrapping a model adds even when told not to."""
    return str(value).strip().strip("`*_").strip(QUOTES).strip()


def parse_llm_reply(text: str) -> tuple[str, str]:
    """Pull {summary, who_for} out of a model reply. Tolerates fences and prose.

    Returns ("", "") when the reply is unusable, so callers fall back to the
    raw repo description instead of publishing an empty line.
    """
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        return "", ""
    try:
        data = json.loads(match.group(0))
    except Exception:
        return "", ""
    if not isinstance(data, dict):
        return "", ""

    summary = clean_reply(data.get("summary", ""))
    who_for = clean_reply(data.get("who_for", ""))

    if len(summary) < MIN_SUMMARY_LEN:  # too weak to be useful
        return "", ""
    return summary[:MAX_SUMMARY_LEN], who_for[:MAX_WHO_FOR_LEN]


def looks_jargony(summary: str) -> bool:
    low = (summary or "").lower()
    return any(word in low for word in JARGON)
