"""Static Lua keybind scanner for enabled UE4SS mods.

The scanner is deliberately conservative: it understands Lua comments and
strings, but only resolves literal calls of the form
``RegisterKeyBind(Key.X, {ModifierKey.Y}, callback)``.  Calls whose key comes
from a variable are reported by UE4SS at runtime, not here.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .mod_manager import ModInfo


@dataclass(frozen=True)
class Keybind:
    mod: str
    key: str
    modifiers: tuple[str, ...]
    file: str
    line: int

    @property
    def combo(self) -> str:
        parts = [*self.modifiers, self.key]
        return " + ".join(parts)

    @property
    def normalized_combo(self) -> str:
        parts = [modifier.casefold() for modifier in self.modifiers]
        parts.append(self.key.casefold())
        return "+".join(sorted(parts))


@dataclass(frozen=True)
class KeybindConflict:
    combo: str
    normalized_combo: str
    mods: tuple[str, ...]
    bindings: tuple[Keybind, ...]


@dataclass(frozen=True)
class KeybindReport:
    bindings: tuple[Keybind, ...]
    conflicts: tuple[KeybindConflict, ...]
    scanned_mods: tuple[str, ...] = ()

    @property
    def has_conflicts(self) -> bool:
        return bool(self.conflicts)


_CALL_RE = re.compile(r"\bRegisterKeyBind(?:Async)?\s*\(")
_KEY_ARG_RE = re.compile(r"^\s*Key\s*\.\s*([A-Za-z_][A-Za-z0-9_]*)\s*$")
_MODIFIER_RE = re.compile(r"\bModifierKey\s*\.\s*([A-Za-z_][A-Za-z0-9_]*)")


def _long_bracket_start(text: str, index: int) -> tuple[int, int] | None:
    """If text[index:] starts with ``[=*[``, return (level, content_start)."""
    if index >= len(text) or text[index] != "[":
        return None
    cursor = index + 1
    while cursor < len(text) and text[cursor] == "=":
        cursor += 1
    if cursor < len(text) and text[cursor] == "[":
        return cursor - index - 1, cursor + 1
    return None


def _long_bracket_end(text: str, content_start: int, level: int) -> int:
    closer = "]" + "=" * level + "]"
    found = text.find(closer, content_start)
    return len(text) if found == -1 else found + len(closer)


def _mask_lua(text: str) -> str:
    """Replace Lua comments and string contents with spaces, keeping lines.

    Keeping newlines means character offsets and line numbers stay valid while
    regex searches can no longer match commented-out or quoted API calls.
    """
    chars = list(text)
    length = len(text)

    def blank(start: int, end: int) -> None:
        for position in range(max(0, start), min(length, end)):
            if chars[position] not in "\r\n":
                chars[position] = " "

    index = 0
    while index < length:
        if text.startswith("--", index):
            long_info = _long_bracket_start(text, index + 2)
            if long_info is not None:
                level, content_start = long_info
                end = _long_bracket_end(text, content_start, level)
                blank(index, end)
                index = end
                continue
            newline = text.find("\n", index)
            end = length if newline == -1 else newline
            blank(index, end)
            index = end
            continue

        char = text[index]
        if char in ("'", '"'):
            end = index + 1
            while end < length:
                current = text[end]
                if current == "\\":
                    end += 2
                    continue
                if current == char:
                    end += 1
                    break
                if current in "\r\n":
                    break
                end += 1
            end = min(end, length)
            blank(index, end)
            index = end
            continue

        if char == "[":
            long_info = _long_bracket_start(text, index)
            if long_info is not None:
                level, content_start = long_info
                end = _long_bracket_end(text, content_start, level)
                blank(index, end)
                index = end
                continue

        index += 1
    return "".join(chars)


def _find_matching_paren(text: str, open_index: int) -> int | None:
    depth = 0
    for index in range(open_index, len(text)):
        char = text[index]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index
    return None


def _split_top_level_args(inner: str) -> list[str]:
    args: list[str] = []
    start = 0
    depth = 0
    for index, char in enumerate(inner):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth = max(0, depth - 1)
        elif char == "," and depth == 0:
            args.append(inner[start:index])
            start = index + 1
    args.append(inner[start:])
    return args


def parse_lua_text(text: str, *, mod: str, relative_file: str) -> list[Keybind]:
    """Parse keybind literals from Lua source text."""
    masked = _mask_lua(text)
    bindings: list[Keybind] = []
    for match in _CALL_RE.finditer(masked):
        open_index = match.end() - 1
        close_index = _find_matching_paren(masked, open_index)
        if close_index is None:
            continue
        args = _split_top_level_args(masked[open_index + 1 : close_index])
        if len(args) < 2:
            continue
        key_match = _KEY_ARG_RE.match(args[0])
        if not key_match:
            continue
        key = key_match.group(1)

        modifiers: list[str] = []
        modifiers_arg = args[1]
        stripped = modifiers_arg.strip()
        if stripped and not stripped.startswith("function") and stripped != "nil":
            for modifier_match in _MODIFIER_RE.finditer(modifiers_arg):
                modifier = modifier_match.group(1)
                if modifier.casefold() not in {item.casefold() for item in modifiers}:
                    modifiers.append(modifier)
        keybind = Keybind(
            mod=mod,
            key=key,
            modifiers=tuple(modifiers),
            file=relative_file,
            line=masked.count("\n", 0, match.start()) + 1,
        )
        bindings.append(keybind)
    return bindings


def parse_lua_file(path: Path, *, mod: str, base_dir: Path | None = None) -> list[Keybind]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    relative = path
    if base_dir is not None:
        try:
            relative = path.relative_to(base_dir)
        except ValueError:
            relative = path
    return parse_lua_text(
        text,
        mod=mod,
        relative_file=relative.as_posix(),
    )


def analyze_keybinds(mods: Iterable[ModInfo]) -> KeybindReport:
    """Scan ``Scripts/**/*.lua`` of enabled mods and compute conflicts."""
    enabled_mods = [mod for mod in mods if mod.enabled]
    bindings: list[Keybind] = []
    for mod in enabled_mods:
        scripts_dir = mod.path / "Scripts"
        if not scripts_dir.is_dir():
            continue
        seen: set[str] = set()
        for lua_file in sorted(
            scripts_dir.rglob("*.lua"), key=lambda item: item.as_posix().casefold()
        ):
            for binding in parse_lua_file(lua_file, mod=mod.name, base_dir=mod.path):
                if binding.normalized_combo in seen:
                    continue
                seen.add(binding.normalized_combo)
                bindings.append(binding)

    bindings.sort(key=lambda item: (item.mod.casefold(), item.combo.casefold(), item.file))
    by_combo: dict[str, list[Keybind]] = {}
    for binding in bindings:
        by_combo.setdefault(binding.normalized_combo, []).append(binding)

    conflicts: list[KeybindConflict] = []
    for normalized, grouped in by_combo.items():
        mod_names = tuple(sorted({binding.mod for binding in grouped}, key=str.casefold))
        if len(mod_names) > 1:
            conflicts.append(
                KeybindConflict(
                    combo=grouped[0].combo,
                    normalized_combo=normalized,
                    mods=mod_names,
                    bindings=tuple(grouped),
                )
            )
    conflicts.sort(key=lambda item: item.combo.casefold())
    return KeybindReport(
        bindings=tuple(bindings),
        conflicts=tuple(conflicts),
        scanned_mods=tuple(sorted((mod.name for mod in enabled_mods), key=str.casefold)),
    )
