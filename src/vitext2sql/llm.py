"""Thin client for an OpenAI-compatible chat endpoint (vLLM on Modal)."""

from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv
from openai import OpenAI

from .data import ROOT

MODELS_YAML = ROOT / "notebooks/sft/configs" / "model_registry.yaml"


def load_model_config(model: str, path: Path = MODELS_YAML) -> dict:
    """Model entry merged over `defaults` (request settings are merged key by key)."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if model not in cfg["models"]:
        raise KeyError(f"unknown model {model!r}; defined in {path.name}: {sorted(cfg['models'])}")
    defaults, entry = cfg.get("defaults", {}), cfg["models"][model]
    merged = {**defaults, **entry}
    merged["request"] = {**defaults.get("request", {}), **entry.get("request", {})}
    return merged


def merge_system(messages: list[dict]) -> list[dict]:
    """For chat templates without a system role (Gemma 2): the system text goes in
    front of the first user message, so the model still sees the same words."""
    if not messages or messages[0]["role"] != "system":
        return messages
    system, rest = messages[0]["content"], [dict(m) for m in messages[1:]]
    for m in rest:
        if m["role"] == "user":
            m["content"] = f"{system}\n\n{m['content']}"
            break
    return rest


@dataclass(frozen=True)
class Reply:
    """One model call. Logged as is, so cost and truncation can be analysed later."""

    text: str
    prompt_tokens: int | None
    completion_tokens: int | None
    finish_reason: str | None  # "length" means the answer was cut off at max_tokens
    seconds: float  # wall clock, including time queued on the server

    def log(self) -> dict:
        d = asdict(self)
        d["raw"] = d.pop("text")
        return d


class LLM:
    def __init__(
        self,
        model: str,
        base_url: str | None = None,
        api_key: str | None = None,
        served_name: str | None = None,
    ):
        """served_name: what the endpoint calls the model, when it is not the YAML key
        (e.g. Ollama's "qwen2.5-coder:7b"). Request settings still come from `model`."""
        load_dotenv(ROOT / ".env")
        base_url = base_url or os.environ.get("LLM_BASE_URL")
        if not base_url:
            raise RuntimeError("No endpoint: pass --base-url or set LLM_BASE_URL in .env")
        self.model = model
        self.served_name = served_name or model
        cfg = load_model_config(model)
        self.request = cfg["request"]
        self.merge_system = cfg.get("merge_system", False)
        self.system_suffix = cfg.get("system_suffix", "")
        self.client = OpenAI(
            base_url=base_url.rstrip("/"),
            api_key=api_key or os.environ.get("LLM_API_KEY") or "EMPTY",
            max_retries=5,
            timeout=300,
        )

    def complete(self, messages: list[dict], **overrides) -> Reply:
        params = {**self.request, **overrides}
        if self.system_suffix and messages and messages[0]["role"] == "system":
            first = {**messages[0], "content": messages[0]["content"] + self.system_suffix}
            messages = [first, *messages[1:]]
        if self.merge_system:
            messages = merge_system(messages)
        start = time.monotonic()
        resp = self.client.chat.completions.create(
            model=self.served_name, messages=messages, **params
        )
        choice, usage = resp.choices[0], resp.usage
        return Reply(
            text=choice.message.content or "",
            prompt_tokens=usage.prompt_tokens if usage else None,
            completion_tokens=usage.completion_tokens if usage else None,
            finish_reason=choice.finish_reason,
            seconds=round(time.monotonic() - start, 3),
        )

    def chat(self, messages: list[dict], **overrides) -> str:
        """Return the assistant's answer text (reasoning, if any, is not included)."""
        return self.complete(messages, **overrides).text
