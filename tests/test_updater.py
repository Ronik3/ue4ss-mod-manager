from __future__ import annotations

import tempfile
import threading
import unittest
import zipfile
from pathlib import Path

from core.ue4ss_updater import (
    DownloadCancelled,
    ReleaseAsset,
    ReleaseInfo,
    UE4SSUpdateError,
    download_file,
    extract_ue4ss_archive,
    select_release_asset,
)


def make_release_zip(path: Path, prefix: str = "UE4SS_v4.0.0") -> None:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(f"{prefix}/dwmapi.dll", "newproxy")
        zf.writestr(f"{prefix}/ue4ss/UE4SS.dll", "newdll")
        if prefix:
            zf.writestr(f"{prefix}/ue4ss/Mods/mods.txt", "stock")
            zf.writestr(
                f"{prefix}/ue4ss/Mods/UserMod/Scripts/main.lua", "stock-user"
            )
            zf.writestr(
                f"{prefix}/ue4ss/Mods/NewStock/Scripts/main.lua", "new-stock"
            )
        else:
            zf.writestr("ue4ss/Mods/mods.txt", "stock")
            zf.writestr("ue4ss/Mods/UserMod/Scripts/main.lua", "stock-user")
            zf.writestr("ue4ss/Mods/NewStock/Scripts/main.lua", "new-stock")


class ReleaseSelectionTests(unittest.TestCase):
    def test_selects_normal_zip_and_excludes_dev_pdb(self) -> None:
        release = ReleaseInfo(
            tag_name="v4.0.0",
            assets=(
                ReleaseAsset("zDEV-UE4SS_v4.0.0.zip", "https://example/dev"),
                ReleaseAsset("UE4SS_v4.0.0-PDB.zip", "https://example/pdb"),
                ReleaseAsset("UE4SS_v4.0.0.zip", "https://example/normal"),
                ReleaseAsset("zCustomGameConfigs.zip", "https://example/configs"),
            ),
        )
        self.assertEqual(
            select_release_asset(release).name, "UE4SS_v4.0.0.zip"
        )

    def test_selects_highest_standard_version(self) -> None:
        release = ReleaseInfo(
            tag_name="v4.1.0",
            assets=(
                ReleaseAsset("UE4SS_v4.0.0.zip", "https://example/old"),
                ReleaseAsset("UE4SS_v4.1.0.zip", "https://example/new"),
            ),
        )
        self.assertEqual(select_release_asset(release).download_url, "https://example/new")

    def test_no_standard_asset_raises(self) -> None:
        release = ReleaseInfo(
            tag_name="v4.0.0",
            assets=(ReleaseAsset("zDEV-UE4SS_v4.0.0.zip", "https://example/dev"),),
        )
        with self.assertRaises(UE4SSUpdateError):
            select_release_asset(release)


class ExtractionTests(unittest.TestCase):
    def test_extract_preserves_user_mod_files_and_mods_txt(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            win64 = root / "Win64"
            user_mod = win64 / "ue4ss" / "Mods" / "UserMod"
            (user_mod / "Scripts").mkdir(parents=True)
            (user_mod / "Scripts" / "main.lua").write_text("user", encoding="utf-8")
            (win64 / "ue4ss" / "Mods" / "mods.txt").write_text(
                "UserMod : 1\n", encoding="utf-8"
            )
            (win64 / "ue4ss" / "UE4SS.dll").write_text("old", encoding="utf-8")
            archive = root / "UE4SS_v4.0.0.zip"
            make_release_zip(archive)

            result = extract_ue4ss_archive(
                archive, win64, version="v4.0.0", asset_name=archive.name
            )

            self.assertEqual(
                (user_mod / "Scripts" / "main.lua").read_text(encoding="utf-8"),
                "user",
            )
            self.assertEqual(
                (win64 / "ue4ss" / "Mods" / "mods.txt").read_text(encoding="utf-8"),
                "UserMod : 1\n",
            )
            self.assertEqual(
                (win64 / "ue4ss" / "Mods" / "NewStock" / "Scripts" / "main.lua").read_text(
                    encoding="utf-8"
                ),
                "new-stock",
            )
            self.assertEqual((win64 / "dwmapi.dll").read_text(encoding="utf-8"), "newproxy")
            self.assertEqual(
                (win64 / "ue4ss" / "UE4SS.dll").read_text(encoding="utf-8"),
                "newdll",
            )
            self.assertEqual(result.version, "v4.0.0")
            self.assertEqual(result.files_written, 3)
            self.assertEqual(result.mod_files_skipped, 2)

    def test_extract_flat_archive_layout(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            win64 = root / "Win64"
            win64.mkdir()
            archive = root / "UE4SS_v4.0.0.zip"
            make_release_zip(archive, prefix="")
            extract_ue4ss_archive(archive, win64)
            self.assertTrue((win64 / "ue4ss" / "UE4SS.dll").is_file())
            self.assertTrue((win64 / "dwmapi.dll").is_file())

    def test_extract_rejects_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            win64 = root / "Win64"
            win64.mkdir()
            archive = root / "Evil.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("../evil.txt", "no")
                zf.writestr("ue4ss/UE4SS.dll", "dll")
            with self.assertRaises(UE4SSUpdateError):
                extract_ue4ss_archive(archive, win64)
            self.assertFalse((root / "evil.txt").exists())

    def test_extract_rejects_non_ue4ss_zip(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            win64 = root / "Win64"
            win64.mkdir()
            archive = root / "NotUE4SS.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("readme.txt", "nothing")
            with self.assertRaises(UE4SSUpdateError):
                extract_ue4ss_archive(archive, win64)


class DownloadTests(unittest.TestCase):
    def test_download_reports_progress(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.bin"
            payload = bytes(range(256)) * 1024
            source.write_bytes(payload)
            destination = root / "download.bin"
            progress: list[tuple[int, int | None]] = []
            written = download_file(
                source.as_uri(),
                destination,
                progress_callback=lambda done, total: progress.append((done, total)),
                expected_size=len(payload),
                chunk_size=32768,
            )
            self.assertEqual(written, len(payload))
            self.assertEqual(destination.read_bytes(), payload)
            self.assertGreaterEqual(len(progress), 2)
            self.assertEqual(progress[-1][0], len(payload))
            self.assertEqual(progress[-1][1], len(payload))

    def test_download_cancellation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.bin"
            source.write_bytes(b"x" * 1024)
            destination = root / "download.bin"
            cancel = threading.Event()
            cancel.set()
            with self.assertRaises(DownloadCancelled):
                download_file(source.as_uri(), destination, cancel_event=cancel)
            self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
