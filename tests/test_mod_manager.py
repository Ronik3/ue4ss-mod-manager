from __future__ import annotations

import tempfile
import unittest
import zipfile
from pathlib import Path

from core.mod_manager import (
    InvalidModArchiveError,
    ModAlreadyExistsError,
    ModManager,
)


def make_mods_dir(root: Path) -> Path:
    mods = root / "ue4ss" / "Mods"
    for name in ("A", "B", "shared"):
        (mods / name / "Scripts").mkdir(parents=True, exist_ok=True)
    (mods / "A" / "Scripts" / "main.lua").write_text("-- A", encoding="utf-8")
    (mods / "B" / "Scripts" / "main.lua").write_text("-- B", encoding="utf-8")
    (mods / "mods.txt").write_bytes(
        b"; header\r\nA : 1\r\nB : 0 ; keep this comment\r\nKeybinds : 1\r\n"
    )
    return mods


class ModManagerTests(unittest.TestCase):
    def test_list_ignores_service_folders_and_honours_flags(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            mods = make_mods_dir(Path(temporary))
            manager = ModManager(mods)
            entries = {mod.name: mod.enabled for mod in manager.list_mods()}
            self.assertEqual(entries, {"A": True, "B": False})

    def test_toggle_updates_both_sources_and_preserves_formatting(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            mods = make_mods_dir(Path(temporary))
            manager = ModManager(mods)
            manager.set_enabled("B", True)
            self.assertTrue((mods / "B" / "enabled.txt").is_file())
            expected = (
                b"; header\r\nA : 1\r\nB : 1 ; keep this comment\r\nKeybinds : 1\r\n"
            )
            self.assertEqual((mods / "mods.txt").read_bytes(), expected)

            manager.set_enabled("A", False)
            self.assertFalse((mods / "A" / "enabled.txt").exists())
            self.assertIn(b"A : 0", (mods / "mods.txt").read_bytes())

    def test_enabled_marker_counts_even_without_mods_txt_entry(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            mods = make_mods_dir(Path(temporary))
            (mods / "B" / "enabled.txt").touch()
            manager = ModManager(mods)
            self.assertTrue(manager.get_mod("B").enabled)  # type: ignore[union-attr]

    def test_toggle_works_without_mods_txt(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            mods = make_mods_dir(Path(temporary))
            (mods / "mods.txt").unlink()
            manager = ModManager(mods)
            manager.set_enabled("B", True)
            self.assertTrue((mods / "B" / "enabled.txt").is_file())

    def test_install_nested_zip_finds_scripts_main(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mods = make_mods_dir(root)
            archive = root / "SomeMod.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("Outer/MyMod/Scripts/main.lua", "print('ok')")
                zf.writestr("Outer/MyMod/README.md", "readme")
                zf.writestr("Outer/MyMod/Data/data.bin", b"\x00\x01")
                zf.writestr("Outer/Other/readme.txt", "ignore me")
            installed = ModManager(mods).install_from_zip(archive)
            self.assertEqual(installed, ["MyMod"])
            mod_dir = mods / "MyMod"
            self.assertEqual(
                (mod_dir / "Scripts" / "main.lua").read_text(encoding="utf-8"),
                "print('ok')",
            )
            self.assertTrue((mod_dir / "README.md").is_file())
            self.assertTrue((mod_dir / "Data" / "data.bin").is_file())
            self.assertFalse((mod_dir / "Other").exists())

    def test_install_flat_zip_uses_archive_name(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mods = make_mods_dir(root)
            archive = root / "FlatMod.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("Scripts/main.lua", "print('flat')")
                zf.writestr("README.md", "flat")
            self.assertEqual(ModManager(mods).install_from_zip(archive), ["FlatMod"])
            self.assertTrue((mods / "FlatMod" / "Scripts" / "main.lua").is_file())

    def test_install_multiple_mods_from_one_zip(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mods = make_mods_dir(root)
            archive = root / "Pack.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("Pack/One/Scripts/main.lua", "print(1)")
                zf.writestr("Pack/Two/Scripts/main.lua", "print(2)")
            installed = ModManager(mods).install_from_zip(archive)
            self.assertEqual(installed, ["One", "Two"])
            self.assertTrue((mods / "One" / "Scripts" / "main.lua").is_file())
            self.assertTrue((mods / "Two" / "Scripts" / "main.lua").is_file())

    def test_invalid_archive_does_not_install(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mods = make_mods_dir(root)
            archive = root / "NoMain.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("MyMod/readme.txt", "no lua")
            with self.assertRaises(InvalidModArchiveError):
                ModManager(mods).install_from_zip(archive)
            self.assertFalse((mods / "NoMain").exists())

    def test_zip_traversal_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mods = make_mods_dir(root)
            archive = root / "Evil.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("../evil.txt", "nope")
                zf.writestr("MyMod/Scripts/main.lua", "print(1)")
            with self.assertRaises(InvalidModArchiveError):
                ModManager(mods).install_from_zip(archive)
            self.assertFalse((root / "evil.txt").exists())

    def test_existing_mod_requires_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mods = make_mods_dir(root)
            archive = root / "MyMod.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("MyMod/Scripts/main.lua", "new")
            manager = ModManager(mods)
            self.assertEqual(manager.install_from_zip(archive), ["MyMod"])
            with self.assertRaises(ModAlreadyExistsError) as context:
                manager.install_from_zip(archive)
            self.assertEqual(context.exception.mod_name, "MyMod")
            self.assertEqual(manager.install_from_zip(archive, overwrite=True), ["MyMod"])

    def test_delete_removes_mod_and_mods_txt_entry(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            mods = make_mods_dir(Path(temporary))
            (mods / "MyMod" / "Scripts").mkdir(parents=True)
            with (mods / "mods.txt").open("ab") as handle:
                handle.write(b"MyMod : 1\r\n")
            manager = ModManager(mods)
            manager.delete_mod("MyMod")
            self.assertFalse((mods / "MyMod").exists())
            self.assertEqual(
                (mods / "mods.txt").read_bytes(),
                b"; header\r\nA : 1\r\nB : 0 ; keep this comment\r\nKeybinds : 1\r\n",
            )


if __name__ == "__main__":
    unittest.main()
