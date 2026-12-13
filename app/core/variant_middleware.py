"""Middleware ASGI que fija la fuente de datos de cada petición (ver data_variant)."""

from __future__ import annotations

from http.cookies import SimpleCookie

from starlette.types import ASGIApp, Receive, Scope, Send

from app.core import data_variant as dv
from app.core.security import ACCESS_COOKIE, decode_access_token


def _cookies(scope: Scope) -> dict[str, str]:
    for key, value in scope.get("headers") or []:
        if key == b"cookie":
            jar = SimpleCookie()
            try:
                jar.load(value.decode("latin-1"))
            except Exception:  # noqa: BLE001
                return {}
            return {k: m.value for k, m in jar.items()}
    return {}


def resolve_variant(scope: Scope) -> str:
    cookies = _cookies(scope)
    wanted = cookies.get(dv.COOKIE)
    if (wanted or "").lower() != dv.AUMENTADO:
        return dv.REAL
    payload = decode_access_token(cookies.get(ACCESS_COOKIE) or "") or {}
    return dv.variant_from_request(wanted, payload.get("permissions") or [])


class DataVariantMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        variant = resolve_variant(scope)
        scope.setdefault("state", {})["data_variant"] = variant
        token = dv.current_variant.set(variant)
        try:
            await self.app(scope, receive, send)
        finally:
            dv.current_variant.reset(token)
