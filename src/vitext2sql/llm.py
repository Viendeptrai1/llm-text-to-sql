"""Thin client for an OpenAI-compatible chat endpoint (vLLM on Modal)."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from openai import OpenAI

from .data import ROOT

MODELS_YAML = ROOT / "configs" / "models.yaml"


def load_model_config(model: str, path: Path = MODELS_YAML) -> dict:
    """Model entry merged over `defaults` (request settings are merged key by key)."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if model not in cfg["models"]:
        raise KeyError(f"unknown model {model!r}; defined in {path.name}: {sorted(cfg['models'])}")
    defaults, entry = cfg.get("defaults", {}), cfg["models"][model]
    merged = {**defaults, **entry}
    merged["request"] = {**defaults.get("request", {}), **entry.get("request", {})}
    return merged


class LLM:
    def __init__(self, model: str, base_url: str | None = None, api_key: str | None = None):
        load_dotenv(ROOT / ".env")
        base_url = base_url or os.environ.get("LLM_BASE_URL")
        if not base_url:
            raise RuntimeError("No endpoint: pass --base-url or set LLM_BASE_URL in .env")
        self.model = model
        self.request = load_model_config(model)["request"]
        self.client = OpenAI(
            base_url=base_url.rstrip("/"),
            api_key=api_key or os.environ.get("LLM_API_KEY") or "EMPTY",
            max_retries=5,
            timeout=300,
        )

    def chat(self, messages: list[dict], **overrides) -> str:
        """Return the assistant's answer text (reasoning, if any, is not included)."""
        params = {**self.request, **overrides}
        resp = self.client.chat.completions.create(model=self.model, messages=messages, **params)
        return resp.choices[0].message.content or ""
