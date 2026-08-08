from __future__ import annotations

from typing import Any

THEMES: dict[str, dict[str, Any]] = {
    "light": {
        "label": "浅色办公",
        "bg": "#f5f6f8",
        "fg": "#1c1f24",
        "muted": "#6b7280",
        "accent": "#2563eb",
        "accent2": "#1d4ed8",
        "card": "#ffffff",
        "border": "#e3e6ea",
        "cover_bg": "#eef2ff",
    },
    "dark": {
        "label": "深色科技",
        "bg": "#101318",
        "fg": "#e8eaee",
        "muted": "#9aa3af",
        "accent": "#60a5fa",
        "accent2": "#3b82f6",
        "card": "#1a1e26",
        "border": "#2a303b",
        "cover_bg": "#0b1120",
    },
    "consulting": {
        "label": "咨询蓝",
        "bg": "#f2f5fa",
        "fg": "#10233f",
        "muted": "#5d6b82",
        "accent": "#0f5fa8",
        "accent2": "#0b4a86",
        "card": "#ffffff",
        "border": "#d8e1ee",
        "cover_bg": "#e9f0f9",
    },
    "finance": {
        "label": "金色指数",
        "bg": "#faf7f0",
        "fg": "#241f16",
        "muted": "#7d725e",
        "accent": "#b8872f",
        "accent2": "#8f671d",
        "card": "#fffdf8",
        "border": "#e9dfc9",
        "cover_bg": "#f3ead6",
    },
    "minimal": {
        "label": "极简黑白",
        "bg": "#ffffff",
        "fg": "#111111",
        "muted": "#666666",
        "accent": "#111111",
        "accent2": "#333333",
        "card": "#ffffff",
        "border": "#dddddd",
        "cover_bg": "#f4f4f4",
    },
    "vivid": {
        "label": "活力渐变",
        "bg": "#f6f7fb",
        "fg": "#1d2130",
        "muted": "#697089",
        "accent": "#e04f8a",
        "accent2": "#7a5ae0",
        "card": "#ffffff",
        "border": "#e4e6f0",
        "cover_bg": "#efe4fb",
    },
}


def theme_names() -> list[str]:
    return list(THEMES.keys())


def theme_label(key: str) -> str:
    return THEMES.get(key, THEMES["light"]).get("label", key)


def get_theme(key: str) -> dict[str, Any]:
    return THEMES.get(key, THEMES["light"])

