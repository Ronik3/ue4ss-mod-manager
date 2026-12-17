"""Main customtkinter window for UE4SS Mod & Keybind Conflict Manager."""

from __future__ import annotations

import os
import queue
import sys
import threading
from pathlib import Path
from tkinter import StringVar, filedialog, messagebox

import customtkinter as ctk

from core import __version__
from core.config import ConfigStore
from core.keybind_analyzer import KeybindReport, analyze_keybinds
from core.mod_manager import (
    InvalidModArchiveError,
    ModAlreadyExistsError,
    ModInfo,
    ModManager,
)
from core.scanner import (
    detect_ue4ss,
    discover_steam_ue4ss_games,
    find_win64_folder,
    mods_dir_for,
    settings_path_for,
)
from core.settings import UE4SSSettings
from core.ue4ss_updater import (
    DownloadCancelled,
    UpdateResult,
    install_latest_ue4ss,
)

APP_BG = "#0b1017"
PANEL_BG = "#121a24"
CARD_BG = "#182230"
CARD_ALT = "#151d29"
BORDER = "#263547"
BORDER_HOVER = "#33465d"
TEXT = "#e7edf5"
MUTED = "#8fa0b5"
ACCENT = "#3b82f6"
ACCENT_HOVER = "#2563eb"
SUCCESS = "#34d399"
SUCCESS_BG = "#10261a"
SUCCESS_BORDER = "#1f5c39"
DANGER = "#f87171"
DANGER_BG = "#2a1519"
DANGER_BORDER = "#7f1d1d"
DANGER_BUTTON = "#7f1d1d"
DANGER_BUTTON_HOVER = "#991b1b"
WARN = "#fbbf24"
INFO_BG = "#141c27"

SETTING_SPECS = (
    (
        "bUseUObjectArrayCache",
        "bUseUObjectArrayCache",
        "Кэш UObjectArray (может скрывать новые объекты).",
        "true",
        "false",
    ),
    (
        "EnableAutoReloadingLuaMods",
        "EnableAutoReloadingLuaMods",
        "Автоперезагрузка Lua-модов при изменении файлов.",
        "1",
        "0",
    ),
)


def format_bytes(value: int | None) -> str:
    if value is None:
        return "?"
    size = float(value)
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if size < 1024 or unit == "ГБ":
            return f"{size:.1f} {unit}" if unit != "Б" else f"{int(size)} {unit}"
        size /= 1024.0
    return f"{size:.1f} ГБ"


class UE4SSModManagerApp(ctk.CTk):
    def __init__(
        self,
        config_store: ConfigStore | None = None,
        *,
        auto_steam_scan: bool = True,
    ) -> None:
        super().__init__()
        self.title(f"UE4SS Mod & Keybind Conflict Manager {__version__}")
        self.geometry("1240x850")
        self.minsize(1040, 760)
        self.configure(fg_color=APP_BG)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.config_store = config_store or ConfigStore()
        self.game_dir: Path | None = None
        self.mod_manager: ModManager | None = None
        self.ue4ss_settings: UE4SSSettings | None = None
        self._mods: list[ModInfo] = []
        self._keybind_report = KeybindReport(bindings=(), conflicts=())
        self._updating = False
        self._steam_scan_running = False
        self._cancel_event = threading.Event()
        self._closing = False
        self._events: queue.Queue[tuple] = queue.Queue()
        self._poll_id: str | None = None
        self._progress_mode = "determinate"
        self._steam_dialog: ctk.CTkToplevel | None = None
        self._settings_switches: dict[str, ctk.CTkSwitch] = {}

        self._init_fonts()
        self._build_header()
        self._build_content()
        self._build_footer()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._load_initial_state()
        self._poll_id = self.after(80, self._drain_events)
        if auto_steam_scan:
            self.after(350, self._auto_steam_scan)

    # --------------------------------------------------------------- theming
    def _init_fonts(self) -> None:
        self.font_title = ctk.CTkFont(family="Segoe UI", size=25, weight="bold")
        self.font_h2 = ctk.CTkFont(family="Segoe UI", size=16, weight="bold")
        self.font_h3 = ctk.CTkFont(family="Segoe UI", size=14, weight="bold")
        self.font_body = ctk.CTkFont(family="Segoe UI", size=13)
        self.font_small = ctk.CTkFont(family="Segoe UI", size=11)
        self.font_mono = ctk.CTkFont(family="Consolas", size=11)

    def _secondary_button(self, parent, **kwargs) -> ctk.CTkButton:
        options = {
            "fg_color": CARD_BG,
            "hover_color": BORDER_HOVER,
            "border_width": 1,
            "border_color": BORDER,
            "text_color": TEXT,
            "font": self.font_body,
            "height": 34,
            "corner_radius": 8,
        }
        options.update(kwargs)
        return ctk.CTkButton(parent, **options)

    # ---------------------------------------------------------------- layout
    def _build_header(self) -> None:
        header = ctk.CTkFrame(
            self,
            fg_color=PANEL_BG,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 10))
        header.grid_columnconfigure(0, weight=1, minsize=420)
        header.grid_columnconfigure(1, weight=0)
        header.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(20, 12), pady=17)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            left,
            text="UE4SS Mod & Keybind Conflict Manager",
            font=self.font_title,
            text_color=TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            left,
            text="Моды, горячие клавиши и обновление UE4SS для Unreal Engine 4/5",
            font=self.font_body,
            text_color=MUTED,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))
        self._path_label = ctk.CTkLabel(
            left,
            text="Папка Win64: не выбрана",
            font=self.font_body,
            text_color=MUTED,
            anchor="w",
            justify="left",
            wraplength=560,
        )
        self._path_label.grid(row=2, column=0, sticky="w", pady=(11, 0))

        self._status_label = ctk.CTkLabel(
            left,
            text="● UE4SS: папка не выбрана",
            font=self.font_h3,
            text_color=MUTED,
            anchor="w",
        )
        self._status_label.grid(row=3, column=0, sticky="w", pady=(12, 0))

        chips = ctk.CTkFrame(left, fg_color="transparent")
        chips.grid(row=4, column=0, sticky="w", pady=(8, 0))
        self._chip_labels: dict[str, ctk.CTkLabel] = {}
        for key, text in (
            ("dwmapi", "dwmapi.dll —"),
            ("ue4ss_dll", "UE4SS.dll —"),
            ("mods", "ue4ss/Mods —"),
        ):
            chip = ctk.CTkFrame(chips, fg_color=CARD_BG, corner_radius=6)
            chip.pack(side="left", padx=(0, 6))
            label = ctk.CTkLabel(
                chip, text=text, font=self.font_small, text_color=MUTED
            )
            label.pack(padx=8, pady=2)
            self._chip_labels[key] = label

        right = ctk.CTkFrame(header, fg_color="transparent")
        right.grid(row=0, column=1, sticky="ne", padx=(10, 20), pady=17)
        right.grid_columnconfigure(0, weight=1)

        self._choose_button = self._secondary_button(
            right,
            text="Выбрать папку Win64",
            width=360,
            command=self._choose_folder,
        )
        self._choose_button.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self._steam_button = self._secondary_button(
            right,
            text="Найти игры Steam",
            width=360,
            command=self._start_steam_scan_from_button,
        )
        self._steam_button.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self._update_button = ctk.CTkButton(
            right,
            text="Установить / Обновить UE4SS (GitHub)",
            width=360,
            height=38,
            corner_radius=8,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            text_color="#ffffff",
            font=self.font_h3,
            command=self._start_update,
        )
        self._update_button.grid(row=2, column=0, sticky="ew")

        self._progress_frame = ctk.CTkFrame(right, fg_color="transparent")
        self._progress_frame.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self._progress_frame.grid_columnconfigure(0, weight=1)
        self._update_progress = ctk.CTkProgressBar(
            self._progress_frame,
            width=360,
            height=8,
            corner_radius=4,
            fg_color=CARD_BG,
            progress_color=ACCENT,
        )
        self._update_progress.set(0)
        self._update_progress.grid(row=0, column=0, sticky="ew")
        self._update_status_label = ctk.CTkLabel(
            self._progress_frame,
            text="",
            font=self.font_small,
            text_color=MUTED,
            anchor="w",
            justify="left",
            wraplength=360,
        )
        self._update_status_label.grid(row=1, column=0, sticky="w", pady=(6, 0))
        self._progress_frame.grid_remove()

    def _build_content(self) -> None:
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 10))
        content.grid_columnconfigure(0, weight=1, uniform="main")
        content.grid_columnconfigure(1, weight=1, uniform="main")
        content.grid_rowconfigure(0, weight=1)

        self._build_mods_panel(content)
        right = ctk.CTkFrame(content, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        banner = ctk.CTkFrame(
            right,
            fg_color=INFO_BG,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
        )
        banner.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        banner.grid_columnconfigure(0, weight=1)
        self._conflict_label = ctk.CTkLabel(
            banner,
            text="",
            font=self.font_body,
            text_color=MUTED,
            anchor="w",
            justify="left",
            wraplength=500,
        )
        self._conflict_label.grid(row=0, column=0, sticky="ew", padx=14, pady=12)

        self._build_keybind_panel(right)
        self._build_settings_panel(right)

    def _build_mods_panel(self, parent) -> None:
        panel = ctk.CTkFrame(
            parent,
            fg_color=PANEL_BG,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)
        self._mods_panel = panel

        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 10))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header, text="Моды", font=self.font_h2, text_color=TEXT
        ).grid(row=0, column=0, sticky="w")
        self._mod_count_label = ctk.CTkLabel(
            header, text="0", font=self.font_body, text_color=MUTED
        )
        self._mod_count_label.grid(row=0, column=1, sticky="e", padx=(0, 10))
        self._install_zip_button = self._secondary_button(
            header,
            text="+ Установить мод из .zip",
            width=190,
            height=32,
            command=self._install_mod_zip,
        )
        self._install_zip_button.grid(row=0, column=2, sticky="e")

        self._mods_scroll = ctk.CTkScrollableFrame(
            panel,
            fg_color=PANEL_BG,
            corner_radius=0,
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=BORDER_HOVER,
            scrollbar_fg_color=PANEL_BG,
        )
        self._mods_scroll.grid(row=1, column=0, sticky="nsew", padx=(10, 4), pady=(0, 10))

    def _build_keybind_panel(self, parent) -> None:
        panel = ctk.CTkFrame(
            parent,
            fg_color=PANEL_BG,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )
        panel.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)
        self._keybind_panel = panel

        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header, text="Горячие клавиши", font=self.font_h2, text_color=TEXT
        ).grid(row=0, column=0, sticky="w")
        self._keybind_count_label = ctk.CTkLabel(
            header, text="0", font=self.font_body, text_color=MUTED
        )
        self._keybind_count_label.grid(row=0, column=1, sticky="e")

        self._keybind_scroll = ctk.CTkScrollableFrame(
            panel,
            fg_color=PANEL_BG,
            corner_radius=0,
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=BORDER_HOVER,
            scrollbar_fg_color=PANEL_BG,
        )
        self._keybind_scroll.grid(
            row=1, column=0, sticky="nsew", padx=(8, 2), pady=(0, 10)
        )
        self._keybind_scroll.grid_columnconfigure(0, weight=2, minsize=125)
        self._keybind_scroll.grid_columnconfigure(1, weight=2, minsize=125)
        self._keybind_scroll.grid_columnconfigure(2, weight=3, minsize=135)

    def _build_settings_panel(self, parent) -> None:
        panel = ctk.CTkFrame(
            parent,
            fg_color=PANEL_BG,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )
        panel.grid(row=2, column=0, sticky="ew")
        panel.grid_columnconfigure(0, weight=1)
        self._settings_panel = panel

        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 2))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header, text="Быстрые настройки UE4SS", font=self.font_h2, text_color=TEXT
        ).grid(row=0, column=0, sticky="w")
        self._open_settings_button = self._secondary_button(
            header,
            text="Открыть ini",
            width=100,
            height=28,
            command=self._open_settings_file,
        )
        self._open_settings_button.grid(row=0, column=1, sticky="e")

        self._settings_status_label = ctk.CTkLabel(
            panel,
            text="UE4SS-settings.ini не найден.",
            font=self.font_small,
            text_color=MUTED,
            anchor="w",
        )
        self._settings_status_label.grid(
            row=1, column=0, sticky="w", padx=16, pady=(0, 4)
        )

        for index, (key, title, description, true_token, false_token) in enumerate(
            SETTING_SPECS, start=2
        ):
            row = ctk.CTkFrame(panel, fg_color="transparent")
            row.grid(row=index, column=0, sticky="ew", padx=16, pady=(6, 0))
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                row,
                text=title,
                font=self.font_h3,
                text_color=TEXT,
                anchor="w",
            ).grid(row=0, column=0, sticky="w")
            ctk.CTkLabel(
                row,
                text=description,
                font=self.font_small,
                text_color=MUTED,
                anchor="w",
                justify="left",
                wraplength=350,
            ).grid(row=1, column=0, sticky="w", pady=(1, 0))
            switch = ctk.CTkSwitch(
                row,
                text="",
                width=46,
                switch_width=40,
                switch_height=20,
                fg_color="#334155",
                progress_color=ACCENT,
                button_color=TEXT,
                button_hover_color="#cbd5e1",
            )
            switch.grid(row=0, column=1, rowspan=2, sticky="e", padx=(10, 0))
            switch.configure(
                command=lambda name=key, sw=switch, t=true_token, f=false_token: (
                    self._on_toggle_setting(name, sw, t, f)
                )
            )
            self._settings_switches[key] = switch

        self._settings_note = ctk.CTkLabel(
            panel,
            text="Перед первой правкой создаётся резервная копия UE4SS-settings.ini.bak.",
            font=self.font_small,
            text_color=MUTED,
            anchor="w",
            wraplength=500,
        )
        self._settings_note.grid(
            row=2 + len(SETTING_SPECS), column=0, sticky="w", padx=16, pady=(10, 13)
        )

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 12))
        self._footer_label = ctk.CTkLabel(
            footer,
            text="Готово",
            font=self.font_small,
            text_color=MUTED,
            anchor="w",
        )
        self._footer_label.pack(side="left")

    # -------------------------------------------------------------- state
    def _load_initial_state(self) -> None:
        saved = self.config_store.game_dir
        if saved is None:
            self._clear_game_dir()
            self._set_footer(
                "Выберите папку Win64 или найдите игру Steam с установленным UE4SS."
            )
            return
        if not saved.is_dir():
            self._clear_game_dir()
            self._set_footer(f"Сохранённая папка не найдена: {saved}", "error")
            return
        resolved = find_win64_folder(saved) or saved
        self._apply_game_dir(resolved, source="config", persist=False)

    def _apply_game_dir(
        self,
        path: Path | None,
        *,
        source: str = "",
        persist: bool = True,
    ) -> None:
        if self._updating:
            return
        self.game_dir = Path(path) if path is not None else None
        if self.game_dir is not None:
            if persist:
                try:
                    self.config_store.game_dir = self.game_dir
                except OSError as exc:
                    self._set_footer(f"Не удалось сохранить config.json: {exc}", "error")
            mods_dir = mods_dir_for(self.game_dir)
            self.mod_manager = ModManager(mods_dir) if mods_dir is not None else None
            settings_path = settings_path_for(self.game_dir)
            self.ue4ss_settings = (
                UE4SSSettings(settings_path) if settings_path is not None else None
            )
        else:
            self.mod_manager = None
            self.ue4ss_settings = None

        self._refresh_all()
        if source == "Steam":
            self._set_footer(f"Найдена игра Steam с UE4SS: {self.game_dir}", "success")
        elif source == "Выбор папки":
            self._set_footer(f"Выбрана папка Win64: {self.game_dir}", "success")
        elif source == "config":
            self._set_footer(f"Загружена последняя папка: {self.game_dir}")

    def _clear_game_dir(self) -> None:
        self._apply_game_dir(None, persist=False)

    def _choose_folder(self) -> None:
        if self._updating:
            return
        initial = str(self.game_dir or Path.home())
        chosen = filedialog.askdirectory(
            title="Выберите папку Win64 игры",
            initialdir=initial,
            mustexist=True,
            parent=self,
        )
        if not chosen:
            return
        selected = Path(chosen)
        resolved = find_win64_folder(selected)
        if resolved is None:
            messagebox.showwarning(
                "Папка не подходит",
                "Выберите папку Win64, где лежит *-Win64-Shipping.exe, "
                "или корень игры, внутри которого есть такая папка.",
                parent=self,
            )
            return
        self._apply_game_dir(resolved, source="Выбор папки")

    # ---------------------------------------------------------- Steam scan
    def _auto_steam_scan(self) -> None:
        if not self._closing and self.game_dir is None:
            self._start_steam_scan(show_dialog=False, startup=True)

    def _start_steam_scan_from_button(self) -> None:
        self._start_steam_scan(show_dialog=True, startup=False)

    def _start_steam_scan(self, *, show_dialog: bool, startup: bool) -> None:
        if (
            self._closing
            or self._steam_scan_running
            or self._updating
        ):
            return
        self._steam_scan_running = True
        self._update_action_buttons()
        self._set_footer("Поиск установленных игр Steam с UE4SS…")
        thread = threading.Thread(
            target=self._steam_scan_worker,
            args=(show_dialog, startup),
            daemon=True,
        )
        thread.start()

    def _steam_scan_worker(self, show_dialog: bool, startup: bool) -> None:
        try:
            games = discover_steam_ue4ss_games()
        except Exception as exc:  # scanning is best-effort
            self._events.put(("steam_error", str(exc), show_dialog))
        else:
            self._events.put(("steam_done", games, show_dialog, startup))

    def _handle_steam_done(
        self, games: list[Path], show_dialog: bool, startup: bool
    ) -> None:
        self._steam_scan_running = False
        self._update_action_buttons()
        if startup and self.game_dir is not None:
            return
        if not games:
            if show_dialog:
                messagebox.showinfo(
                    "Steam",
                    "В библиотеках Steam не найдено игр с установленным UE4SS.",
                    parent=self,
                )
            elif not startup:
                self._set_footer("Игры Steam с UE4SS не найдены.")
            return
        if len(games) == 1:
            self._apply_game_dir(games[0], source="Steam")
            return
        if show_dialog or startup:
            self._show_steam_dialog(games)

    def _handle_steam_error(self, message: str, show_dialog: bool) -> None:
        self._steam_scan_running = False
        self._update_action_buttons()
        if show_dialog:
            messagebox.showerror("Steam", message, parent=self)
        else:
            self._set_footer(f"Ошибка поиска Steam: {message}", "error")

    def _show_steam_dialog(self, games: list[Path]) -> None:
        if self._steam_dialog is not None:
            try:
                if self._steam_dialog.winfo_exists():
                    self._steam_dialog.lift()
                    self._steam_dialog.focus_force()
                    return
            except Exception:
                pass
            self._steam_dialog = None

        dialog = ctk.CTkToplevel(self)
        self._steam_dialog = dialog
        dialog.title("Найти игры Steam")
        dialog.geometry("760x460")
        dialog.minsize(560, 340)
        dialog.configure(fg_color=APP_BG)
        dialog.transient(self)

        outer = ctk.CTkFrame(dialog, fg_color="transparent")
        outer.pack(fill="both", expand=True, padx=20, pady=18)
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            outer,
            text="Установленные игры Steam с UE4SS",
            font=self.font_h2,
            text_color=TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))
        ctk.CTkLabel(
            outer,
            text="Выберите папку Win64, с которой будет работать менеджер.",
            font=self.font_body,
            text_color=MUTED,
            anchor="w",
        ).grid(row=1, column=0, sticky="nw")

        scroll = ctk.CTkScrollableFrame(
            outer,
            fg_color=PANEL_BG,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=BORDER_HOVER,
            scrollbar_fg_color=PANEL_BG,
        )
        scroll.grid(row=2, column=0, sticky="nsew", pady=(12, 12))
        scroll.grid_columnconfigure(0, weight=1)

        selected = StringVar(value=str(games[0]))
        for index, game in enumerate(games):
            radio = ctk.CTkRadioButton(
                scroll,
                text=str(game),
                variable=selected,
                value=str(game),
                font=self.font_small,
                text_color=TEXT,
                fg_color=ACCENT,
                hover_color=ACCENT_HOVER,
                border_color=BORDER,
                radiobutton_width=18,
                radiobutton_height=18,
            )
            radio.grid(row=index, column=0, sticky="w", padx=12, pady=7)

        buttons = ctk.CTkFrame(outer, fg_color="transparent")
        buttons.grid(row=3, column=0, sticky="e")

        def choose() -> None:
            value = selected.get()
            try:
                dialog.grab_release()
            except Exception:
                pass
            dialog.destroy()
            self._steam_dialog = None
            if value:
                self._apply_game_dir(Path(value), source="Steam")

        def close() -> None:
            try:
                dialog.grab_release()
            except Exception:
                pass
            dialog.destroy()
            self._steam_dialog = None

        cancel_button = self._secondary_button(
            buttons, text="Отмена", width=120, command=close
        )
        cancel_button.pack(side="left", padx=(0, 8))
        choose_button = ctk.CTkButton(
            buttons,
            text="Выбрать",
            width=120,
            height=34,
            corner_radius=8,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            text_color="#ffffff",
            font=self.font_body,
            command=choose,
        )
        choose_button.pack(side="left")

        dialog.protocol("WM_DELETE_WINDOW", close)
        dialog.update_idletasks()
        parent_x = self.winfo_rootx()
        parent_y = self.winfo_rooty()
        parent_w = self.winfo_width()
        parent_h = self.winfo_height()
        width = 760
        height = 460
        dialog.geometry(
            f"{width}x{height}+"
            f"{parent_x + max(0, (parent_w - width) // 2)}+"
            f"{parent_y + max(0, (parent_h - height) // 2)}"
        )
        try:
            dialog.grab_set()
            dialog.focus_force()
        except Exception:
            pass

    # ------------------------------------------------------------- refresh
    def _refresh_all(self) -> None:
        self._refresh_status()
        self._refresh_mods()
        self._refresh_keybinds()
        self._refresh_settings()
        self._update_action_buttons()

    def _refresh_status(self) -> None:
        if self.game_dir is None:
            self._path_label.configure(text="Папка Win64: не выбрана")
            self._status_label.configure(
                text="● UE4SS: папка не выбрана", text_color=MUTED
            )
            for key, label in self._chip_labels.items():
                label.configure(text=f"{self._chip_text(key)} —", text_color=MUTED)
            return

        self._path_label.configure(text=f"Папка Win64: {self.game_dir}")
        status = detect_ue4ss(self.game_dir)
        if status.detected:
            self._status_label.configure(
                text="● UE4SS обнаружен", text_color=SUCCESS
            )
        elif status.exe_found or status.ue4ss_dir:
            self._status_label.configure(
                text="● UE4SS установлен не полностью", text_color=WARN
            )
        else:
            self._status_label.configure(
                text="● UE4SS не обнаружен", text_color=DANGER
            )
        for key, present in (
            ("dwmapi", status.dwmapi),
            ("ue4ss_dll", status.ue4ss_dll),
            ("mods", status.mods_dir),
        ):
            label = self._chip_labels[key]
            label.configure(
                text=f"{self._chip_text(key)} {'✓' if present else '✗'}",
                text_color=SUCCESS if present else MUTED,
            )

    @staticmethod
    def _chip_text(key: str) -> str:
        return {
            "dwmapi": "dwmapi.dll",
            "ue4ss_dll": "UE4SS.dll",
            "mods": "ue4ss/Mods",
        }[key]

    def _refresh_mods(self) -> None:
        scroll = self._mods_scroll
        for child in scroll.winfo_children():
            child.destroy()

        if self.mod_manager is None:
            self._mods = []
            self._mod_count_label.configure(text="0")
            self._install_zip_button.configure(state="disabled")
            if self.game_dir is None:
                text = "Сначала выберите папку Win64 игры."
            else:
                text = "Папка ue4ss/Mods не найдена.\nУстановите UE4SS кнопкой «Установить / Обновить UE4SS»."
            ctk.CTkLabel(
                scroll,
                text=text,
                font=self.font_body,
                text_color=MUTED,
                justify="center",
                wraplength=380,
            ).pack(pady=44)
            return

        try:
            mods = self.mod_manager.list_mods()
        except OSError as exc:
            mods = []
            self._set_footer(f"Ошибка чтения модов: {exc}", "error")
        self._mods = mods
        self._mod_count_label.configure(text=str(len(mods)))
        self._install_zip_button.configure(
            state="disabled" if self._updating else "normal"
        )

        if not mods:
            ctk.CTkLabel(
                scroll,
                text="Моды не найдены.\nУстановите мод из .zip — он появится здесь.",
                font=self.font_body,
                text_color=MUTED,
                justify="center",
                wraplength=380,
            ).pack(pady=44)
            return

        for mod in mods:
            row = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=10)
            row.pack(fill="x", padx=4, pady=5)
            row.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                row,
                text=mod.name,
                font=self.font_h3,
                text_color=TEXT,
                anchor="w",
                wraplength=220,
            ).grid(row=0, column=0, sticky="w", padx=(12, 8), pady=(9, 0))
            detail_text = (
                "Включён — участвует в сканировании"
                if mod.enabled
                else "Выключен — не участвует в сканировании"
            )
            ctk.CTkLabel(
                row,
                text=detail_text,
                font=self.font_small,
                text_color=SUCCESS if mod.enabled else MUTED,
                anchor="w",
                wraplength=220,
            ).grid(row=1, column=0, sticky="w", padx=(12, 8), pady=(1, 9))

            switch = ctk.CTkSwitch(
                row,
                text="",
                width=46,
                switch_width=40,
                switch_height=20,
                fg_color="#334155",
                progress_color=ACCENT,
                button_color=TEXT,
                button_hover_color="#cbd5e1",
            )
            switch.grid(row=0, column=1, rowspan=2, padx=4)
            if mod.enabled:
                switch.select()
            switch.configure(
                command=lambda item=mod, widget=switch: self._on_toggle_mod(
                    item, widget
                )
            )

            open_button = self._secondary_button(
                row, text="Открыть", width=76, height=30
            )
            open_button.grid(row=0, column=2, rowspan=2, padx=(4, 4))
            open_button.configure(command=lambda item=mod: self._open_mod_folder(item))

            delete_button = ctk.CTkButton(
                row,
                text="Удалить",
                width=76,
                height=30,
                corner_radius=8,
                fg_color=DANGER_BUTTON,
                hover_color=DANGER_BUTTON_HOVER,
                text_color="#fee2e2",
                font=self.font_small,
                command=lambda item=mod: self._delete_mod(item),
            )
            delete_button.grid(row=0, column=3, rowspan=2, padx=(0, 10))

    def _refresh_keybinds(self) -> None:
        scroll = self._keybind_scroll
        for child in scroll.winfo_children():
            child.destroy()

        if self.mod_manager is None:
            report = KeybindReport(bindings=(), conflicts=())
        else:
            report = analyze_keybinds(self._mods)
        self._keybind_report = report
        self._keybind_count_label.configure(text=str(len(report.bindings)))
        self._render_conflict_banner(report)

        if not report.bindings:
            if self.mod_manager is None:
                text = "Нет данных: выберите игру с UE4SS."
            elif not report.scanned_mods:
                text = "Нет включённых модов для сканирования."
            else:
                text = "Включённые моды не содержат распознанных вызовов RegisterKeyBind."
            ctk.CTkLabel(
                scroll,
                text=text,
                font=self.font_body,
                text_color=MUTED,
                justify="center",
                wraplength=360,
            ).grid(row=0, column=0, columnspan=3, sticky="ew", pady=44)
            return

        headers = ("Комбинация", "Мод", "Файл")
        for column, title in enumerate(headers):
            ctk.CTkLabel(
                scroll,
                text=title,
                font=self.font_small,
                text_color=MUTED,
                anchor="w",
                height=26,
            ).grid(
                row=0,
                column=column,
                sticky="ew",
                padx=(6 if column == 0 else 2, 4),
                pady=(2, 4),
            )

        for row_index, binding in enumerate(report.bindings, start=1):
            background = CARD_BG if row_index % 2 else CARD_ALT
            file_label = binding.file
            values = (binding.combo, binding.mod, file_label)
            for column, value in enumerate(values):
                label = ctk.CTkLabel(
                    scroll,
                    text=value,
                    font=self.font_mono if column == 2 else self.font_small,
                    text_color=TEXT if column != 2 else MUTED,
                    anchor="w",
                    justify="left",
                    fg_color=background,
                    corner_radius=0,
                    height=30,
                )
                label.grid(
                    row=row_index,
                    column=column,
                    sticky="ew",
                    padx=(6 if column == 0 else 2, 4),
                    pady=1,
                )

    def _render_conflict_banner(self, report: KeybindReport) -> None:
        if self.game_dir is None or self.mod_manager is None:
            self._conflict_label.configure(
                text="Проверка конфликтов недоступна — выберите игру с UE4SS.",
                text_color=MUTED,
            )
            self._set_banner_colors(INFO_BG, BORDER)
            return
        if not report.scanned_mods:
            self._conflict_label.configure(
                text="Нет включённых модов для проверки конфликтов.",
                text_color=MUTED,
            )
            self._set_banner_colors(INFO_BG, BORDER)
            return
        if not report.conflicts:
            self._conflict_label.configure(
                text="✓ Конфликтов горячих клавиш не найдено.",
                text_color=SUCCESS,
            )
            self._set_banner_colors(SUCCESS_BG, SUCCESS_BORDER)
            return

        lines = [
            "⚠️ Обнаружены конфликты горячих клавиш:",
        ]
        for conflict in report.conflicts:
            mods_text = ", ".join(conflict.mods)
            lines.append(
                f"⚠️ Конфликт клавиши {conflict.combo}: используется одновременно в {mods_text}"
            )
        self._conflict_label.configure(
            text="\n".join(lines),
            text_color="#fecaca",
        )
        self._set_banner_colors(DANGER_BG, DANGER_BORDER)

    def _set_banner_colors(self, background: str, border: str) -> None:
        banner = self._conflict_label.master
        banner.configure(fg_color=background, border_color=border)

    def _refresh_settings(self) -> None:
        settings = self.ue4ss_settings
        available = bool(settings and settings.exists)
        if not available:
            if self.game_dir is not None:
                self._settings_status_label.configure(
                    text="UE4SS-settings.ini не найден рядом с ue4ss/.",
                    text_color=MUTED,
                )
            else:
                self._settings_status_label.configure(
                    text="UE4SS-settings.ini не найден.", text_color=MUTED
                )
            self._open_settings_button.configure(state="disabled")
            for switch in self._settings_switches.values():
                switch.deselect()
                switch.configure(state="disabled")
            return

        self._open_settings_button.configure(
            state="disabled" if self._updating else "normal"
        )
        self._settings_status_label.configure(
            text=str(settings.path),
            text_color=MUTED,
        )
        for key, switch in self._settings_switches.items():
            switch.configure(state="disabled" if self._updating else "normal")
            if settings.read_bool(key, default=False):
                switch.select()
            else:
                switch.deselect()

    # ------------------------------------------------------------ buttons
    def _update_action_buttons(self) -> None:
        if not hasattr(self, "_install_zip_button"):
            return
        updating = self._updating
        self._choose_button.configure(state="disabled" if updating else "normal")
        self._steam_button.configure(
            state="disabled" if (updating or self._steam_scan_running) else "normal"
        )
        self._update_button.configure(state="disabled" if updating else "normal")
        self._open_settings_button.configure(
            state=(
                "normal"
                if (not updating and self.ue4ss_settings and self.ue4ss_settings.exists)
                else "disabled"
            )
        )
        self._install_zip_button.configure(
            state=(
                "normal"
                if (not updating and self.mod_manager is not None)
                else "disabled"
            )
        )

    def _on_toggle_mod(self, mod: ModInfo, switch: ctk.CTkSwitch) -> None:
        if self._updating:
            if mod.enabled:
                switch.select()
            else:
                switch.deselect()
            self._set_footer("Дождитесь завершения обновления UE4SS.", "error")
            return
        if self.mod_manager is None:
            return
        enabled = bool(switch.get())
        try:
            self.mod_manager.set_enabled(mod.name, enabled)
        except (OSError, FileNotFoundError) as exc:
            if mod.enabled:
                switch.select()
            else:
                switch.deselect()
            messagebox.showerror(
                "Ошибка переключения",
                f"Не удалось переключить мод «{mod.name}»:\n{exc}",
                parent=self,
            )
            return
        self._set_footer(
            f"Мод «{mod.name}» {'включён' if enabled else 'выключен'}.", "success"
        )
        self.after(10, self._refresh_mods_and_keybinds)

    def _refresh_mods_and_keybinds(self) -> None:
        if self._closing:
            return
        self._refresh_mods()
        self._refresh_keybinds()

    def _delete_mod(self, mod: ModInfo) -> None:
        if self._updating:
            self._set_footer("Дождитесь завершения обновления UE4SS.", "error")
            return
        if self.mod_manager is None:
            return
        confirmed = messagebox.askyesno(
            "Удалить мод",
            f"Удалить мод «{mod.name}» целиком?\nВсе файлы папки мода будут удалены.",
            parent=self,
        )
        if not confirmed:
            return
        try:
            self.mod_manager.delete_mod(mod.name)
        except (OSError, FileNotFoundError) as exc:
            messagebox.showerror(
                "Ошибка удаления",
                f"Не удалось удалить мод «{mod.name}»:\n{exc}",
                parent=self,
            )
            return
        self._set_footer(f"Мод «{mod.name}» удалён.", "success")
        self._refresh_mods_and_keybinds()

    def _install_mod_zip(self) -> None:
        if self._updating:
            self._set_footer("Дождитесь завершения обновления UE4SS.", "error")
            return
        if self.mod_manager is None:
            messagebox.showinfo(
                "Мод не установлен",
                "Сначала выберите игру с папкой ue4ss/Mods.",
                parent=self,
            )
            return
        zip_name = filedialog.askopenfilename(
            title="Выберите .zip с модом UE4SS",
            filetypes=[("ZIP-архивы", "*.zip"), ("Все файлы", "*.*")],
            parent=self,
        )
        if not zip_name:
            return
        zip_path = Path(zip_name)
        try:
            installed = self.mod_manager.install_from_zip(zip_path)
        except ModAlreadyExistsError as exc:
            replace = messagebox.askyesno(
                "Мод уже установлен",
                f"Мод «{exc.mod_name}» уже существует.\nЗаменить его файлы?",
                parent=self,
            )
            if not replace:
                return
            try:
                installed = self.mod_manager.install_from_zip(
                    zip_path, overwrite=True
                )
            except (InvalidModArchiveError, OSError) as inner:
                messagebox.showerror(
                    "Ошибка установки",
                    f"Не удалось установить мод:\n{inner}",
                    parent=self,
                )
                return
        except (InvalidModArchiveError, OSError) as exc:
            messagebox.showerror(
                "Ошибка установки",
                f"Не удалось установить мод:\n{exc}",
                parent=self,
            )
            return

        installed_text = ", ".join(installed)
        self._set_footer(f"Установлены моды: {installed_text}.", "success")
        self._refresh_mods_and_keybinds()
        messagebox.showinfo(
            "Мод установлен",
            f"Установлены моды: {installed_text}.\n"
            "Включите нужные моды переключателем — после этого они участвуют "
            "в сканировании горячих клавиш.",
            parent=self,
        )

    def _on_toggle_setting(
        self,
        key: str,
        switch: ctk.CTkSwitch,
        true_token: str,
        false_token: str,
    ) -> None:
        if self._updating:
            switch.configure(state="disabled")
            self._set_footer("Дождитесь завершения обновления UE4SS.", "error")
            return
        settings = self.ue4ss_settings
        if settings is None or not settings.exists:
            switch.configure(state="disabled")
            return
        desired = bool(switch.get())
        try:
            result = settings.set_bool(
                key,
                desired,
                true_token=true_token,
                false_token=false_token,
            )
        except OSError as exc:
            switch.select() if not desired else switch.deselect()
            messagebox.showerror(
                "Ошибка настроек",
                f"Не удалось изменить {key}:\n{exc}",
                parent=self,
            )
            return
        if result.changed:
            token = true_token if desired else false_token
            if result.backup_created:
                self._set_footer(
                    f"{key} = {token} сохранено. "
                    "Создан бэкап UE4SS-settings.ini.bak.",
                    "success",
                )
            else:
                self._set_footer(
                    f"{key} = {token} сохранено.",
                    "success",
                )

    def _open_mod_folder(self, mod: ModInfo) -> None:
        self._open_path(mod.path)

    def _open_settings_file(self) -> None:
        if self.ue4ss_settings is not None and self.ue4ss_settings.exists:
            self._open_path(self.ue4ss_settings.path)

    def _open_path(self, path: Path) -> None:
        try:
            if sys.platform.startswith("win") and hasattr(os, "startfile"):
                os.startfile(str(path))  # type: ignore[attr-defined]
            else:  # pragma: no cover - development fallback
                messagebox.showinfo("Путь", str(path), parent=self)
        except OSError as exc:
            messagebox.showerror(
                "Не удалось открыть", f"{path}\n{exc}", parent=self
            )

    # ------------------------------------------------------------- updater
    def _start_update(self) -> None:
        if self._updating:
            return
        if self.game_dir is None:
            messagebox.showinfo(
                "Сначала выберите игру",
                "Выберите папку Win64 игры, в которую нужно установить UE4SS.",
                parent=self,
            )
            return
        if not self.game_dir.is_dir():
            messagebox.showerror(
                "Папка не найдена", f"Папка не существует:\n{self.game_dir}", parent=self
            )
            return

        self._updating = True
        self._cancel_event = threading.Event()
        self._update_action_buttons()
        self._progress_frame.grid()
        self._update_progress.configure(mode="determinate")
        self._progress_mode = "determinate"
        self._update_progress.set(0)
        self._update_status_label.configure(
            text="Подготовка к обновлению…", text_color=MUTED
        )
        self._set_footer("Запущена установка / обновление UE4SS…")
        self._refresh_settings_controls()
        thread = threading.Thread(
            target=self._update_worker,
            args=(self.game_dir, self._cancel_event),
            daemon=True,
        )
        thread.start()

    def _refresh_settings_controls(self) -> None:
        state = "disabled" if self._updating else "normal"
        for switch in self._settings_switches.values():
            switch.configure(state=state)

    def _update_worker(self, game_dir: Path, cancel_event: threading.Event) -> None:
        def progress(downloaded: int, total: int | None) -> None:
            self._events.put(("update_progress", downloaded, total))

        def status(message: str) -> None:
            self._events.put(("update_status", message))

        try:
            result = install_latest_ue4ss(
                game_dir,
                progress_callback=progress,
                status_callback=status,
                cancel_event=cancel_event,
            )
        except DownloadCancelled:
            self._events.put(("update_cancelled",))
        except Exception as exc:
            self._events.put(("update_error", str(exc)))
        else:
            self._events.put(("update_done", result))

    def _handle_update_status(self, message: str) -> None:
        if message.startswith("Скачивание"):
            self._set_progress_determinate(0.0)
            self._update_status_label.configure(text=message, text_color=TEXT)
        elif message.startswith("Распаковка"):
            self._set_progress_indeterminate(message)
        else:
            self._set_progress_indeterminate(message)

    def _set_progress_determinate(self, fraction: float) -> None:
        if self._progress_mode != "determinate":
            self._update_progress.stop()
            self._update_progress.configure(mode="determinate")
            self._progress_mode = "determinate"
        self._update_progress.set(max(0.0, min(1.0, fraction)))

    def _set_progress_indeterminate(self, label: str) -> None:
        if self._progress_mode != "indeterminate":
            self._update_progress.stop()
            self._update_progress.configure(mode="indeterminate")
            self._progress_mode = "indeterminate"
            self._update_progress.start()
        self._update_status_label.configure(text=label, text_color=TEXT)

    def _handle_update_progress(self, downloaded: int, total: int | None) -> None:
        if self._progress_mode == "indeterminate":
            self._update_progress.stop()
            self._update_progress.configure(mode="determinate")
            self._progress_mode = "determinate"
        if total and total > 0:
            fraction = downloaded / total
            self._update_progress.set(max(0.0, min(1.0, fraction)))
            percent = int(fraction * 100)
            text = (
                f"Скачивание UE4SS… {percent}% "
                f"({format_bytes(downloaded)} / {format_bytes(total)})"
            )
        else:
            self._update_progress.set(0)
            text = f"Скачивание UE4SS… {format_bytes(downloaded)}"
        self._update_status_label.configure(text=text, text_color=TEXT)

    def _finish_update_ui(self) -> None:
        self._updating = False
        self._update_progress.stop()
        self._progress_frame.grid_remove()
        self._update_status_label.configure(text="", text_color=MUTED)
        self._update_action_buttons()

    def _handle_update_done(self, result: UpdateResult) -> None:
        self._finish_update_ui()
        self._refresh_all()
        version = result.version or "последней версии"
        message = (
            f"UE4SS {version} установлен или обновлён.\n"
            f"Записано файлов: {result.files_written}.\n"
            f"Существующих файлов в ue4ss/Mods не перезаписано: "
            f"{result.mod_files_skipped}.\n"
            "Пользовательские моды сохранены."
        )
        self._set_footer(message.splitlines()[0], "success")
        messagebox.showinfo("UE4SS обновлён", message, parent=self)

    def _handle_update_error(self, message: str) -> None:
        self._finish_update_ui()
        self._refresh_settings()
        self._set_footer(f"Ошибка обновления UE4SS: {message}", "error")
        messagebox.showerror("Ошибка обновления UE4SS", message, parent=self)

    def _handle_update_cancelled(self) -> None:
        self._finish_update_ui()
        self._refresh_settings()
        self._set_footer("Обновление UE4SS отменено.")

    # ------------------------------------------------------------- events
    def _drain_events(self) -> None:
        if self._closing:
            return
        try:
            while True:
                try:
                    event = self._events.get_nowait()
                except queue.Empty:
                    break
                self._handle_event(event)
        finally:
            if not self._closing:
                self._poll_id = self.after(80, self._drain_events)

    def _handle_event(self, event: tuple) -> None:
        kind = event[0]
        if kind == "steam_done":
            self._handle_steam_done(event[1], event[2], event[3])
        elif kind == "steam_error":
            self._handle_steam_error(event[1], event[2])
        elif kind == "update_status":
            self._handle_update_status(event[1])
        elif kind == "update_progress":
            self._handle_update_progress(event[1], event[2])
        elif kind == "update_done":
            self._handle_update_done(event[1])
        elif kind == "update_error":
            self._handle_update_error(event[1])
        elif kind == "update_cancelled":
            self._handle_update_cancelled()

    def _set_footer(self, text: str, tone: str = "muted") -> None:
        colors = {
            "muted": MUTED,
            "success": SUCCESS,
            "error": DANGER,
            "info": TEXT,
        }
        self._footer_label.configure(text=text, text_color=colors.get(tone, MUTED))

    def _on_close(self) -> None:
        self._closing = True
        self._cancel_event.set()
        if self._poll_id is not None:
            try:
                self.after_cancel(self._poll_id)
            except Exception:
                pass
        self.destroy()


def configure_theme() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")


def run() -> None:
    configure_theme()
    app = UE4SSModManagerApp()
    app.mainloop()
