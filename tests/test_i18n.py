from __future__ import annotations

import unittest

from core.i18n import (
    DEFAULT_LANGUAGE,
    MESSAGES,
    normalize_language,
    translate,
)
from core.ue4ss_updater import (
    ReleaseAsset,
    ReleaseInfo,
    UE4SSUpdateError,
    select_release_asset,
)


class I18nTests(unittest.TestCase):
    def test_catalogs_have_the_same_keys(self) -> None:
        english = set(MESSAGES["en"])
        russian = set(MESSAGES["ru"])
        self.assertEqual(english, russian)
        self.assertGreater(len(english), 100)

    def test_translate_formats_both_languages(self) -> None:
        self.assertEqual(
            translate("en", "footer.mod_enabled", name="ModA"),
            "Mod “ModA” enabled.",
        )
        self.assertEqual(
            translate("ru", "footer.mod_enabled", name="ModA"),
            "Мод «ModA» включён.",
        )
        self.assertIn(
            "Downloading",
            translate("en", "updater.status_downloading", name="UE4SS.zip"),
        )
        self.assertIn(
            "Скачивание",
            translate("ru", "updater.status_downloading", name="UE4SS.zip"),
        )

    def test_normalize_language_falls_back_to_default(self) -> None:
        self.assertEqual(normalize_language("RU"), "ru")
        self.assertEqual(normalize_language(" en "), "en")
        self.assertEqual(normalize_language("de"), DEFAULT_LANGUAGE)
        self.assertEqual(normalize_language(None), DEFAULT_LANGUAGE)

    def test_unknown_key_returns_key(self) -> None:
        self.assertEqual(translate("en", "missing.key"), "missing.key")

    def test_updater_error_is_localized(self) -> None:
        release = ReleaseInfo(
            tag_name="v4.0.0",
            assets=(ReleaseAsset("zDEV-UE4SS_v4.0.0.zip", "https://example/dev"),),
        )
        with self.assertRaises(UE4SSUpdateError) as english:
            select_release_asset(release, language="en")
        self.assertIn("No regular", str(english.exception))
        with self.assertRaises(UE4SSUpdateError) as russian:
            select_release_asset(release, language="ru")
        self.assertIn("В последнем релизе", str(russian.exception))


if __name__ == "__main__":
    unittest.main()
