"""Function calling de Gemini (REST generateContent v1beta).

Cadena por defecto: Gemini 4 Hydrogen → 3.8 Flash → 3.5 Flash-Lite.
En Gemini 3+/4 hay que reenviar thoughtSignature e id de functionCall,
y usar thinkingConfig.thinkingLevel (no thinkingBudget).
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.core.config import settings
from app.modules.assistant.providers.base import ProviderError, ProviderResult

log = logging.getLogger("vigia.assistant.gemini")

DEFAULT_MODELS = ("gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash-lite")
_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def model_chain() -> list[str]:
    raw = (settings.assistant_gemini_models or "").strip()
    if not raw:
        return list(DEFAULT_MODELS)
    return [part.strip() for part in raw.split(",") if part.strip()]


def _uses_thinking_level(model: str) -> bool:
    name = (model or "").lower()
    return name.startswith("gemini-3") or name.startswith("gemini-4")


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str | None = None, models: list[str] | None = None) -> None:
        self.api_key = api_key if api_key is not None else (settings.gemini_api_key or "")
        self.models = list(models or model_chain())
        self.model = self.models[0] if self.models else ""
        self._client = httpx.Client(timeout=float(settings.assistant_call_timeout_s or 30))

    def close(self) -> None:
        self._client.close()

    def generate(
        self,
        *,
        system: str,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]],
        pending: list[dict[str, Any]],
        correction: str | None,
        draft: str | None = None,
    ) -> ProviderResult:
        if not self.api_key:
            raise ProviderError("falta la clave")
        if not self.models:
            raise ProviderError("sin modelos")
        contents = _contents(messages, pending, correction, draft)
        last_error: Exception | None = None
        for model in list(self.models):
            body: dict[str, Any] = {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.1},
            }
            if _uses_thinking_level(model):
                body["generationConfig"]["thinkingConfig"] = {"thinkingLevel": "LOW"}
            if tools:
                body["tools"] = [
                    {
                        "functionDeclarations": [
                            {
                                "name": tool["name"],
                                "description": tool["description"],
                                "parameters": tool["parameters"],
                            }
                            for tool in tools
                        ]
                    }
                ]
            try:
                payload = self._post(model, body)
            except ProviderError as exc:
                last_error = exc
                log.warning("gemini %s no respondió: %s", model, exc)
                if "404" in str(exc):
                    self.models = [item for item in self.models if item != model]
                continue
            self.model = model
            return _parse(payload, model)
        raise ProviderError(str(last_error) if last_error else "sin modelos")

    def _post(self, model: str, body: dict[str, Any]) -> dict[str, Any]:
        try:
            response = self._client.post(
                _URL.format(model=model),
                headers={"x-goog-api-key": self.api_key},
                json=body,
            )
        except httpx.HTTPError as exc:
            raise ProviderError("sin conexión con el proveedor") from exc
        if response.status_code >= 400:
            detail = (response.text or "")[:300].replace("\n", " ")
            log.warning("gemini %s HTTP %s: %s", model, response.status_code, detail)
            if response.status_code >= 500 or response.status_code == 429:
                raise ProviderError(f"proveedor {response.status_code}")
            raise ProviderError(f"solicitud rechazada {response.status_code}")
        try:
            return response.json()
        except ValueError as exc:
            raise ProviderError("respuesta inválida") from exc


def _contents(
    messages: list[dict[str, str]],
    pending: list[dict[str, Any]],
    correction: str | None,
    draft: str | None = None,
) -> list[dict[str, Any]]:
    contents: list[dict[str, Any]] = []
    for message in messages:
        role = "user" if message.get("role") == "user" else "model"
        contents.append({"role": role, "parts": [{"text": message.get("content") or ""}]})
    if pending:
        calls: list[dict[str, Any]] = []
        responses: list[dict[str, Any]] = []
        for item in pending:
            raw = item.get("model_part")
            if isinstance(raw, dict) and raw.get("functionCall"):
                calls.append(raw)
            else:
                call: dict[str, Any] = {
                    "functionCall": {
                        "name": item["name"],
                        "args": item.get("args") or {},
                    }
                }
                if item.get("call_id"):
                    call["functionCall"]["id"] = item["call_id"]
                if item.get("thought_signature"):
                    call["thoughtSignature"] = item["thought_signature"]
                calls.append(call)
            fr: dict[str, Any] = {
                "functionResponse": {
                    "name": item["name"],
                    "response": item.get("response") or {"error": "sin datos"},
                }
            }
            call_id = item.get("call_id") or (
                (raw or {}).get("functionCall") or {}
            ).get("id")
            if call_id:
                fr["functionResponse"]["id"] = call_id
            responses.append(fr)
        contents.append({"role": "model", "parts": calls})
        contents.append({"role": "user", "parts": responses})
    if correction:
        if draft:
            contents.append({"role": "model", "parts": [{"text": draft}]})
        elif not pending:
            # Evitar user→user: insertar un turno model vacío de contexto.
            contents.append({"role": "model", "parts": [{"text": " "}]})
        elif contents and contents[-1].get("role") == "user":
            contents.append({"role": "model", "parts": [{"text": " "}]})
        contents.append({"role": "user", "parts": [{"text": correction}]})
    return contents


def _parse(payload: dict[str, Any], model: str) -> ProviderResult:
    candidates = payload.get("candidates") or []
    if not candidates:
        raise ProviderError("respuesta vacía")
    parts = ((candidates[0].get("content") or {}).get("parts")) or []
    calls: list[dict[str, Any]] = []
    texts: list[str] = []
    for part in parts:
        if part.get("thought"):
            continue
        if part.get("functionCall"):
            call = part["functionCall"]
            entry: dict[str, Any] = {
                "name": call.get("name"),
                "args": call.get("args") or {},
                "model_part": part,
            }
            if call.get("id"):
                entry["call_id"] = call["id"]
            if part.get("thoughtSignature"):
                entry["thought_signature"] = part["thoughtSignature"]
            calls.append(entry)
        elif part.get("text"):
            texts.append(part["text"])
    usage = payload.get("usageMetadata") or {}
    tokens = usage.get("totalTokenCount")
    if calls:
        return ProviderResult(calls=calls, model=model, tokens=tokens)
    if not texts:
        raise ProviderError("respuesta sin texto")
    return ProviderResult(text="\n".join(texts), model=model, tokens=tokens)
