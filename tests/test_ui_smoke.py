from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.config import ConfigStore


class UiSmokeTests(unittest.TestCase):
    def test_main_window_renders_conflict(self) -> None:
        try:
            from ui.app import UE4SSModManagerApp, configure_theme
        except Exception as exc:  # pragma: no cover - depends on environment
            self.skipTest(f"customtkinter is unavailable: {exc}")

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        config_path = Path(temporary.name) / "config.json"
        try:
            configure_theme()
            app = UE4SSModManagerApp(
                ConfigStore(config_path), auto_steam_scan=False
            )
        except Exception as exc:  # pragma: no cover - headless environments
            self.skipTest(f"Tk display is unavailable: {exc}")

        try:
            app.withdraw()
            app.update()
            win64 = Path(temporary.name) / "Win64"
            mods = win64 / "ue4ss" / "Mods"
            (win64 / "ue4ss").mkdir(parents=True)
            (win64 / "Game-Win64-Shipping.exe").write_bytes(b"exe")
            (win64 / "dwmapi.dll").write_bytes(b"proxy")
            (win64 / "ue4ss" / "UE4SS.dll").write_bytes(b"dll")
            (win64 / "ue4ss" / "UE4SS-settings.ini").write_text(
                "[General]\nbUseUObjectArrayCache = false\n", encoding="utf-8"
            )
            (mods / "ModA" / "Scripts").mkdir(parents=True)
            (mods / "ModB" / "Scripts").mkdir(parents=True)
            (mods / "mods.txt").write_text("ModA : 1\nModB : 1\n", encoding="utf-8")
            lua = "RegisterKeyBind(Key.F1, function() end)\n"
            (mods / "ModA" / "Scripts" / "main.lua").write_text(lua, encoding="utf-8")
            (mods / "ModB" / "Scripts" / "main.lua").write_text(lua, encoding="utf-8")

            app._apply_game_dir(win64, source="test")
            app.update()
            self.assertTrue(app._status_label.cget("text").startswith("● UE4SS"))
            self.assertEqual(len(app._mods), 2)
            self.assertEqual(len(app._keybind_report.conflicts), 1)
            self.assertIn("Конфликт клавиши F1", app._conflict_label.cget("text"))
            self.assertIn("ue4ss/Mods", app._chip_labels["mods"].cget("text"))
        finally:
            try:
                app.destroy()
            except Exception:
                pass

    def test_config_store_with_temp_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = ConfigStore(Path(temporary) / "config.json")
            store.set("hello", "world")
            self.assertEqual(ConfigStore(store.path).get("hello"), "world")


if __name__ == "__main__":
    unittest.main()
