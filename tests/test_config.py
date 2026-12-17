from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.config import ConfigStore


class ConfigTests(unittest.TestCase):
    def test_game_dir_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "nested" / "config.json"
            store = ConfigStore(path)
            game_dir = Path(temporary) / "Game" / "Binaries" / "Win64"
            store.game_dir = game_dir
            self.assertTrue(path.is_file())
            self.assertEqual(ConfigStore(path).game_dir, game_dir)

    def test_language_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "config.json"
            store = ConfigStore(path)
            self.assertIsNone(store.language)
            store.language = "ru"
            self.assertEqual(ConfigStore(path).language, "ru")
            store.language = "EN"
            self.assertEqual(ConfigStore(path).language, "en")

    def test_corrupt_config_falls_back_to_empty(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "config.json"
            path.write_text("{not valid json", encoding="utf-8")
            store = ConfigStore(path)
            self.assertIsNone(store.game_dir)
            self.assertEqual(store.data, {})


if __name__ == "__main__":
    unittest.main()
