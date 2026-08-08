from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .utils import atomic_write_text, ensure_dir

APP_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = APP_ROOT / "data"
LOG_DIR = DATA_DIR / "logs"
OUTPUT_DIR = APP_ROOT / "output"
TEMPLATE_DIR = DATA_DIR / "templates"
CONFIG_PATH = DATA_DIR / "config.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "llm": {
        "enabled": False,
        "base_url": "https://api.openai.com/v1",
        "api_key": "",
        "model": "gpt-4.1-mini",
        "timeout_seconds": 120,
    },
    "narration": {
        "provider": "edge",
        "voice": "zh-CN-XiaoxiaoNeural",
        "rate": "+0%",
    },
    "output": {
        "open_after_generate": True,
    },
    "qa": {
        "render_preview": True,
        "engine": "auto",
        "timeout_seconds": 180,
    },
    "template": {
        "pptx_path": "",
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config() -> dict[str, Any]:
    ensure_dir(DATA_DIR)
    if not CONFIG_PATH.exists():
        return json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return _deep_merge(json.loads(json.dumps(DEFAULT_CONFIG)), loaded)
    except (json.JSONDecodeError, OSError):
        return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(config: dict[str, Any]) -> None:
    ensure_dir(DATA_DIR)
    merged = _deep_merge(json.loads(json.dumps(DEFAULT_CONFIG)), config)
    atomic_write_text(CONFIG_PATH, json.dumps(merged, ensure_ascii=False, indent=2))


def ensure_runtime_dirs() -> None:
    for path in (DATA_DIR, LOG_DIR, OUTPUT_DIR, TEMPLATE_DIR):
        ensure_dir(path)

