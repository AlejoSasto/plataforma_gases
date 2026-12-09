"""Parámetros de query que aceptan vacío como None."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import Query
from pydantic import BeforeValidator


def _blank_to_none(v):
    return None if v in ("", "null", "None", None) else v


OptionalInt = Annotated[Optional[int], BeforeValidator(_blank_to_none), Query()]
