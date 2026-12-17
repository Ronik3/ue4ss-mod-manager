"""Per-user configuration storage."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


APP_DIR_NAME = "UE4SS-Mod-Manager"


def default_config_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        base = Path(appdata) / APP_DIR_NAME
    else:  # pragma: no cover - non-Windows fallback for development
        base = Path.home() / ".config" / APP_DIR_NAME
    return base / "config.json"


class ConfigStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path is not None else default_config_path()
        self.data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        try:
            raw = self.path.read_text(encoding="utf-8")
            parsed = json.loads(raw)
        except (OSError, ValueError):
            return {}
        return parsed if isinstance(parsed, dict) else {}

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value
        self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.data, ensure_ascii=False, indent=2) + "\n"
        handle = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=self.path.parent,
            prefix=f".{self.path.name}.",
            suffix=".tmp",
            delete=False,
        )
        temp_path = Path(handle.name)
        try:
            with handle:
                handle.write(payload)
            os.replace(temp_path, self.path)
        finally:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass

    @property
    def language(self) -> str | None:
        value = self.data.get("language")
        if isinstance(value, str) and value.strip():
            return value.strip().lower()
        return None

    @language.setter
    def language(self, value: str | None) -> None:
        if value is None:
            self.data.pop("language", None)
        else:
            self.data["language"] = str(value)
        self.save()

    @property
    def game_dir(self) -> Path | None:
        value = self.data.get("game_dir")
        if isinstance(value, str) and value.strip():
            return Path(value)
        return None

    @game_dir.setter
    def game_dir(self, value: Path | None) -> None:
        if value is None:
            self.data.pop("game_dir", None)
        else:
            self.data["game_dir"] = str(Path(value))
        self.save()
