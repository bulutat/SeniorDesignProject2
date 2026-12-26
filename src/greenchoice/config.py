"""Proje yolları ve YAML yapılandırmasının tek giriş noktası."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
SAMPLE_DIR = DATA_DIR / "sample"
ANNOTATIONS_DIR = DATA_DIR / "annotations"
MODELS_DIR = ROOT / "models"


def db_path() -> Path:
    """SQLite veritabanı yolu. GREENCHOICE_DB ortam değişkeniyle değiştirilebilir."""
    env = os.environ.get("GREENCHOICE_DB")
    return Path(env) if env else PROCESSED_DIR / "greenchoice.db"


@lru_cache
def _load_yaml(name: str) -> dict[str, Any]:
    with open(CONFIG_DIR / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


def categories_config() -> dict[str, Any]:
    return _load_yaml("categories.yaml")


def aspects_config() -> dict[str, Any]:
    return _load_yaml("aspects.yaml")


@lru_cache
def aspects_v1_config() -> dict[str, Any]:
    return _load_yaml("aspects_v1.yaml")


def criteria_ids() -> list[str]:
    return list(categories_config()["criteria"].keys())


def category_config(category: str) -> dict[str, Any]:
    cats = categories_config()["categories"]
    if category not in cats:
        raise KeyError(f"Bilinmeyen kategori: {category!r}. Tanımlılar: {list(cats)}")
    return cats[category]


@dataclass(frozen=True)
class ChatSettings:
    """The chat assistant's settings (decision 25). Without a key, quick actions still work and free
    questions answer 503."""

    api_key: str | None
    model: str
    max_per_minute: int
    timeout_s: float


# Measured 19.12.2026 with the app's own question: the lite models answered right in 1-2 s, while
# gemini-3.8-flash took 60-70 s and other flash models timed out or were overloaded (decision 25).
DEFAULT_CHAT_MODEL = "gemini-3.5-flash-lite"


def _int_env(env: Mapping[str, str], name: str, default: int, low: int, high: int) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    if not raw.isdigit() or not low <= int(raw) <= high:
        raise ValueError(f"{name} {low}-{high} arası bir tam sayı olmalı; okunan {raw!r}")
    return int(raw)


def chat_settings(env: Mapping[str, str] | None = None) -> ChatSettings:
    """Read from the environment (uvicorn --env-file .env) or from a given mapping (eval-chat reads
    .env itself). Bad values stop the app at start."""
    env = os.environ if env is None else env
    key = env.get("GEMINI_API_KEY", "").strip() or None
    model = env.get("GEMINI_MODEL", "").strip() or DEFAULT_CHAT_MODEL
    if not re.fullmatch(r"[a-z0-9][a-z0-9.\-]{1,62}", model):  # becomes part of the request URL
        raise ValueError(f"GEMINI_MODEL geçerli bir model adı değil: {model!r}")
    return ChatSettings(api_key=key, model=model,
                        max_per_minute=_int_env(env, "GEMINI_MAX_PER_MINUTE", 10, 1, 120),
                        timeout_s=float(_int_env(env, "GEMINI_TIMEOUT_S", 20, 1, 120)))
