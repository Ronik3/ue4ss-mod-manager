"""Download and install the latest official UE4SS release from GitHub."""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import threading
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import __version__
from .i18n import DEFAULT_LANGUAGE, translate

API_URL = "https://api.github.com/repos/UE4SS-RE/RE-UE4SS/releases/latest"
USER_AGENT = f"UE4SS-Mod-Manager/{__version__}"
CHUNK_SIZE = 128 * 1024
_RELEASE_ASSET_RE = re.compile(r"^UE4SS_v.*\.zip$", re.IGNORECASE)


class UE4SSUpdateError(Exception):
    """User-facing updater error."""


class DownloadCancelled(UE4SSUpdateError):
    """Raised when a running download is cancelled."""


@dataclass(frozen=True)
class ReleaseAsset:
    name: str
    download_url: str
    size: int = 0


@dataclass(frozen=True)
class ReleaseInfo:
    tag_name: str
    assets: tuple[ReleaseAsset, ...]
    html_url: str = ""
    name: str = ""


@dataclass(frozen=True)
class UpdateResult:
    version: str
    asset_name: str
    files_written: int
    mod_files_skipped: int
    archive_size: int = 0


ProgressCallback = Callable[[int, int | None], None]
StatusCallback = Callable[[str], None]
CancelEvent = threading.Event | None


def fetch_latest_release(
    *,
    timeout: float = 25.0,
    api_url: str = API_URL,
    language: str = DEFAULT_LANGUAGE,
) -> ReleaseInfo:
    request = urllib.request.Request(
        api_url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            body = json.loads(exc.read().decode("utf-8"))
            detail = str(body.get("message", ""))
        except (OSError, ValueError):
            pass
        suffix = f": {detail}" if detail else ""
        raise UE4SSUpdateError(
            translate(
                language, "updater.http_error", code=exc.code, suffix=suffix
            )
        ) from exc
    except urllib.error.URLError as exc:
        raise UE4SSUpdateError(
            translate(language, "updater.connection_error", reason=exc.reason)
        ) from exc
    except (TimeoutError, OSError, ValueError) as exc:
        raise UE4SSUpdateError(
            translate(language, "updater.release_data_error", error=exc)
        ) from exc

    assets = []
    for item in payload.get("assets", []):
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", ""))
        url = str(item.get("browser_download_url", ""))
        if name and url:
            assets.append(
                ReleaseAsset(
                    name=name,
                    download_url=url,
                    size=int(item.get("size") or 0),
                )
            )
    return ReleaseInfo(
        tag_name=str(payload.get("tag_name", "")),
        assets=tuple(assets),
        html_url=str(payload.get("html_url", "")),
        name=str(payload.get("name", "")),
    )


def _version_key(asset_name: str) -> tuple[int, ...]:
    match = re.search(r"ue4ss_v(\d+(?:\.\d+)*)", asset_name, re.IGNORECASE)
    if not match:
        return ()
    try:
        return tuple(int(part) for part in match.group(1).split("."))
    except ValueError:
        return ()


def select_release_asset(
    release: ReleaseInfo, *, language: str = DEFAULT_LANGUAGE
) -> ReleaseAsset:
    """Pick the normal ``UE4SS_v*.zip`` asset, never zDEV/PDB builds."""
    candidates: list[ReleaseAsset] = []
    for asset in release.assets:
        name = asset.name.strip()
        lowered = name.casefold()
        if not _RELEASE_ASSET_RE.fullmatch(name):
            continue
        if "zdev" in lowered or "pdb" in lowered:
            continue
        candidates.append(asset)
    if not candidates:
        available = ", ".join(asset.name for asset in release.assets) or translate(
            language, "updater.no_assets"
        )
        raise UE4SSUpdateError(
            translate(
                language, "updater.no_standard_asset", available=available
            )
        )
    return max(candidates, key=lambda asset: (_version_key(asset.name), asset.name))


def download_file(
    url: str,
    destination: Path,
    *,
    progress_callback: ProgressCallback | None = None,
    cancel_event: CancelEvent = None,
    timeout: float = 30.0,
    expected_size: int | None = None,
    chunk_size: int = CHUNK_SIZE,
    language: str = DEFAULT_LANGUAGE,
) -> int:
    """Stream *url* into *destination*, reporting bytes downloaded."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/octet-stream"},
    )
    existed = destination.exists()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            header_length = response.headers.get("Content-Length")
            total: int | None = None
            if header_length and header_length.isdigit():
                total = int(header_length)
            elif expected_size and expected_size > 0:
                total = int(expected_size)
            downloaded = 0
            with destination.open("wb") as sink:
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise DownloadCancelled(
                            translate(language, "updater.download_cancelled")
                        )
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    sink.write(chunk)
                    downloaded += len(chunk)
                    if progress_callback is not None:
                        progress_callback(downloaded, total)
            if total is not None and downloaded != total:
                raise UE4SSUpdateError(
                    translate(
                        language,
                        "updater.download_incomplete",
                        downloaded=downloaded,
                        total=total,
                    )
                )
            return downloaded
    except urllib.error.HTTPError as exc:
        raise UE4SSUpdateError(
            translate(language, "updater.download_http_error", code=exc.code)
        ) from exc
    except urllib.error.URLError as exc:
        raise UE4SSUpdateError(
            translate(
                language,
                "updater.download_network_error",
                reason=exc.reason,
            )
        ) from exc
    except Exception:
        if not existed:
            try:
                destination.unlink(missing_ok=True)
            except OSError:
                pass
        raise


def _safe_zip_parts(
    name: str, *, language: str = DEFAULT_LANGUAGE
) -> tuple[str, ...]:
    raw = name.replace("\\", "/")
    parts = tuple(part for part in raw.split("/") if part not in ("", "."))
    if any(part == ".." for part in parts):
        raise UE4SSUpdateError(
            translate(
                language, "updater.unsafe_archive_path", name=repr(name)
            )
        )
    if parts and re.match(r"^[A-Za-z]:$", parts[0]):
        raise UE4SSUpdateError(
            translate(language, "updater.drive_path", name=repr(name))
        )
    return parts


def _payload_prefix(
    files: list[tuple[tuple[str, ...], zipfile.ZipInfo]],
    *,
    language: str = DEFAULT_LANGUAGE,
) -> tuple[str, ...]:
    prefixes: list[tuple[str, ...]] = []
    for parts, _info in files:
        lowered = tuple(part.casefold() for part in parts)
        for index in range(len(lowered) - 1):
            if lowered[index : index + 2] == ("ue4ss", "ue4ss.dll"):
                prefixes.append(parts[:index])
                break
    if not prefixes:
        raise UE4SSUpdateError(
            translate(language, "updater.missing_payload_dll")
        )
    return min(prefixes, key=len)


def extract_ue4ss_archive(
    zip_path: Path,
    win64_dir: Path,
    *,
    version: str = "",
    asset_name: str = "",
    language: str = DEFAULT_LANGUAGE,
) -> UpdateResult:
    """Install a UE4SS ZIP into Win64 without overwriting existing mod files."""
    win64_dir = Path(win64_dir)
    if not win64_dir.is_dir():
        raise UE4SSUpdateError(
            translate(language, "updater.game_folder_missing", path=win64_dir)
        )
    zip_path = Path(zip_path)
    try:
        archive = zipfile.ZipFile(zip_path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise UE4SSUpdateError(
            translate(language, "updater.invalid_zip")
        ) from exc

    with archive:
        raw_files: list[tuple[tuple[str, ...], zipfile.ZipInfo]] = []
        for info in archive.infolist():
            if info.is_dir():
                continue
            parts = _safe_zip_parts(info.filename, language=language)
            if not parts or parts[0] == "__MACOSX":
                continue
            raw_files.append((parts, info))
        prefix = _payload_prefix(raw_files, language=language)
        payload_files: list[tuple[tuple[str, ...], zipfile.ZipInfo]] = []
        for parts, info in raw_files:
            prefix_cf = tuple(part.casefold() for part in prefix)
            parts_cf = tuple(part.casefold() for part in parts)
            if prefix_cf and (
                len(parts_cf) < len(prefix_cf)
                or parts_cf[: len(prefix_cf)] != prefix_cf
            ):
                continue
            relative = parts[len(prefix) :]
            if not relative:
                continue
            payload_files.append((relative, info))
        if not payload_files:
            raise UE4SSUpdateError(
                translate(language, "updater.archive_no_files")
            )

        with tempfile.TemporaryDirectory(prefix="ue4ss-extract-") as temporary:
            payload_root = Path(temporary) / "payload"
            payload_root.mkdir()
            root_resolved = payload_root.resolve()
            for relative, info in payload_files:
                destination = payload_root.joinpath(*relative)
                try:
                    destination.resolve().relative_to(root_resolved)
                except (OSError, ValueError) as exc:
                    raise UE4SSUpdateError(
                        translate(
                            language,
                            "updater.unsafe_archive_path",
                            name=repr(info.filename),
                        )
                    ) from exc
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, destination.open("wb") as sink:
                    shutil.copyfileobj(source, sink)

            if not any(
                path.is_file()
                for path in payload_root.rglob("*")
                if path.name.casefold() == "ue4ss.dll"
            ):
                raise UE4SSUpdateError(
                    translate(language, "updater.dll_missing")
                )

            files_written = 0
            mod_files_skipped = 0
            for source in sorted(payload_root.rglob("*")):
                if not source.is_file():
                    continue
                relative = source.relative_to(payload_root)
                parts = relative.parts
                destination = win64_dir.joinpath(*parts)
                in_mods = (
                    len(parts) >= 3
                    and parts[0].casefold() == "ue4ss"
                    and parts[1].casefold() == "mods"
                )
                if destination.exists():
                    if in_mods:
                        mod_files_skipped += 1
                        continue
                    if destination.is_dir():
                        raise UE4SSUpdateError(
                            translate(
                                language,
                                "updater.file_is_directory",
                                path=relative,
                            )
                        )
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
                files_written += 1

    return UpdateResult(
        version=version,
        asset_name=asset_name or zip_path.name,
        files_written=files_written,
        mod_files_skipped=mod_files_skipped,
        archive_size=zip_path.stat().st_size if zip_path.is_file() else 0,
    )


def install_latest_ue4ss(
    win64_dir: Path,
    *,
    progress_callback: ProgressCallback | None = None,
    status_callback: StatusCallback | None = None,
    cancel_event: CancelEvent = None,
    api_url: str = API_URL,
    timeout: float = 25.0,
    language: str = DEFAULT_LANGUAGE,
) -> UpdateResult:
    """Fetch GitHub's latest release, download it and merge it into Win64."""
    win64_dir = Path(win64_dir)
    if not win64_dir.is_dir():
        raise UE4SSUpdateError(
            translate(language, "updater.game_folder_missing", path=win64_dir)
        )

    def status(message: str) -> None:
        if status_callback is not None:
            status_callback(message)

    def check_cancel() -> None:
        if cancel_event is not None and cancel_event.is_set():
            raise DownloadCancelled(
                translate(language, "updater.operation_cancelled")
            )

    status(translate(language, "updater.status_checking"))
    check_cancel()
    release = fetch_latest_release(
        timeout=timeout, api_url=api_url, language=language
    )
    asset = select_release_asset(release, language=language)
    check_cancel()
    with tempfile.TemporaryDirectory(prefix="ue4ss-update-") as temporary:
        archive_path = Path(temporary) / asset.name
        status(
            translate(
                language, "updater.status_downloading", name=asset.name
            )
        )
        download_file(
            asset.download_url,
            archive_path,
            progress_callback=progress_callback,
            cancel_event=cancel_event,
            timeout=timeout,
            expected_size=asset.size or None,
            language=language,
        )
        check_cancel()
        status(
            translate(
                language, "updater.status_extracting", name=asset.name
            )
        )
        return extract_ue4ss_archive(
            archive_path,
            win64_dir,
            version=release.tag_name,
            asset_name=asset.name,
            language=language,
        )
