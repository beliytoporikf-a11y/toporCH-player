# utils/settings_store.py
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict


DEFAULT_SETTINGS: Dict[str, Any] = {
    "audio": {
        "output_device": None,
        "sample_rate": 44100,
        "clean_audio": True,
        "crossfeed": False,
    },
    "interface": {
        "dark_theme": True,
        "show_covers": True,
        "animations": True,
        "notifications": True,
    },
    "playback": {
        "crossfade": False,
        "crossfade_duration": 3,
        "preload_next": True,
        "gapless": True,
    },
}


def _settings_path() -> Path:
    base_dir = Path.home() / "Documents" / "toporCH player data"
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / "settings.json"


def _deep_merge(base: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    for key, value in updates.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def load_settings() -> Dict[str, Any]:
    settings = deepcopy(DEFAULT_SETTINGS)
    path = _settings_path()
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            _deep_merge(settings, data)
        except Exception:
            pass
    return settings


def save_settings(settings: Dict[str, Any]) -> None:
    path = _settings_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)
