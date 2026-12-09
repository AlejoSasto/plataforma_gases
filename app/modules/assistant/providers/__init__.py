"""Elección del proveedor según ASSISTANT_PROVIDER."""

from __future__ import annotations

from typing import Literal

from app.core.config import settings
from app.modules.assistant.providers.base import LLMProvider, ProviderUnavailable
from app.modules.assistant.providers.gemini import GeminiProvider
from app.modules.assistant.providers.ollama import OllamaProvider

AssistantStatus = Literal["listo", "sin_clave", "apagado", "sin_conexion"]


def assistant_status() -> AssistantStatus:
    """Estado del asistente para la UI. Nunca expone la clave."""
    mode = (settings.assistant_provider or "off").strip().lower()
    if mode == "off":
        return "apagado"
    if mode == "fake":
        return "listo"
    if mode == "gemini" and not (settings.gemini_api_key or "").strip():
        return "sin_clave"
    return "listo"


def get_provider() -> LLMProvider:
    import os

    mode = (settings.assistant_provider or "off").strip().lower()
    if mode == "off":
        raise ProviderUnavailable()
    if mode == "fake":
        if not os.getenv("PYTEST_CURRENT_TEST"):
            raise ProviderUnavailable()
        from app.modules.assistant.providers.fake import FakeProvider

        return FakeProvider()
    if mode == "ollama":
        return OllamaProvider()
    if mode == "gemini":
        if not (settings.gemini_api_key or "").strip():
            raise ProviderUnavailable()
        return GeminiProvider()
    raise ProviderUnavailable()
