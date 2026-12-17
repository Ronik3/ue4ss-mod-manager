"""UE4SS mod discovery, toggling and safe ZIP installation."""

from __future__ import annotations

import re
import shutil
import tempfile
import uuid
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .text_files import (
    detect_line_ending,
    ensure_trailing_newline,
    read_text_preserving,
    write_text_preserving,
)

IGNORED_MOD_DIRS = frozenset({"shared", "__pycache__"})
ENABLED_FILE = "enabled.txt"
MODS_TXT = "mods.txt"

_MOD_LINE_RE = re.compile(
    r"^(?P<head>\s*(?P<name>[^:;#\r\n]+?)\s*:\s*)"
    r"(?P<value>[01])"
    r"(?P<tail>[^\r\n]*)"
    r"(?P<eol>\r?\n)?$"
)
_INVALID_FOLDER_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_WINDOWS_NAMES = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}


class ModManagerError(Exception):
    """Base class for user-facing mod manager errors."""


class ModAlreadyExistsError(ModManagerError):
    def __init__(self, mod_name: str) -> None:
        super().__init__(f"Mod already exists: {mod_name}")
        self.mod_name = mod_name


class InvalidModArchiveError(ModManagerError):
    """Raised when a ZIP does not contain a recognizable UE4SS mod."""


@dataclass(frozen=True)
class ModInfo:
    name: str
    path: Path
    enabled: bool


def _safe_folder_name(name: str, fallback: str) -> str:
    cleaned = _INVALID_FOLDER_CHARS_RE.sub("_", name).strip(" .")
    if not cleaned:
        cleaned = _INVALID_FOLDER_CHARS_RE.sub("_", fallback).strip(" .")
    if not cleaned:
        cleaned = "Mod"
    if cleaned.casefold() in _RESERVED_WINDOWS_NAMES:
        cleaned = f"_{cleaned}"
    return cleaned


def _zip_parts(name: str) -> tuple[str, ...]:
    """Normalize a ZIP member path and reject traversal/drive-style names."""
    raw = name.replace("\\", "/")
    parts = tuple(part for part in raw.split("/") if part not in ("", "."))
    if any(part == ".." for part in parts):
        raise InvalidModArchiveError(f"Unsafe path in archive: {name!r}")
    if parts and re.match(r"^[A-Za-z]:$", parts[0]):
        raise InvalidModArchiveError(f"Drive-qualified path in archive: {name!r}")
    if parts and parts[0].startswith("//"):
        raise InvalidModArchiveError(f"UNC path in archive: {name!r}")
    return parts


class ModManager:
    """Manage the ``ue4ss/Mods`` folder of one game."""

    def __init__(self, mods_dir: Path) -> None:
        self.mods_dir = Path(mods_dir)
        self.mods_txt = self.mods_dir / MODS_TXT

    # ------------------------------------------------------------------ mods
    def _iter_mod_dirs(self) -> Iterable[Path]:
        if not self.mods_dir.is_dir():
            return
        try:
            children = sorted(self.mods_dir.iterdir(), key=lambda item: item.name.casefold())
        except OSError:
            return
        for child in children:
            if not child.is_dir():
                continue
            if child.name.startswith(".") or child.name.casefold() in IGNORED_MOD_DIRS:
                continue
            yield child

    def _find_mod_dir(self, name: str) -> Path:
        if name in {".", ".."} or any(separator in name for separator in ("/", "\\")):
            raise FileNotFoundError(f"Mod not found: {name}")
        direct = self.mods_dir / name
        if direct.is_dir():
            return direct
        wanted = name.casefold()
        for child in self._iter_mod_dirs():
            if child.name.casefold() == wanted:
                return child
        raise FileNotFoundError(f"Mod not found: {name}")

    def _read_mods_entries(self) -> dict[str, bool]:
        if not self.mods_txt.is_file():
            return {}
        try:
            text, _encoding = read_text_preserving(self.mods_txt)
        except OSError:
            return {}
        entries: dict[str, bool] = {}
        for line in text.splitlines():
            stripped = line.lstrip()
            if not stripped or stripped.startswith((";", "#", "--")):
                continue
            match = _MOD_LINE_RE.match(line)
            if match:
                entries[match.group("name").strip().casefold()] = match.group("value") == "1"
        return entries

    def _mod_enabled(self, mod_dir: Path, entries: dict[str, bool]) -> bool:
        marker = mod_dir / ENABLED_FILE
        if marker.is_file():
            return True
        return entries.get(mod_dir.name.casefold(), False)

    def list_mods(self) -> list[ModInfo]:
        entries = self._read_mods_entries()
        mods = [
            ModInfo(name=path.name, path=path, enabled=self._mod_enabled(path, entries))
            for path in self._iter_mod_dirs()
        ]
        return sorted(mods, key=lambda item: item.name.casefold())

    def get_mod(self, name: str) -> ModInfo | None:
        try:
            path = self._find_mod_dir(name)
        except FileNotFoundError:
            return None
        entries = self._read_mods_entries()
        return ModInfo(name=path.name, path=path, enabled=self._mod_enabled(path, entries))

    # ------------------------------------------------------------- toggling
    def _mods_txt_parse(self, text: str) -> list[tuple[str, re.Match[str]]]:
        parsed: list[tuple[str, re.Match[str]]] = []
        for line in text.splitlines(keepends=True):
            stripped = line.lstrip()
            if not stripped or stripped.startswith((";", "#", "--")):
                continue
            match = _MOD_LINE_RE.match(line)
            if match:
                parsed.append((line, match))
        return parsed

    def _update_mods_txt(self, mod_name: str, enabled: bool) -> bool:
        """Update/create the ``<ModName> : 1/0`` line, preserving everything else."""
        if not self.mods_txt.is_file():
            return False
        text, encoding = read_text_preserving(self.mods_txt)
        lines = text.splitlines(keepends=True)
        wanted = mod_name.casefold()
        value = "1" if enabled else "0"
        replaced = False
        for index, line in enumerate(lines):
            stripped = line.lstrip()
            if not stripped or stripped.startswith((";", "#", "--")):
                continue
            match = _MOD_LINE_RE.match(line)
            if not match or match.group("name").strip().casefold() != wanted:
                continue
            lines[index] = (
                f"{match.group('head')}{value}{match.group('tail')}{match.group('eol') or ''}"
            )
            replaced = True

        if not replaced:
            line_ending = detect_line_ending(text)
            without_trailing = ensure_trailing_newline(text, line_ending)
            if without_trailing:
                lines = without_trailing.splitlines(keepends=True)
            lines.append(f"{mod_name} : {value}{line_ending}")

        write_text_preserving(self.mods_txt, "".join(lines), encoding)
        return True

    def _remove_mods_txt_entries(self, mod_name: str) -> bool:
        if not self.mods_txt.is_file():
            return False
        text, encoding = read_text_preserving(self.mods_txt)
        lines = text.splitlines(keepends=True)
        wanted = mod_name.casefold()
        kept: list[str] = []
        removed = False
        for line in lines:
            stripped = line.lstrip()
            if stripped and not stripped.startswith((";", "#", "--")):
                match = _MOD_LINE_RE.match(line)
                if match and match.group("name").strip().casefold() == wanted:
                    removed = True
                    continue
            kept.append(line)
        if removed:
            write_text_preserving(self.mods_txt, "".join(kept), encoding)
        return removed

    def set_enabled(self, name: str, enabled: bool) -> bool:
        """Synchronously set the enabled.txt flag and mods.txt entry."""
        mod_dir = self._find_mod_dir(name)
        marker = mod_dir / ENABLED_FILE
        had_marker = marker.is_file()
        try:
            if enabled:
                marker.touch(exist_ok=True)
            else:
                marker.unlink(missing_ok=True)
            self._update_mods_txt(mod_dir.name, enabled)
        except Exception:
            # Keep both sources consistent if one of the writes failed.
            try:
                if had_marker:
                    marker.touch(exist_ok=True)
                else:
                    marker.unlink(missing_ok=True)
            except OSError:
                pass
            raise
        return enabled

    # -------------------------------------------------------------- deleting
    def delete_mod(self, name: str, *, remove_from_mods_txt: bool = True) -> None:
        mod_dir = self._find_mod_dir(name)
        shutil.rmtree(mod_dir)
        if remove_from_mods_txt:
            self._remove_mods_txt_entries(mod_dir.name)

    # ----------------------------------------------------------- installation
    def _collect_archive_files(
        self, archive: zipfile.ZipFile
    ) -> list[tuple[tuple[str, ...], zipfile.ZipInfo]]:
        files: list[tuple[tuple[str, ...], zipfile.ZipInfo]] = []
        for info in archive.infolist():
            if info.is_dir():
                continue
            parts = _zip_parts(info.filename)
            if not parts:
                continue
            if parts[0] == "__MACOSX":
                continue
            files.append((parts, info))
        return files

    @staticmethod
    def _candidate_roots(files: list[tuple[tuple[str, ...], zipfile.ZipInfo]]) -> list[tuple[str, ...]]:
        roots: set[tuple[str, ...]] = set()
        for parts, _info in files:
            lowered = tuple(part.casefold() for part in parts)
            if len(lowered) >= 2 and lowered[-2:] == ("scripts", "main.lua"):
                roots.add(parts[:-2])
        # If one root is an ancestor of another, install the outer mod once.
        ordered = sorted(
            roots,
            key=lambda root: (len(root), tuple(part.casefold() for part in root)),
        )
        kept: list[tuple[str, ...]] = []
        for root in ordered:
            root_cf = tuple(part.casefold() for part in root)
            if any(
                len(root_cf) >= len(existing_cf)
                and root_cf[: len(existing_cf)] == existing_cf
                for existing_cf in (tuple(part.casefold() for part in item) for item in kept)
            ):
                continue
            kept.append(root)
        return kept

    def _stage_mod_archive(
        self,
        archive: zipfile.ZipFile,
        files: list[tuple[tuple[str, ...], zipfile.ZipInfo]],
        root: tuple[str, ...],
        safe_name: str,
        stage_dir: Path,
    ) -> Path:
        target = stage_dir / safe_name
        target.mkdir(parents=True, exist_ok=True)
        target_resolved = target.resolve()
        root_cf = tuple(part.casefold() for part in root)
        for parts, info in files:
            parts_cf = tuple(part.casefold() for part in parts)
            if root_cf:
                if len(parts_cf) < len(root_cf) or parts_cf[: len(root_cf)] != root_cf:
                    continue
                relative = parts[len(root_cf) :]
            else:
                relative = parts
            if not relative:
                continue
            destination = target.joinpath(*relative)
            try:
                destination.resolve().relative_to(target_resolved)
            except (OSError, ValueError) as exc:
                raise InvalidModArchiveError(
                    f"Unsafe member path in archive: {info.filename!r}"
                ) from exc
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, destination.open("wb") as sink:
                shutil.copyfileobj(source, sink)
        return target

    def install_from_zip(self, zip_path: Path, *, overwrite: bool = False) -> list[str]:
        """Install every mod found in a ZIP and return the installed names.

        The archive may contain arbitrary top-level nesting.  A mod is any
        folder containing ``Scripts/main.lua``.  Only that folder is installed.
        If no such folder exists, a root-level ``Scripts/main.lua`` is treated
        as a mod named after the ZIP file.
        """
        zip_path = Path(zip_path)
        if not zip_path.is_file():
            raise FileNotFoundError(zip_path)
        try:
            archive = zipfile.ZipFile(zip_path)
        except (OSError, zipfile.BadZipFile) as exc:
            raise InvalidModArchiveError(f"Invalid ZIP archive: {zip_path.name}") from exc

        with archive:
            files = self._collect_archive_files(archive)
            roots = self._candidate_roots(files)
            if not roots:
                raise InvalidModArchiveError(
                    "Scripts/main.lua was not found in the archive."
                )

            fallback = zip_path.stem
            targets: list[tuple[tuple[str, ...], str]] = []
            used_names: set[str] = set()
            for root in roots:
                raw_name = root[-1] if root else fallback
                safe_name = _safe_folder_name(raw_name, fallback)
                if safe_name.casefold() in used_names:
                    raise InvalidModArchiveError(
                        f"Several mods in the archive share the name {safe_name!r}."
                    )
                used_names.add(safe_name.casefold())
                destination = self.mods_dir / safe_name
                if destination.exists() and not overwrite:
                    raise ModAlreadyExistsError(safe_name)
                targets.append((root, safe_name))

            self.mods_dir.mkdir(parents=True, exist_ok=True)
            stage_dir = Path(tempfile.mkdtemp(prefix=".install-", dir=self.mods_dir))
            backups: list[tuple[Path, Path]] = []
            installed: list[Path] = []
            try:
                staged_targets: list[tuple[Path, Path]] = []
                for root, safe_name in targets:
                    staged = self._stage_mod_archive(archive, files, root, safe_name, stage_dir)
                    if not (staged / "Scripts" / "main.lua").is_file():
                        raise InvalidModArchiveError(
                            f"Scripts/main.lua is missing in the installed mod {safe_name!r}."
                        )
                    staged_targets.append((staged, self.mods_dir / safe_name))

                for staged, destination in staged_targets:
                    if destination.exists():
                        backup = self.mods_dir / f".backup-{uuid.uuid4().hex}-{destination.name}"
                        destination.rename(backup)
                        backups.append((destination, backup))
                    staged.rename(destination)
                    installed.append(destination)
            except Exception:
                for destination in reversed(installed):
                    if destination.exists():
                        shutil.rmtree(destination, ignore_errors=True)
                for destination, backup in reversed(backups):
                    if backup.exists():
                        if destination.exists():
                            shutil.rmtree(destination, ignore_errors=True)
                        backup.rename(destination)
                raise
            else:
                for _destination, backup in backups:
                    shutil.rmtree(backup, ignore_errors=True)
            finally:
                shutil.rmtree(stage_dir, ignore_errors=True)

            return [safe_name for _root, safe_name in targets]
