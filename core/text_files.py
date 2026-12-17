"""Small helpers for editing text files without destroying their formatting."""

from __future__ import annotations

from pathlib import Path

_UTF8_BOM = b"\xef\xbb\xbf"
_UTF16_LE_BOM = b"\xff\xfe"
_UTF16_BE_BOM = b"\xfe\xff"


def read_text_preserving(path: Path) -> tuple[str, str]:
    """Return ``(text, encoding)`` for an existing text file.

    UTF-8, UTF-8 with BOM and UTF-16 files are recognised.  Legacy Windows
    files that are not valid UTF-8 are read as cp1252.  ``newline=""`` style
    line endings are preserved inside the returned string.
    """
    raw = path.read_bytes()
    if raw.startswith(_UTF16_LE_BOM):
        return raw.decode("utf-16"), "utf-16"
    if raw.startswith(_UTF16_BE_BOM):
        return raw.decode("utf-16"), "utf-16"
    if raw.startswith(_UTF8_BOM):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252"), "cp1252"


def write_text_preserving(path: Path, text: str, encoding: str) -> None:
    """Write *text* using the encoding previously returned by read_text_preserving."""
    path.write_bytes(text.encode(encoding))


def detect_line_ending(text: str) -> str:
    """Return the dominant line ending of *text* (defaults to ``\\n``)."""
    crlf = text.count("\r\n")
    lf = text.count("\n") - crlf
    return "\r\n" if crlf > lf else "\n"


def ensure_trailing_newline(text: str, line_ending: str | None = None) -> str:
    """Append a line ending if *text* is non-empty and does not end with one."""
    if not text or text.endswith(("\n", "\r")):
        return text
    return text + (line_ending if line_ending is not None else detect_line_ending(text))
