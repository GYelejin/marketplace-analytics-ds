from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class AppConfig:
    valid_event_types: frozenset[str]
    min_views: int
    top_n: int


def _require_non_negative_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"Config parameter '{name}' must be a non-negative integer")
    return value


def load_config(path: Path) -> AppConfig:
    with path.open("r", encoding="utf-8") as file:
        raw: object = yaml.safe_load(file)

    if not isinstance(raw, dict):
        raise TypeError("Config file must contain a YAML mapping")

    raw_types = raw.get("valid_event_types")
    if (
        not isinstance(raw_types, list)
        or not raw_types
        or not all(isinstance(item, str) and item.strip() for item in raw_types)
    ):
        raise ValueError("Config parameter 'valid_event_types' must be a non-empty list of strings")

    valid_event_types = frozenset(item.strip() for item in raw_types)
    min_views = _require_non_negative_int(raw.get("min_views"), "min_views")
    top_n = _require_non_negative_int(raw.get("top_n"), "top_n")

    return AppConfig(
        valid_event_types=valid_event_types,
        min_views=min_views,
        top_n=top_n,
    )
