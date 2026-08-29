"""Exceptions for Meta Marketing API calls."""

from __future__ import annotations

from typing import Any


class MetaGraphError(Exception):
    def __init__(self, message: str, *, code: int | None = None, raw: Any = None):
        super().__init__(message)
        self.code = code
        self.raw = raw


class MetaGraphAuthError(MetaGraphError):
    pass
