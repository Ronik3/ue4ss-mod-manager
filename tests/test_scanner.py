from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.scanner import (
    detect_ue4ss,
    discover_ue4ss_games_in_libraries,
    find_win64_folder,
    parse_library_folders,
    settings_path_for,
)


def make_win64(root: Path, *, ue4ss: bool = True) -> Path:
    win64 = root / "Game" / "Binaries" / "Win64"
    win64.mkdir(parents=True, exist_ok=True)
    (win64 / "Game-Win64-Shipping.exe").write_bytes(b"exe")
    if ue4ss:
        (win64 / "ue4ss" / "Mods").mkdir(parents=True, exist_ok=True)
        (win64 / "ue4ss" / "UE4SS.dll").write_bytes(b"dll")
        (win64 / "ue4ss" / "UE4SS-settings.ini").write_text(
            "[General]\n", encoding="utf-8"
        )
        (win64 / "dwmapi.dll").write_bytes(b"proxy")
    return win64


class ScannerTests(unittest.TestCase):
    def test_detect_ue4ss_and_settings(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            win64 = make_win64(root)
            status = detect_ue4ss(win64)
            self.assertTrue(status.fully_detected)
            self.assertTrue(status.dwmapi)
            self.assertTrue(status.ue4ss_dll)
            self.assertTrue(status.mods_dir)
            self.assertIsNotNone(settings_path_for(win64))

    def test_detect_missing_ue4ss(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            win64 = make_win64(root, ue4ss=False)
            status = detect_ue4ss(win64)
            self.assertFalse(status.detected)
            self.assertTrue(status.exe_found)
            self.assertFalse(status.mods_dir)

    def test_find_win64_from_game_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            win64 = make_win64(root)
            self.assertEqual(find_win64_folder(root / "Game"), win64)
            self.assertEqual(find_win64_folder(win64), win64)

    def test_parse_library_folders_modern_and_legacy(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            vdf = Path(temporary) / "libraryfolders.vdf"
            vdf.write_text(
                '"libraryfolders"\n{\n'
                '\t"0"\n\t{\n\t\t"path"\t\t"D:\\\\SteamLibrary"\n\t}\n'
                '\t"1"\n\t{\n\t\t"path"\t\t"E:\\\\Games\\\\Steam"\n\t}\n'
                '\t"2"\t\t"F:\\\\LegacySteam"\n'
                "}\n",
                encoding="utf-8",
            )
            self.assertEqual(
                parse_library_folders(vdf),
                [Path("D:\\SteamLibrary"), Path("E:\\Games\\Steam"), Path("F:\\LegacySteam")],
            )

    def test_discover_games_in_libraries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            library = Path(temporary)
            game_a = make_win64(library / "steamapps" / "common" / "GameA")
            make_win64(library / "steamapps" / "common" / "GameB", ue4ss=False)
            found = discover_ue4ss_games_in_libraries([library])
            self.assertEqual(found, [game_a])


if __name__ == "__main__":
    unittest.main()
