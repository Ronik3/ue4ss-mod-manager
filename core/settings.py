"""Formatting-preserving access to UE4SS-settings.ini."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from .text_files import (
    detect_line_ending,
    ensure_trailing_newline,
    read_text_preserving,
    write_text_preserving,
)


@dataclass(frozen=True)
class SettingsWriteResult:
    changed: bool
    backup_created: bool


def _strip_inline_comment(value: str) -> str:
    return re.split(r"[;#]", value, maxsplit=1)[0].strip()


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    normalized = _strip_inline_comment(value).casefold()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    return default


class UE4SSSettings:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.backup_path = self.path.with_name(self.path.name + ".bak")

    @property
    def exists(self) -> bool:
        return self.path.is_file()

    def _read(self) -> tuple[str, str]:
        return read_text_preserving(self.path)

    def get_raw(self, key: str) -> str | None:
        if not self.path.is_file():
            return None
        try:
            text, _encoding = self._read()
        except OSError:
            return None
        key_re = re.compile(rf"^\s*{re.escape(key)}\s*=\s*(.*?)\s*$", re.IGNORECASE)
        for line in text.splitlines():
            stripped = line.lstrip()
            if not stripped or stripped.startswith((";", "#")):
                continue
            match = key_re.match(line)
            if match:
                return match.group(1)
        return None

    def read_bool(self, key: str, default: bool = False) -> bool:
        return _parse_bool(self.get_raw(key), default)

    def set_bool(
        self,
        key: str,
        value: bool,
        *,
        true_token: str = "true",
        false_token: str = "false",
    ) -> SettingsWriteResult:
        """Write a boolean option while preserving comments and line endings.

        A ``.bak`` copy is created only before the first modification.
        """
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        text, encoding = self._read()
        current = self.get_raw(key)
        if current is not None and _parse_bool(current, default=not value) == value:
            return SettingsWriteResult(changed=False, backup_created=False)

        line_ending = detect_line_ending(text)
        lines = text.splitlines(keepends=True)
        key_re = re.compile(
            rf"^(?P<head>\s*{re.escape(key)}\s*=\s*)"
            r"(?P<value>[^;#\r\n]*?)"
            r"(?P<tail>\s*(?:[;#][^\r\n]*)?)"
            r"(?P<eol>\r?\n)?$",
            re.IGNORECASE,
        )
        if current is not None:
            current_value = _strip_inline_comment(current).casefold()
            if current_value in {"0", "1"}:
                true_token, false_token = "1", "0"
            elif current_value in {"true", "false"}:
                true_token, false_token = "true", "false"
        token = true_token if value else false_token

        replaced = False
        for index, line in enumerate(lines):
            stripped = line.lstrip()
            if not stripped or stripped.startswith((";", "#")):
                continue
            match = key_re.match(line)
            if not match:
                continue
            lines[index] = (
                f"{match.group('head')}{token}{match.group('tail')}{match.group('eol') or ''}"
            )
            replaced = True

        if not replaced:
            new_line = f"{key} = {token}{line_ending}"
            general_index = None
            next_section_index = None
            section_re = re.compile(r"^\s*\[general\]\s*(?:[;#].*)?$", re.IGNORECASE)
            any_section_re = re.compile(r"^\s*\[[^\]]+\]")
            for index, line in enumerate(lines):
                if section_re.match(line):
                    general_index = index
                elif general_index is not None and any_section_re.match(line):
                    next_section_index = index
                    break
            if general_index is not None:
                if next_section_index is None:
                    lines = ensure_trailing_newline("".join(lines), line_ending)
                    if lines:
                        lines = [lines]
                    lines.append(new_line)
                else:
                    insert_at = next_section_index
                    while (
                        insert_at > general_index + 1
                        and not lines[insert_at - 1].strip()
                    ):
                        insert_at -= 1
                    lines.insert(insert_at, new_line)
            else:
                joined = ensure_trailing_newline("".join(lines), line_ending)
                lines = joined.splitlines(keepends=True) if joined else []
                lines.append(new_line)

        backup_created = False
        if not self.backup_path.exists():
            shutil.copy2(self.path, self.backup_path)
            backup_created = True
        write_text_preserving(self.path, "".join(lines), encoding)
        return SettingsWriteResult(changed=True, backup_created=backup_created)
