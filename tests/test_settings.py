from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.settings import UE4SSSettings


class SettingsTests(unittest.TestCase):
    def test_toggle_creates_backup_once_and_preserves_formatting(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            ini = Path(temporary) / "UE4SS-settings.ini"
            original = (
                "[General]\r\n"
                "; keep this comment\r\n"
                "EnableAutoReloadingLuaMods = 0\r\n"
                "bUseUObjectArrayCache = false ; cache comment\r\n"
                "OtherOption = 42\r\n"
            )
            ini.write_bytes(original.encode("utf-8"))
            settings = UE4SSSettings(ini)
            self.assertFalse(settings.read_bool("bUseUObjectArrayCache"))
            first = settings.set_bool("bUseUObjectArrayCache", True)
            self.assertTrue(first.changed)
            self.assertTrue(first.backup_created)
            self.assertEqual(
                ini.read_bytes().decode("utf-8"),
                original.replace(
                    "bUseUObjectArrayCache = false ; cache comment",
                    "bUseUObjectArrayCache = true ; cache comment",
                ),
            )
            backup = ini.with_name("UE4SS-settings.ini.bak")
            self.assertEqual(backup.read_bytes(), original.encode("utf-8"))

            second = settings.set_bool("EnableAutoReloadingLuaMods", True)
            self.assertTrue(second.changed)
            self.assertFalse(second.backup_created)
            self.assertEqual(
                backup.read_bytes(), original.encode("utf-8")
            )
            self.assertTrue(settings.read_bool("EnableAutoReloadingLuaMods"))
            self.assertTrue(settings.read_bool("bUseUObjectArrayCache"))

    def test_missing_option_is_inserted_into_general_section(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            ini = Path(temporary) / "UE4SS-settings.ini"
            ini.write_text(
                "[Overrides]\nModsFolderPath =\n\n[General]\nOther = 1\n\n[Debug]\nX = 1\n",
                encoding="utf-8",
            )
            settings = UE4SSSettings(ini)
            result = settings.set_bool(
                "EnableAutoReloadingLuaMods", True, true_token="1", false_token="0"
            )
            self.assertTrue(result.changed)
            text = ini.read_text(encoding="utf-8")
            self.assertIn(
                "[General]\nOther = 1\nEnableAutoReloadingLuaMods = 1\n\n[Debug]",
                text,
            )

    def test_same_value_is_not_rewritten(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            ini = Path(temporary) / "UE4SS-settings.ini"
            ini.write_text("[General]\nEnableAutoReloadingLuaMods = 1\n", encoding="utf-8")
            before = ini.stat().st_mtime_ns
            result = UE4SSSettings(ini).set_bool(
                "EnableAutoReloadingLuaMods", True, true_token="1", false_token="0"
            )
            self.assertFalse(result.changed)
            self.assertFalse(result.backup_created)
            self.assertEqual(ini.stat().st_mtime_ns, before)
            self.assertFalse((ini.parent / "UE4SS-settings.ini.bak").exists())


if __name__ == "__main__":
    unittest.main()
