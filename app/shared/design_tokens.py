"""Tokens de color para PDF y pruebas de contraste (espejo de tokens.css Páramo)."""

from __future__ import annotations

LIGHT = {
    "bg": "#F3F6F4",
    "surface": "#FFFFFF",
    "surface-2": "#EBF0ED",
    "text": "#132420",
    "text-2": "#3F524C",
    "text-3": "#56685F",
    "accent": "#1F5A3D",
    "water": "#0E5A6B",
    "border-field": "#738A80",
    "border": "#D6E0DA",
}

STATUS = {
    "normal": {"solid": "#1E7F4F", "soft": "#E6F4EC", "text": "#14583A"},
    "vigilar": {"solid": "#B08000", "soft": "#FDF3D3", "text": "#5E3D00"},
    "actuar": {"solid": "#BF3F0B", "soft": "#FDEBE1", "text": "#8A2E08"},
    "evacuar": {"solid": "#A3141E", "soft": "#FCE6E7", "text": "#7F0F17"},
    "sin_datos": {"solid": "#6B7584", "soft": "#ECEFF3", "text": "#3A4350"},
}

SALA = {
    "bg": "#0E1214",
    "surface": "#141A1C",
    "text": "#E6ECE9",
    "text-2": "#A7B5AF",
    "text-3": "#8A9A93",
    "accent": "#7FC8A0",
}

SALA_STATUS = {
    "normal": {"solid": "#3DBE80", "soft": "#10281C", "text": "#86E0B3"},
    "vigilar": {"solid": "#F5C842", "soft": "#2C220C", "text": "#F8D57A"},
    "actuar": {"solid": "#FF7A3D", "soft": "#33190C", "text": "#FFB98F"},
    "evacuar": {"solid": "#FF4F5A", "soft": "#3A1114", "text": "#FFA3A6"},
    "sin_datos": {"solid": "#8A94A3", "soft": "#1C2129", "text": "#BCC4CF"},
}

CHART = {
    "measured": LIGHT["text"],
    "expected": LIGHT["water"],
    "grid": "#E3EAE6",
    "neutral-1": "#0E5A6B",
    "neutral-2": "#5E9AA0",
    "neutral-3": "#3F524C",
    "neutral-4": "#A9BDB3",
}

BRAND_REPORT = {
    "brand": "#1F5A3D",
    "brand_soft": "#E4EFE8",
    "water": "#0E5A6B",
    "ink": LIGHT["text"],
    "accent": "#1F5A3D",
    "muted": LIGHT["text-2"],
    "line": LIGHT["border"],
    "header_bg": "#1F5A3D",
    "soft": "#E4EFE8",
}


def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.strip().lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return r / 255.0, g / 255.0, b / 255.0


def _channel(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    r, g, b = _hex_to_rgb(hex_color)
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = relative_luminance(fg), relative_luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)
