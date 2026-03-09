"""Formatting utilities for terminal and JSON outputs."""

from __future__ import annotations

import json
from typing import Any, Iterable

import numpy as np


def _to_builtin(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _to_builtin(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_builtin(v) for v in value]
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def to_json(payload: dict[str, Any]) -> str:
    """Render payload as machine-readable JSON."""
    return json.dumps(_to_builtin(payload), ensure_ascii=False, indent=2, sort_keys=True)


def format_kv_table(rows: Iterable[tuple[str, Any]], title: str | None = None) -> str:
    """Render key-value lines in aligned terminal format."""
    items = list(rows)
    if not items:
        return ""

    width = max(len(k) for k, _ in items)
    lines: list[str] = []

    if title:
        lines.append(title)
        lines.append("=" * len(title))

    for key, value in items:
        if isinstance(value, float):
            value_repr = f"{value:.6f}"
        else:
            value_repr = str(value)
        lines.append(f"{key.ljust(width)} : {value_repr}")

    return "\n".join(lines)
