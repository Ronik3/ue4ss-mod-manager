from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.keybind_analyzer import analyze_keybinds, parse_lua_text
from core.mod_manager import ModManager


class KeybindParserTests(unittest.TestCase):
    def test_parses_literals_and_ignores_comments_strings(self) -> None:
        source = """
        RegisterKeyBind(Key.O, function()
        end)
        RegisterKeyBind(Key.O, {ModifierKey.CONTROL, ModifierKey.ALT}, function() end)
        -- RegisterKeyBind(Key.X, function() end)
        --[[ RegisterKeyBind(Key.Y, function() end) ]]
        print("RegisterKeyBind(Key.Z, function() end)")
        local text = [[RegisterKeyBind(Key.Q, function() end)]]
        RegisterKeyBindAsync(Key.K, {ModifierKey.SHIFT}, function() end)
        """
        bindings = parse_lua_text(source, mod="Mod", relative_file="Scripts/main.lua")
        self.assertEqual(
            [(item.key, item.modifiers, item.combo) for item in bindings],
            [
                ("O", (), "O"),
                ("O", ("CONTROL", "ALT"), "CONTROL + ALT + O"),
                ("K", ("SHIFT",), "SHIFT + K"),
            ],
        )
        self.assertTrue(all(item.line > 0 for item in bindings))

    def test_ignores_non_literal_key_and_callbacks(self) -> None:
        source = """
        local keyName = Key.F1
        RegisterKeyBind(Keybinds[keyName], function() end)
        RegisterKeyBind(Key.F2)
        RegisterKeyBind(Key.F3, function() end)
        """
        bindings = parse_lua_text(source, mod="Mod", relative_file="Scripts/main.lua")
        self.assertEqual([(item.key, item.modifiers) for item in bindings], [("F3", ())])

    def test_nested_call_in_callback_is_found(self) -> None:
        source = """
        RegisterKeyBind(Key.F1, function()
            RegisterKeyBind(Key.F2, function() end)
        end)
        """
        bindings = parse_lua_text(source, mod="Mod", relative_file="Scripts/main.lua")
        self.assertEqual({item.key for item in bindings}, {"F1", "F2"})


class KeybindConflictTests(unittest.TestCase):
    def test_conflicts_only_between_enabled_mods(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            mods_dir = Path(temporary) / "ue4ss" / "Mods"
            for name in ("ModA", "ModB", "ModC", "shared"):
                (mods_dir / name / "Scripts").mkdir(parents=True)
            (mods_dir / "mods.txt").write_text(
                "ModA : 1\nModB : 1\nModC : 0\n", encoding="utf-8"
            )
            (mods_dir / "ModA" / "Scripts" / "main.lua").write_text(
                "RegisterKeyBind(Key.F1, function() end)\n"
                "RegisterKeyBind(Key.LAlt, function() end)\n"
                "RegisterKeyBind(Key.LAlt, function() end)\n"
                "RegisterKeyBind(Key.O, {ModifierKey.CONTROL}, function() end)\n",
                encoding="utf-8",
            )
            (mods_dir / "ModB" / "Scripts" / "main.lua").write_text(
                "RegisterKeyBind(Key.LAlt, function() end)\n"
                "RegisterKeyBind(Key.O, {ModifierKey.SHIFT}, function() end)\n",
                encoding="utf-8",
            )
            (mods_dir / "ModC" / "Scripts" / "main.lua").write_text(
                "RegisterKeyBind(Key.F1, function() end)\n", encoding="utf-8"
            )
            manager = ModManager(mods_dir)
            report = analyze_keybinds(manager.list_mods())
            self.assertEqual(report.scanned_mods, ("ModA", "ModB"))
            self.assertEqual(len(report.bindings), 5)
            self.assertEqual(len(report.conflicts), 1)
            conflict = report.conflicts[0]
            self.assertEqual(conflict.combo, "LAlt")
            self.assertEqual(conflict.mods, ("ModA", "ModB"))
            self.assertTrue(report.has_conflicts)

    def test_case_insensitive_key_matching(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            mods_dir = Path(temporary) / "Mods"
            for name in ("One", "Two"):
                (mods_dir / name / "Scripts").mkdir(parents=True)
            (mods_dir / "mods.txt").write_text("One : 1\nTwo : 1\n", encoding="utf-8")
            (mods_dir / "One" / "Scripts" / "main.lua").write_text(
                "RegisterKeyBind(Key.LAlt, function() end)\n", encoding="utf-8"
            )
            (mods_dir / "Two" / "Scripts" / "main.lua").write_text(
                "RegisterKeyBind(Key.lalt, function() end)\n", encoding="utf-8"
            )
            report = analyze_keybinds(ModManager(mods_dir).list_mods())
            self.assertEqual(len(report.conflicts), 1)


if __name__ == "__main__":
    unittest.main()
