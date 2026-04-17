from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import yaml


def load_config(path: Path) -> Dict[str, Any]:
    if path.is_dir():
        return _load_config_dir(path)
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_config_dir(path: Path) -> Dict[str, Any]:
    config: Dict[str, Any] = {}
    for file_path in sorted(path.glob("*.yaml")):
        with file_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        config = _deep_merge(config, data)
    return config


def _deep_merge(base: Dict[str, Any], incoming: Dict[str, Any]) -> Dict[str, Any]:
    merged = dict(base)
    for key, value in incoming.items():
        if (
            key in merged
            and isinstance(merged[key], dict)
            and isinstance(value, dict)
        ):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged
