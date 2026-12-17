"""Game/UE4SS detection and Steam library discovery."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

try:  # pragma: no cover - the application is Windows-only in practice
    import winreg
except ImportError:  # pragma: no cover
    winreg = None  # type: ignore[assignment]


_PRUNE_DIRS = {
    "content",
    "saved",
    "engine",
    "config",
    "paks",
    "d3d12",
    "movies",
    "audio",
    "localization",
    "plugins",
    "intermediate",
    "deriveddatacache",
    "shadercache",
}


def find_child_ci(parent: Path, name: str) -> Path | None:
    """Find a child by name case-insensitively (works on any filesystem)."""
    if not parent.is_dir():
        return None
    direct = parent / name
    if direct.exists():
        return direct
    wanted = name.casefold()
    try:
        for child in parent.iterdir():
            if child.name.casefold() == wanted:
                return child
    except OSError:
        return None
    return None


def shipping_executables(game_dir: Path) -> list[Path]:
    """Return ``*-Win64-Shipping.exe`` files directly inside *game_dir*."""
    if not game_dir.is_dir():
        return []
    try:
        return sorted(
            (
                entry
                for entry in game_dir.iterdir()
                if entry.is_file()
                and entry.name.casefold().endswith("-win64-shipping.exe")
            ),
            key=lambda item: item.name.casefold(),
        )
    except OSError:
        return []


def ue4ss_dir_for(game_dir: Path) -> Path | None:
    found = find_child_ci(game_dir, "ue4ss")
    return found if found is not None and found.is_dir() else None


def mods_dir_for(game_dir: Path) -> Path | None:
    ue4ss_dir = ue4ss_dir_for(game_dir)
    if ue4ss_dir is None:
        return None
    found = find_child_ci(ue4ss_dir, "Mods")
    return found if found is not None and found.is_dir() else None


def settings_path_for(game_dir: Path) -> Path | None:
    ue4ss_dir = ue4ss_dir_for(game_dir)
    if ue4ss_dir is None:
        return None
    found = find_child_ci(ue4ss_dir, "UE4SS-settings.ini")
    return found if found is not None and found.is_file() else None


@dataclass(frozen=True)
class UE4SSStatus:
    """A snapshot of the files that make up a UE4SS installation."""

    game_dir: Path
    exe_found: bool
    ue4ss_dir: bool
    mods_dir: bool
    dwmapi: bool
    ue4ss_dll: bool
    shipping_executables: tuple[Path, ...] = ()

    @property
    def detected(self) -> bool:
        """True when the core UE4SS files and the Mods folder are present."""
        return self.mods_dir and (self.dwmapi or self.ue4ss_dll)

    @property
    def fully_detected(self) -> bool:
        return self.exe_found and self.detected


def detect_ue4ss(game_dir: Path) -> UE4SSStatus:
    game_dir = Path(game_dir)
    exes = tuple(shipping_executables(game_dir))
    ue4ss_dir = ue4ss_dir_for(game_dir)
    mods_dir = mods_dir_for(game_dir)
    dwmapi_path = find_child_ci(game_dir, "dwmapi.dll")
    dwmapi = bool(dwmapi_path and dwmapi_path.is_file())
    dll_paths = []
    if ue4ss_dir is not None:
        dll_paths.append(find_child_ci(ue4ss_dir, "UE4SS.dll"))
    dll_paths.append(find_child_ci(game_dir, "UE4SS.dll"))
    ue4ss_dll = any(path is not None and path.is_file() for path in dll_paths)
    return UE4SSStatus(
        game_dir=game_dir,
        exe_found=bool(exes),
        ue4ss_dir=ue4ss_dir is not None,
        mods_dir=mods_dir is not None,
        dwmapi=dwmapi,
        ue4ss_dll=ue4ss_dll,
        shipping_executables=exes,
    )


def is_win64_like(path: Path) -> bool:
    """Loose check used by the folder picker and Steam scanner."""
    if not path.is_dir():
        return False
    if path.name.casefold() == "win64":
        return True
    if shipping_executables(path):
        return True
    return ue4ss_dir_for(path) is not None


def _win64_candidates(game_root: Path) -> list[Path]:
    """Find Win64 folders inside a game root without walking huge trees."""
    if not game_root.is_dir():
        return []
    candidates: list[Path] = []
    seen: set[str] = set()

    def add(candidate: Path) -> None:
        try:
            if not candidate.is_dir():
                return
            key = os.path.normcase(str(candidate.resolve()))
        except OSError:
            return
        if key not in seen:
            seen.add(key)
            candidates.append(candidate)

    if is_win64_like(game_root):
        add(game_root)

    try:
        for dirpath, dirnames, _filenames in os.walk(game_root, topdown=True):
            current = Path(dirpath)
            try:
                depth = len(current.relative_to(game_root).parts)
            except ValueError:
                dirnames[:] = []
                continue

            # Add Win64 directories one level below the current directory.
            for dirname in list(dirnames):
                if dirname.casefold() == "win64":
                    add(current / dirname)
                    dirnames.remove(dirname)

            # Don't descend into huge asset folders or below four levels.
            if depth >= 4:
                dirnames[:] = []
            else:
                dirnames[:] = [
                    name for name in dirnames if name.casefold() not in _PRUNE_DIRS
                ]
    except OSError:
        pass
    return candidates


def find_win64_folder(path: Path) -> Path | None:
    """Resolve a manually picked folder to its Win64 game directory.

    The user may pick the Win64 folder itself or the game root above it.  If
    there is exactly one plausible Win64 folder, it is returned.
    """
    path = Path(path)
    if is_win64_like(path):
        return path
    candidates = _win64_candidates(path)
    if len(candidates) == 1:
        return candidates[0]
    return None


def parse_library_folders(vdf_path: Path) -> list[Path]:
    """Parse Steam's ``libraryfolders.vdf`` and return library root paths."""
    try:
        text = Path(vdf_path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []

    paths: list[Path] = []
    seen: set[str] = set()
    path_re = re.compile(r'^\s*"path"\s+"((?:\\.|[^"\\])*)"', re.IGNORECASE)
    legacy_re = re.compile(r'^\s*"\d+"\s+"((?:\\.|[^"\\])*)"')
    for line in text.splitlines():
        match = path_re.match(line) or legacy_re.match(line)
        if not match:
            continue
        raw = match.group(1).replace("\\\\", "\\")
        if not raw:
            continue
        library = Path(raw)
        key = os.path.normcase(str(library))
        if key not in seen:
            seen.add(key)
            paths.append(library)
    return paths


def _registry_steam_root() -> Path | None:
    if winreg is None:  # pragma: no cover
        return None
    candidates = (
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
    )
    for hive, subkey, value_name in candidates:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                value, _value_type = winreg.QueryValueEx(key, value_name)
        except OSError:
            continue
        if isinstance(value, str) and value.strip():
            root = Path(value.replace("/", "\\"))
            if root.is_dir():
                return root
    return None


def discover_steam_libraries() -> list[Path]:
    """Return existing Steam library roots, including the Steam root itself."""
    steam_root = _registry_steam_root()
    if steam_root is None:
        return []
    libraries = [steam_root]
    libraries.extend(parse_library_folders(steam_root / "steamapps" / "libraryfolders.vdf"))

    result: list[Path] = []
    seen: set[str] = set()
    for library in libraries:
        try:
            key = os.path.normcase(str(library.resolve()))
        except OSError:
            key = os.path.normcase(str(library))
        if key not in seen and library.is_dir():
            seen.add(key)
            result.append(library)
    return result


def discover_ue4ss_games_in_libraries(libraries: list[Path]) -> list[Path]:
    """Find UE4SS-enabled Steam games in the supplied library roots."""
    found: list[Path] = []
    seen: set[str] = set()
    for library in libraries:
        common = library / "steamapps" / "common"
        if not common.is_dir():
            continue
        try:
            games = sorted(common.iterdir(), key=lambda item: item.name.casefold())
        except OSError:
            continue
        for game in games:
            if not game.is_dir():
                continue
            for candidate in _win64_candidates(game):
                status = detect_ue4ss(candidate)
                if not (status.exe_found and status.detected):
                    continue
                try:
                    key = os.path.normcase(str(candidate.resolve()))
                except OSError:
                    key = os.path.normcase(str(candidate))
                if key not in seen:
                    seen.add(key)
                    found.append(candidate)
    return found


def discover_steam_ue4ss_games() -> list[Path]:
    """High-level Steam scan: registry -> libraries -> UE4SS game folders."""
    return discover_ue4ss_games_in_libraries(discover_steam_libraries())
