from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.config import ConfigStore


class UiSmokeTests(unittest.TestCase):
    def _make_game(self, root: Path) -> Path:
        win64 = root / "Win64"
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
        return win64

    def test_main_window_renders_in_english_and_russian(self) -> None:
        try:
            from ui.app import UE4SSModManagerApp, configure_theme
        except Exception as exc:  # pragma: no cover - depends on environment
            self.skipTest(f"customtkinter is unavailable: {exc}")

        cases = (
            (
                "en",
                "● UE4SS detected",
                "Key F1 conflict",
                "Switch to Русский",
            ),
            (
                "ru",
                "● UE4SS обнаружен",
                "Конфликт клавиши F1",
                "Переключить на English",
            ),
        )
        for language, status, conflict, language_button in cases:
            with self.subTest(language=language):
                temporary = tempfile.TemporaryDirectory()
                self.addCleanup(temporary.cleanup)
                config_path = Path(temporary.name) / "config.json"
                try:
                    configure_theme()
                    app = UE4SSModManagerApp(
                        ConfigStore(config_path),
                        auto_steam_scan=False,
                        language=language,
                    )
                except Exception as exc:  # pragma: no cover - headless
                    self.skipTest(f"Tk display is unavailable: {exc}")

                try:
                    app.withdraw()
                    app.update()
                    win64 = self._make_game(Path(temporary.name))
                    app._apply_game_dir(win64, source="test")
                    app.update()
                    self.assertEqual(app._status_label.cget("text"), status)
                    self.assertEqual(len(app._mods), 2)
                    self.assertEqual(len(app._keybind_report.conflicts), 1)
                    self.assertIn(conflict, app._conflict_label.cget("text"))
                    self.assertIn(
                        "ue4ss/Mods", app._chip_labels["mods"].cget("text")
                    )
                    self.assertEqual(
                        app._language_button.cget("text"), language_button
                    )
                finally:
                    try:
                        app.destroy()
                    except Exception:
                        pass

    def test_language_switch_rebuilds_ui_and_persists(self) -> None:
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
                ConfigStore(config_path),
                auto_steam_scan=False,
                language="en",
            )
        except Exception as exc:  # pragma: no cover - headless
            self.skipTest(f"Tk display is unavailable: {exc}")

        try:
            app.withdraw()
            app.update()
            app._set_language("ru")
            app.update()
            self.assertEqual(app._language, "ru")
            self.assertEqual(ConfigStore(config_path).language, "ru")
            self.assertEqual(
                app._language_button.cget("text"), "Переключить на English"
            )
            self.assertEqual(
                app._status_label.cget("text"), "● UE4SS: папка не выбрана"
            )
            self.assertEqual(
                app._footer_label.cget("text"), "Язык интерфейса изменён."
            )

            app._set_language("en")
            app.update()
            self.assertEqual(app._language, "en")
            self.assertEqual(ConfigStore(config_path).language, "en")
            self.assertEqual(
                app._language_button.cget("text"), "Switch to Русский"
            )
            self.assertEqual(
                app._footer_label.cget("text"), "Interface language changed."
            )
        finally:
            try:
                app.destroy()
            except Exception:
                pass

    def test_startup_language_prompt_is_persisted_once(self) -> None:
        try:
            from ui.app import resolve_startup_language
        except Exception as exc:  # pragma: no cover - depends on environment
            self.skipTest(f"customtkinter is unavailable: {exc}")

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "config.json"
            store = ConfigStore(path)
            calls: list[int] = []

            def prompt() -> str:
                calls.append(1)
                return "ru"

            self.assertEqual(
                resolve_startup_language(store, prompt=prompt), "ru"
            )
            self.assertEqual(len(calls), 1)
            self.assertEqual(ConfigStore(path).language, "ru")
            self.assertEqual(
                resolve_startup_language(
                    store, prompt=lambda: self.fail("must not prompt again")
                ),
                "ru",
            )

    def test_format_bytes_localized(self) -> None:
        try:
            from ui.app import format_bytes
        except Exception as exc:  # pragma: no cover - depends on environment
            self.skipTest(f"customtkinter is unavailable: {exc}")
        self.assertEqual(format_bytes(1536, "en"), "1.5 KB")
        self.assertEqual(format_bytes(1536, "ru"), "1.5 КБ")
        self.assertEqual(format_bytes(None, "en"), "?")

    def test_config_store_with_temp_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = ConfigStore(Path(temporary) / "config.json")
            store.set("hello", "world")
            self.assertEqual(ConfigStore(store.path).get("hello"), "world")


if __name__ == "__main__":
    unittest.main()
