"""Encode Python values for Meta Graph API form posts."""

from __future__ import annotations

import json
from typing import Any


def encode_graph_form(data: dict[str, Any]) -> dict[str, str]:
    """Graph ad endpoints expect form fields; nested values must be JSON strings."""
    encoded: dict[str, str] = {}
    for key, value in data.items():
        if value is None:
            continue
        if isinstance(value, (dict, list)):
            encoded[key] = json.dumps(value)
        else:
            encoded[key] = str(value)
    return encoded
