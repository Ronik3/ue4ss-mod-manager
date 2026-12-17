"""Shared English/Russian interface translations."""

from __future__ import annotations

from typing import Final

DEFAULT_LANGUAGE: Final = "en"
SUPPORTED_LANGUAGES: Final = ("en", "ru")
LANGUAGE_NAMES: Final = {"en": "English", "ru": "Русский"}

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "language.title": "Choose your language",
        "language.heading": "Choose your language",
        "language.subtitle": (
            "Select the interface language. You can change it later in the app."
        ),
        "language.english": "English",
        "language.russian": "Русский",
        "language.switch_button": "Switch to Русский",
        "language.save_failed": (
            "Could not save the language to config.json: {error}"
        ),
        "header.subtitle": (
            "Mods, keybinds and UE4SS updates for Unreal Engine 4/5"
        ),
        "header.path_none": "Win64 folder: not selected",
        "header.path": "Win64 folder: {path}",
        "header.status_none": "● UE4SS: no folder selected",
        "header.status_detected": "● UE4SS detected",
        "header.status_incomplete": "● UE4SS is partially installed",
        "header.status_missing": "● UE4SS not detected",
        "header.choose_folder": "Choose Win64 folder",
        "header.find_steam": "Find Steam games",
        "header.update_ue4ss": "Install / Update UE4SS (GitHub)",
        "mods.title": "Mods",
        "mods.install_zip": "+ Install mod from .zip",
        "mods.select_game": "Select the game's Win64 folder first.",
        "mods.mods_dir_missing": (
            "The ue4ss/Mods folder was not found.\n"
            "Install UE4SS with the “Install / Update UE4SS” button."
        ),
        "mods.read_error": "Could not read mods: {error}",
        "mods.empty": (
            "No mods found.\nInstall a mod from .zip — it will appear here."
        ),
        "mods.enabled_detail": "Enabled — included in scanning",
        "mods.disabled_detail": "Disabled — not included in scanning",
        "mods.open": "Open",
        "mods.delete": "Delete",
        "keybinds.title": "Keybinds",
        "keybinds.no_game": "No data: select a game with UE4SS.",
        "keybinds.no_enabled": "No enabled mods to scan.",
        "keybinds.no_calls": (
            "Enabled mods contain no recognized RegisterKeyBind calls."
        ),
        "keybinds.col_combo": "Combination",
        "keybinds.col_mod": "Mod",
        "keybinds.col_file": "File",
        "keybinds.conflicts_unavailable": (
            "Conflict checking is unavailable — select a game with UE4SS."
        ),
        "keybinds.conflicts_no_enabled": "No enabled mods to check for conflicts.",
        "keybinds.conflicts_none": "✓ No keybind conflicts found.",
        "keybinds.conflicts_found_header": "⚠️ Keybind conflicts detected:",
        "keybinds.conflict_line": (
            "⚠️ Key {combo} conflict: used simultaneously by {mods}"
        ),
        "settings.title": "UE4SS quick settings",
        "settings.open_ini": "Open ini",
        "settings.missing": "UE4SS-settings.ini not found.",
        "settings.missing_near": (
            "UE4SS-settings.ini was not found next to ue4ss/."
        ),
        "settings.backup_note": (
            "A backup named UE4SS-settings.ini.bak is created before the first change."
        ),
        "settings.uobject_cache": (
            "UObjectArray cache (may hide new objects)."
        ),
        "settings.auto_reload": (
            "Automatically reload Lua mods when files change."
        ),
        "settings.error_title": "Settings error",
        "settings.error": "Could not change {key}:\n{error}",
        "settings.saved_backup": (
            "{key} = {token} saved. Created backup UE4SS-settings.ini.bak."
        ),
        "settings.saved": "{key} = {token} saved.",
        "footer.ready": "Ready",
        "footer.choose_game": (
            "Choose a Win64 folder or find a Steam game with UE4SS installed."
        ),
        "footer.saved_missing": "Saved folder not found: {path}",
        "footer.config_save_error": "Could not save config.json: {error}",
        "footer.steam_found": "Found a Steam game with UE4SS: {path}",
        "footer.folder_selected": "Win64 folder selected: {path}",
        "footer.loaded_last": "Loaded the last folder: {path}",
        "footer.steam_scanning": (
            "Searching for installed Steam games with UE4SS…"
        ),
        "footer.steam_none": "No Steam games with UE4SS found.",
        "footer.steam_error": "Steam search error: {error}",
        "footer.update_in_progress": "Wait for the UE4SS update to finish.",
        "footer.operation_in_progress": (
            "Wait for the current operation to finish."
        ),
        "footer.language_changed": "Interface language changed.",
        "footer.ue4ss_update_started": (
            "Starting UE4SS installation / update…"
        ),
        "footer.ue4ss_update_error": "UE4SS update error: {error}",
        "footer.ue4ss_update_cancelled": "UE4SS update cancelled.",
        "footer.mod_enabled": "Mod “{name}” enabled.",
        "footer.mod_disabled": "Mod “{name}” disabled.",
        "footer.mod_deleted": "Mod “{name}” deleted.",
        "folder.choose_title": "Choose the game's Win64 folder",
        "folder.invalid_title": "Invalid folder",
        "folder.invalid_message": (
            "Choose the Win64 folder containing *-Win64-Shipping.exe, "
            "or the game root containing that folder."
        ),
        "steam.dialog_title": "Find Steam games",
        "steam.dialog_heading": "Installed Steam games with UE4SS",
        "steam.dialog_subtitle": (
            "Choose the Win64 folder the manager should use."
        ),
        "steam.no_games_message": (
            "No Steam library games with UE4SS installed were found."
        ),
        "steam.choose": "Choose",
        "steam.cancel": "Cancel",
        "mods.toggle_error_title": "Toggle error",
        "mods.toggle_error": "Could not toggle mod “{name}”:\n{error}",
        "mods.delete_title": "Delete mod",
        "mods.delete_confirm": (
            "Delete mod “{name}” completely?\n"
            "All files in the mod folder will be removed."
        ),
        "mods.delete_error_title": "Delete error",
        "mods.delete_error": "Could not delete mod “{name}”:\n{error}",
        "mods.install_no_game_title": "Mod not installed",
        "mods.install_no_game": (
            "Select a game with a ue4ss/Mods folder first."
        ),
        "mods.choose_zip_title": "Choose a UE4SS mod .zip",
        "mods.zip_filetype": "ZIP archives",
        "mods.all_files": "All files",
        "mods.exists_title": "Mod already installed",
        "mods.exists_message": (
            "Mod “{name}” already exists.\nReplace its files?"
        ),
        "mods.install_error_title": "Installation error",
        "mods.install_error": "Could not install the mod:\n{error}",
        "mods.installed_title": "Mod installed",
        "mods.installed_message": (
            "Installed mods: {names}.\n"
            "Enable the mods you need with the switch — they will then be "
            "included in keybind scanning."
        ),
        "mods.installed_footer": "Installed mods: {names}.",
        "path.open_error_title": "Could not open",
        "path.fallback_title": "Path",
        "update.select_game_title": "Select a game first",
        "update.select_game_message": (
            "Choose the game's Win64 folder where UE4SS should be installed."
        ),
        "update.folder_missing_title": "Folder not found",
        "update.folder_missing_message": "The folder does not exist:\n{path}",
        "update.preparing": "Preparing update…",
        "update.downloading": "Downloading UE4SS… {size}",
        "update.downloading_percent": (
            "Downloading UE4SS… {percent}% "
            "({downloaded} / {total})"
        ),
        "update.done_title": "UE4SS updated",
        "update.done_version": "UE4SS {version} installed or updated.",
        "update.done_no_version": "UE4SS installed or updated.",
        "update.done_details": (
            "Files written: {files_written}.\n"
            "Existing files in ue4ss/Mods not overwritten: "
            "{mod_files_skipped}.\n"
            "User mods preserved."
        ),
        "update.error_title": "UE4SS update error",
        "updater.http_error": "GitHub API returned HTTP {code}{suffix}",
        "updater.connection_error": "Could not connect to GitHub: {reason}",
        "updater.release_data_error": "Could not fetch release data: {error}",
        "updater.no_assets": "none",
        "updater.no_standard_asset": (
            "No regular UE4SS_v*.zip archive was found in the latest "
            "UE4SS release (available: {available})."
        ),
        "updater.download_cancelled": "Download cancelled.",
        "updater.download_incomplete": (
            "Download interrupted: received {downloaded} of {total} bytes."
        ),
        "updater.download_http_error": (
            "Could not download the UE4SS archive: HTTP {code}."
        ),
        "updater.download_network_error": (
            "Network error while downloading UE4SS: {reason}"
        ),
        "updater.unsafe_archive_path": "Unsafe path in archive: {name}",
        "updater.drive_path": (
            "Drive-qualified path in archive: {name}"
        ),
        "updater.missing_payload_dll": (
            "ue4ss/UE4SS.dll was not found in the archive — "
            "this is not a regular UE4SS build."
        ),
        "updater.game_folder_missing": "Game folder not found: {path}",
        "updater.invalid_zip": (
            "The downloaded file is not a valid ZIP archive."
        ),
        "updater.archive_no_files": "The archive does not contain UE4SS files.",
        "updater.dll_missing": "UE4SS.dll is missing from the archive.",
        "updater.file_is_directory": (
            "Could not update file {path}: a directory exists at that path."
        ),
        "updater.operation_cancelled": "Operation cancelled.",
        "updater.status_checking": (
            "Checking the latest UE4SS release on GitHub…"
        ),
        "updater.status_downloading": "Downloading {name}…",
        "updater.status_extracting": "Extracting {name}…",
    },
    "ru": {
        "language.title": "Выберите язык",
        "language.heading": "Выберите язык",
        "language.subtitle": (
            "Выберите язык интерфейса. Его можно изменить позже в приложении."
        ),
        "language.english": "English",
        "language.russian": "Русский",
        "language.switch_button": "Переключить на English",
        "language.save_failed": (
            "Не удалось сохранить язык в config.json: {error}"
        ),
        "header.subtitle": (
            "Моды, горячие клавиши и обновление UE4SS для Unreal Engine 4/5"
        ),
        "header.path_none": "Папка Win64: не выбрана",
        "header.path": "Папка Win64: {path}",
        "header.status_none": "● UE4SS: папка не выбрана",
        "header.status_detected": "● UE4SS обнаружен",
        "header.status_incomplete": "● UE4SS установлен не полностью",
        "header.status_missing": "● UE4SS не обнаружен",
        "header.choose_folder": "Выбрать папку Win64",
        "header.find_steam": "Найти игры Steam",
        "header.update_ue4ss": "Установить / Обновить UE4SS (GitHub)",
        "mods.title": "Моды",
        "mods.install_zip": "+ Установить мод из .zip",
        "mods.select_game": "Сначала выберите папку Win64 игры.",
        "mods.mods_dir_missing": (
            "Папка ue4ss/Mods не найдена.\n"
            "Установите UE4SS кнопкой «Установить / Обновить UE4SS»."
        ),
        "mods.read_error": "Ошибка чтения модов: {error}",
        "mods.empty": (
            "Моды не найдены.\nУстановите мод из .zip — он появится здесь."
        ),
        "mods.enabled_detail": "Включён — участвует в сканировании",
        "mods.disabled_detail": "Выключен — не участвует в сканировании",
        "mods.open": "Открыть",
        "mods.delete": "Удалить",
        "keybinds.title": "Горячие клавиши",
        "keybinds.no_game": "Нет данных: выберите игру с UE4SS.",
        "keybinds.no_enabled": "Нет включённых модов для сканирования.",
        "keybinds.no_calls": (
            "Включённые моды не содержат распознанных вызовов RegisterKeyBind."
        ),
        "keybinds.col_combo": "Комбинация",
        "keybinds.col_mod": "Мод",
        "keybinds.col_file": "Файл",
        "keybinds.conflicts_unavailable": (
            "Проверка конфликтов недоступна — выберите игру с UE4SS."
        ),
        "keybinds.conflicts_no_enabled": (
            "Нет включённых модов для проверки конфликтов."
        ),
        "keybinds.conflicts_none": "✓ Конфликтов горячих клавиш не найдено.",
        "keybinds.conflicts_found_header": (
            "⚠️ Обнаружены конфликты горячих клавиш:"
        ),
        "keybinds.conflict_line": (
            "⚠️ Конфликт клавиши {combo}: используется одновременно в {mods}"
        ),
        "settings.title": "Быстрые настройки UE4SS",
        "settings.open_ini": "Открыть ini",
        "settings.missing": "UE4SS-settings.ini не найден.",
        "settings.missing_near": (
            "UE4SS-settings.ini не найден рядом с ue4ss/."
        ),
        "settings.backup_note": (
            "Перед первой правкой создаётся резервная копия "
            "UE4SS-settings.ini.bak."
        ),
        "settings.uobject_cache": (
            "Кэш UObjectArray (может скрывать новые объекты)."
        ),
        "settings.auto_reload": (
            "Автоперезагрузка Lua-модов при изменении файлов."
        ),
        "settings.error_title": "Ошибка настроек",
        "settings.error": "Не удалось изменить {key}:\n{error}",
        "settings.saved_backup": (
            "{key} = {token} сохранено. "
            "Создан бэкап UE4SS-settings.ini.bak."
        ),
        "settings.saved": "{key} = {token} сохранено.",
        "footer.ready": "Готово",
        "footer.choose_game": (
            "Выберите папку Win64 или найдите игру Steam с установленным UE4SS."
        ),
        "footer.saved_missing": "Сохранённая папка не найдена: {path}",
        "footer.config_save_error": "Не удалось сохранить config.json: {error}",
        "footer.steam_found": "Найдена игра Steam с UE4SS: {path}",
        "footer.folder_selected": "Выбрана папка Win64: {path}",
        "footer.loaded_last": "Загружена последняя папка: {path}",
        "footer.steam_scanning": (
            "Поиск установленных игр Steam с UE4SS…"
        ),
        "footer.steam_none": "Игры Steam с UE4SS не найдены.",
        "footer.steam_error": "Ошибка поиска Steam: {error}",
        "footer.update_in_progress": (
            "Дождитесь завершения обновления UE4SS."
        ),
        "footer.operation_in_progress": (
            "Дождитесь завершения текущей операции."
        ),
        "footer.language_changed": "Язык интерфейса изменён.",
        "footer.ue4ss_update_started": (
            "Запущена установка / обновление UE4SS…"
        ),
        "footer.ue4ss_update_error": "Ошибка обновления UE4SS: {error}",
        "footer.ue4ss_update_cancelled": "Обновление UE4SS отменено.",
        "footer.mod_enabled": "Мод «{name}» включён.",
        "footer.mod_disabled": "Мод «{name}» выключен.",
        "footer.mod_deleted": "Мод «{name}» удалён.",
        "folder.choose_title": "Выберите папку Win64 игры",
        "folder.invalid_title": "Папка не подходит",
        "folder.invalid_message": (
            "Выберите папку Win64, где лежит *-Win64-Shipping.exe, "
            "или корень игры, внутри которого есть такая папка."
        ),
        "steam.dialog_title": "Найти игры Steam",
        "steam.dialog_heading": "Установленные игры Steam с UE4SS",
        "steam.dialog_subtitle": (
            "Выберите папку Win64, с которой будет работать менеджер."
        ),
        "steam.no_games_message": (
            "В библиотеках Steam не найдено игр с установленным UE4SS."
        ),
        "steam.choose": "Выбрать",
        "steam.cancel": "Отмена",
        "mods.toggle_error_title": "Ошибка переключения",
        "mods.toggle_error": (
            "Не удалось переключить мод «{name}»:\n{error}"
        ),
        "mods.delete_title": "Удалить мод",
        "mods.delete_confirm": (
            "Удалить мод «{name}» целиком?\n"
            "Все файлы папки мода будут удалены."
        ),
        "mods.delete_error_title": "Ошибка удаления",
        "mods.delete_error": "Не удалось удалить мод «{name}»:\n{error}",
        "mods.install_no_game_title": "Мод не установлен",
        "mods.install_no_game": (
            "Сначала выберите игру с папкой ue4ss/Mods."
        ),
        "mods.choose_zip_title": "Выберите .zip с модом UE4SS",
        "mods.zip_filetype": "ZIP-архивы",
        "mods.all_files": "Все файлы",
        "mods.exists_title": "Мод уже установлен",
        "mods.exists_message": (
            "Мод «{name}» уже существует.\nЗаменить его файлы?"
        ),
        "mods.install_error_title": "Ошибка установки",
        "mods.install_error": "Не удалось установить мод:\n{error}",
        "mods.installed_title": "Мод установлен",
        "mods.installed_message": (
            "Установлены моды: {names}.\n"
            "Включите нужные моды переключателем — после этого они участвуют "
            "в сканировании горячих клавиш."
        ),
        "mods.installed_footer": "Установлены моды: {names}.",
        "path.open_error_title": "Не удалось открыть",
        "path.fallback_title": "Путь",
        "update.select_game_title": "Сначала выберите игру",
        "update.select_game_message": (
            "Выберите папку Win64 игры, в которую нужно установить UE4SS."
        ),
        "update.folder_missing_title": "Папка не найдена",
        "update.folder_missing_message": "Папка не существует:\n{path}",
        "update.preparing": "Подготовка к обновлению…",
        "update.downloading": "Скачивание UE4SS… {size}",
        "update.downloading_percent": (
            "Скачивание UE4SS… {percent}% "
            "({downloaded} / {total})"
        ),
        "update.done_title": "UE4SS обновлён",
        "update.done_version": "UE4SS {version} установлен или обновлён.",
        "update.done_no_version": "UE4SS установлен или обновлён.",
        "update.done_details": (
            "Записано файлов: {files_written}.\n"
            "Существующих файлов в ue4ss/Mods не перезаписано: "
            "{mod_files_skipped}.\n"
            "Пользовательские моды сохранены."
        ),
        "update.error_title": "Ошибка обновления UE4SS",
        "updater.http_error": "GitHub API вернул HTTP {code}{suffix}",
        "updater.connection_error": "Не удалось связаться с GitHub: {reason}",
        "updater.release_data_error": (
            "Не удалось получить данные релиза: {error}"
        ),
        "updater.no_assets": "нет файлов",
        "updater.no_standard_asset": (
            "В последнем релизе UE4SS не найден обычный архив UE4SS_v*.zip "
            "(доступно: {available})."
        ),
        "updater.download_cancelled": "Загрузка отменена.",
        "updater.download_incomplete": (
            "Загрузка прервана: получено {downloaded} из {total} байт."
        ),
        "updater.download_http_error": (
            "Не удалось скачать архив UE4SS: HTTP {code}."
        ),
        "updater.download_network_error": (
            "Ошибка сети при загрузке UE4SS: {reason}"
        ),
        "updater.unsafe_archive_path": "Небезопасный путь в архиве: {name}",
        "updater.drive_path": "Путь с диском в архиве: {name}",
        "updater.missing_payload_dll": (
            "В архиве не найден ue4ss/UE4SS.dll — "
            "это не обычная сборка UE4SS."
        ),
        "updater.game_folder_missing": "Папка игры не найдена: {path}",
        "updater.invalid_zip": (
            "Скачанный файл не является корректным ZIP-архивом."
        ),
        "updater.archive_no_files": "Архив не содержит файлов UE4SS.",
        "updater.dll_missing": "В архиве отсутствует UE4SS.dll.",
        "updater.file_is_directory": (
            "Не удалось обновить файл {path}: на его месте папка."
        ),
        "updater.operation_cancelled": "Операция отменена.",
        "updater.status_checking": (
            "Проверка последнего релиза UE4SS на GitHub…"
        ),
        "updater.status_downloading": "Скачивание {name}…",
        "updater.status_extracting": "Распаковка {name}…",
    },
}


def normalize_language(value: object, default: str = DEFAULT_LANGUAGE) -> str:
    """Return a supported language code or *default*."""
    if isinstance(value, str):
        candidate = value.strip().lower()
        if candidate in SUPPORTED_LANGUAGES:
            return candidate
    return default


def translate(language: str, key: str, **values: object) -> str:
    """Look up *key* in *language*, falling back to English and then the key."""
    selected = normalize_language(language)
    table = MESSAGES.get(selected, MESSAGES[DEFAULT_LANGUAGE])
    template = table.get(key)
    if template is None:
        template = MESSAGES[DEFAULT_LANGUAGE].get(key, key)
    try:
        return template.format(**values)
    except (KeyError, IndexError, ValueError):
        return template
