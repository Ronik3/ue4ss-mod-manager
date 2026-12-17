**Выбор языка / Language:** [Русский](#russian) | [English](#english)

---

<a id="english"></a>

# UE4SS Mod & Keybind Conflict Manager

[![Release](https://img.shields.io/github/v/release/Ronik3/ue4ss-mod-manager?display_name=tag)](https://github.com/Ronik3/ue4ss-mod-manager/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows-blue.svg)](#requirements)

A lightweight Windows desktop utility for Unreal Engine 4/5 games that use UE4SS v3/v4. It manages UE4SS mods, visualizes mod keybinds, warns about key conflicts between active mods, edits the two most useful `UE4SS-settings.ini` switches, and installs or updates UE4SS from the official GitHub release.

![Interface screenshot with demo mods](docs/ui-screenshot.png)

*Actual application window with demo data. A vector layout schematic is also available at [`docs/ui-schematic.svg`](docs/ui-schematic.svg).*

## Download

Version **1.0.1** is available on the [GitHub Releases page](https://github.com/Ronik3/ue4ss-mod-manager/releases/latest). The release contains the portable `UE4SS-Mod-Manager.exe`; Python is not required.

## Features

![First-launch language dialog](docs/language-dialog.png)

*The app asks for the interface language in English on first launch.*

- **Bilingual interface (English / Russian)**
  - On first launch, the app asks **English** or **Русский** (the question is shown in English) and remembers the choice in `config.json`.
  - The interface can be switched with the language button in the bottom-right corner.
- **Automatic detection and folder picker**
  - Pick the game's `Win64` folder manually. If you pick the game root, the manager finds its single `Win64` folder automatically.
  - Detects UE4SS files: `dwmapi.dll`, `UE4SS.dll` (in `ue4ss/` or next to the game executable), and `ue4ss/Mods`.
  - Scans the registry for the Steam installation, parses `steamapps/libraryfolders.vdf`, and looks for Steam games that already have UE4SS installed.
  - Remembers the last selected folder in `config.json`.
- **Mod list and one-click toggling**
  - Lists every directory under `ue4ss/Mods/`, ignoring service folders such as `shared`.
  - Each mod has an enable switch. Enabling creates an empty `ue4ss/Mods/<ModName>/enabled.txt`; disabling removes it.
  - When `ue4ss/Mods/mods.txt` exists, the switch also updates/creates the matching `<ModName> : 1/0` line. Comments, other lines, spacing, and CRLF/LF line endings are preserved.
  - **Install mod from .zip**: finds every folder that contains `Scripts/main.lua` (even with extra outer folders), normalizes the name, strips archive nesting, and installs the mod into `ue4ss/Mods/<ModName>/`. Root-level `Scripts/main.lua` archives are named after the ZIP file. Path traversal and invalid archives are rejected. ZIPs can contain several mods.
  - **Open mod folder** and **Delete mod** buttons. Deleting a mod also removes its line from `mods.txt`.
- **Lua keybind conflict scanner**
  - Reads `Scripts/**/*.lua` only from **enabled** mods.
  - Extracts literal `RegisterKeyBind(Key.X, ...)` and `RegisterKeyBindAsync(Key.X, ...)` calls, including modifier tables such as `{ModifierKey.CONTROL, ModifierKey.ALT}`.
  - Ignores Lua comments and strings while scanning, so commented-out/in-string calls do not create false conflicts.
  - Shows a table of combinations, mods, and source files.
  - A red warning banner highlights every combination used by more than one active mod, for example: `Конфликт клавиши LAlt: используется одновременно в ClientAdmin, AdminTools`.
- **Quick UE4SS settings**
  - Switches for `bUseUObjectArrayCache` and `EnableAutoReloadingLuaMods` in `UE4SS-settings.ini`.
  - Preserves comments, unrelated options, and line endings. A one-time `.bak` backup is created before the first modification.
- **Install / Update UE4SS from GitHub**
  - Queries `https://api.github.com/repos/UE4SS-RE/RE-UE4SS/releases/latest` via `urllib`.
  - Selects the normal `UE4SS_v*.zip` release archive and explicitly excludes `zDEV` and `PDB` assets.
  - Shows download progress in the window, then extracts into the selected Win64 folder.
  - **Existing files inside `ue4ss/Mods` are never overwritten** (this includes `mods.txt` and all user mod files). Missing stock files that do not exist yet may be added. The rest of the UE4SS installation is updated.
  - Network/download errors and cancellation are handled without freezing the UI.

## Requirements

- Windows 10/11
- Python 3.11 or newer (for running from source)
- `customtkinter` (runtime)
- `pyinstaller` (build only)
- Internet access for the UE4SS GitHub download

## Run from source

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Alternatively, if dependencies are already installed:

```powershell
python main.py
```

## Build the portable EXE

Run `build.bat` from the project directory, or run the PyInstaller command directly:

```powershell
python -m PyInstaller --noconfirm --clean --noconsole --onefile --collect-all customtkinter --name UE4SS-Mod-Manager main.py
```

Output:

```text
dist\UE4SS-Mod-Manager.exe
```

`build.bat` checks for Python and the dependencies, installs `requirements.txt` if needed, runs the same PyInstaller build, and verifies that the EXE exists.

## Usage

1. On first launch, choose **English** or **Русский** in the language dialog. You can change it later with the language button in the bottom-right corner.
2. Click **Choose Win64 folder** (choose the folder containing `*-Win64-Shipping.exe` and `ue4ss/`), or click **Find Steam games**.
3. Check the status chips at the top: `dwmapi.dll`, `UE4SS.dll`, and `ue4ss/Mods`. If UE4SS is missing, install it with **Install / Update UE4SS (GitHub)**.
4. Toggle mods in the left panel. The keybind list and conflict banner on the right update immediately.
5. Use **+ Install mod from .zip** to add a mod. Mods are installed disabled if the archive does not carry an enabled flag; enable them with the switch.
6. Use the two switches at the bottom right for `bUseUObjectArrayCache` and `EnableAutoReloadingLuaMods`.

## Configuration and safety notes

- The last selected Win64 path and the chosen interface language are stored in `%APPDATA%\UE4SS-Mod-Manager\config.json`. The manager does not store mod contents anywhere else.
- The app never starts a game. It only reads/writes files selected by the user and downloads the official UE4SS release when you press the update button.
- `enabled.txt` is synchronized with `mods.txt` for compatibility with both UE4SS v3/v4 style setups.
- The keybind scanner is static and resolves only literal `Key.*` / `ModifierKey.*` names. Calls whose key comes from a variable (for example the built-in `Keybinds` mod table) cannot be resolved statically and are skipped. `RegisterKeyBindAsync` with literal keys is supported.
- The updater keeps existing files in `ue4ss/Mods`, but non-mod release files (including `UE4SS-settings.ini`, `dwmapi.dll`, and `ue4ss/UE4SS.dll`) are updated from the downloaded archive.
- GitHub's unauthenticated API has a small rate limit; if you update many times in a row, wait and try again.

## Tests

```powershell
python -m unittest discover -s tests -v
python -m compileall -q main.py core ui
```

The tests use temporary directories only and cover mod scanning, archive installation, keybind parsing/conflicts, INI editing, UPDATER asset selection, download progress/cancellation, safe extraction, configuration, English/Russian translation catalogs, first-launch language persistence, runtime language switching, and UI smoke tests in both languages. Temporary test folders are removed automatically.

## Project structure

```text
.
├── main.py
├── core/
│   ├── config.py
│   ├── i18n.py
│   ├── keybind_analyzer.py
│   ├── mod_manager.py
│   ├── scanner.py
│   ├── settings.py
│   ├── text_files.py
│   └── ue4ss_updater.py
├── ui/
│   ├── __init__.py
│   └── app.py
├── tests/
├── docs/
│   ├── ui-screenshot.png
│   ├── language-dialog.png
│   └── ui-schematic.svg
├── build.bat
├── requirements.txt
├── README.md
├── LICENSE
└── .gitignore
```

## License

MIT License. See [LICENSE](LICENSE).

---

<a id="russian"></a>

# UE4SS Mod & Keybind Conflict Manager

Лёгкая настольная утилита для Windows для игр на Unreal Engine 4/5 с установленным UE4SS v3/v4. Управляет модами UE4SS, собирает горячие клавиши модов, предупреждает о конфликтах между активными модами, быстро меняет два полезных параметра `UE4SS-settings.ini` и устанавливает/обновляет UE4SS из официального релиза на GitHub.

![Скриншот интерфейса с демонстрационными модами](docs/ui-screenshot.png)

*Реальное окно приложения с демонстрационными данными. Векторная схема компоновки также доступна в [`docs/ui-schematic.svg`](docs/ui-schematic.svg).*

## Скачать

Версия **1.0.1** доступна на [странице релизов GitHub](https://github.com/Ronik3/ue4ss-mod-manager/releases/latest). В релизе лежит портативный `UE4SS-Mod-Manager.exe`; Python для запуска не нужен.

## Возможности

![Окно выбора языка при первом запуске](docs/language-dialog.png)

*При первом запуске приложение спрашивает язык на английском.*

- **Двуязычный интерфейс (English / Русский)**
  - При первом запуске приложение на английском спрашивает, выбрать **English** или **Русский**, и запоминает выбор в `config.json`.
  - Язык интерфейса можно сменить кнопкой в правом нижнем углу.
- **Автоопределение и выбор папки игры**
  - Ручной выбор папки `Win64`. Если выбрать корень игры, менеджер сам найдёт внутри единственную папку `Win64`.
  - Проверка файлов UE4SS: `dwmapi.dll`, `UE4SS.dll` (в `ue4ss/` или рядом с исполняемым файлом игры) и `ue4ss/Mods`.
  - Поиск установленного Steam через реестр, разбор `steamapps/libraryfolders.vdf` и поиск игр Steam, где уже есть UE4SS.
  - Последняя выбранная папка сохраняется в `config.json`.
- **Список модов и переключение в один клик**
  - Показывает все подпапки в `ue4ss/Mods/`, игнорируя служебные вроде `shared`.
  - У каждого мода есть переключатель. Включение создаёт пустой `ue4ss/Mods/<ИмяМода>/enabled.txt`; выключение удаляет его.
  - Если существует `ue4ss/Mods/mods.txt`, переключатель также обновляет/создаёт строку `<ИмяМода> : 1/0`. Комментарии, остальные строки, пробелы и окончания строк CRLF/LF сохраняются.
  - **Установить мод из .zip**: находит все папки с `Scripts/main.lua` (даже при лишней внешней вложенности), очищает имя, убирает лишние корневые папки архива и кладёт мод в `ue4ss/Mods/<ИмяМода>/`. Архив с `Scripts/main.lua` в корне получает имя ZIP-файла. Path traversal и некорректные архивы отклоняются. В одном ZIP может быть несколько модов.
  - Кнопки **Открыть папку** и **Удалить**. При удалении мода удаляется и его строка из `mods.txt`.
- **Сканер конфликтов горячих клавиш Lua**
  - Читает `Scripts/**/*.lua` только **включённых** модов.
  - Извлекает литеральные вызовы `RegisterKeyBind(Key.X, ...)` и `RegisterKeyBindAsync(Key.X, ...)`, включая таблицы модификаторов вида `{ModifierKey.CONTROL, ModifierKey.ALT}`.
  - Игнорирует комментарии и строки Lua, поэтому закомментированные/строковые вызовы не создают ложных конфликтов.
  - Показывает таблицу комбинаций, модов и файлов.
  - Красный баннер предупреждает о каждой комбинации, используемой более чем одним активным модом, например: `Конфликт клавиши LAlt: используется одновременно в ClientAdmin, AdminTools`.
- **Быстрые настройки UE4SS**
  - Переключатели `bUseUObjectArrayCache` и `EnableAutoReloadingLuaMods` в `UE4SS-settings.ini`.
  - Сохраняются комментарии, остальные параметры и окончания строк. Перед первой правкой создаётся резервная копия `.bak`.
- **Установка / обновление UE4SS с GitHub**
  - Запрос `https://api.github.com/repos/UE4SS-RE/RE-UE4SS/releases/latest` через `urllib`.
  - Выбирается обычный архив `UE4SS_v*.zip`; сборки `zDEV` и `PDB` явно исключаются.
  - Прогресс скачивания показывается в окне, затем архив распаковывается в выбранную папку Win64.
  - **Существующие файлы в `ue4ss/Mods` никогда не перезаписываются** (включая `mods.txt` и все файлы пользовательских модов). Недостающие стандартные файлы, которых ещё не было, могут быть добавлены. Остальная часть установки UE4SS обновляется.
  - Ошибки сети/скачивания и отмена обрабатываются без зависания интерфейса.

## Требования

- Windows 10/11
- Python 3.11 или новее (для запуска из исходников)
- `customtkinter` (для работы)
- `pyinstaller` (только для сборки)
- Доступ в интернет для загрузки UE4SS с GitHub

## Запуск из исходников

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Если зависимости уже установлены:

```powershell
python main.py
```

## Сборка портативного EXE

Запустите `build.bat` из папки проекта или выполните команду PyInstaller напрямую:

```powershell
python -m PyInstaller --noconfirm --clean --noconsole --onefile --collect-all customtkinter --name UE4SS-Mod-Manager main.py
```

Результат:

```text
dist\UE4SS-Mod-Manager.exe
```

`build.bat` проверяет наличие Python и зависимостей, при необходимости устанавливает `requirements.txt`, запускает ту же сборку PyInstaller и проверяет, что EXE появился.

## Использование

1. При первом запуске выберите **English** или **Русский** в окне выбора языка. Позже язык можно сменить кнопкой в правом нижнем углу.
2. Нажмите **Выбрать папку Win64** (папка с `*-Win64-Shipping.exe` и `ue4ss/`) или **Найти игры Steam**.
3. Проверьте индикаторы вверху: `dwmapi.dll`, `UE4SS.dll` и `ue4ss/Mods`. Если UE4SS отсутствует, установите его кнопкой **Установить / Обновить UE4SS (GitHub)**.
4. Переключайте моды в левой панели — список горячих клавиш и баннер конфликтов справа обновляются сразу.
5. Для добавления мода используйте **+ Установить мод из .zip**. Если в архиве нет флага включения, мод установится выключенным; включите его переключателем.
6. Два переключателя в правом нижнем углу меняют `bUseUObjectArrayCache` и `EnableAutoReloadingLuaMods`.

## Конфигурация и безопасность

- Последний выбранный путь Win64 и выбранный язык интерфейса хранятся в `%APPDATA%\UE4SS-Mod-Manager\config.json`. Другие данные о модах менеджер нигде не сохраняет.
- Приложение никогда не запускает игру. Оно только читает/изменяет выбранные пользователем файлы и скачивает официальный релиз UE4SS по нажатию кнопки обновления.
- `enabled.txt` синхронизируется с `mods.txt` для совместимости с установками в стиле UE4SS v3/v4.
- Сканер горячих клавиш статический и понимает только литеральные имена `Key.*` / `ModifierKey.*`. Вызовы, где клавиша берётся из переменной (например, таблица встроенного мода `Keybinds`), статически разобрать нельзя — они пропускаются. `RegisterKeyBindAsync` с литеральными клавишами поддерживается.
- Обновление сохраняет существующие файлы в `ue4ss/Mods`, но остальные файлы релиза (включая `UE4SS-settings.ini`, `dwmapi.dll` и `ue4ss/UE4SS.dll`) заменяются файлами из скачанного архива.
- У неавторизованного GitHub API небольшой лимит запросов; если обновлять слишком часто подряд, подождите и повторите.

## Тесты

```powershell
python -m unittest discover -s tests -v
python -m compileall -q main.py core ui
```

Тесты используют только временные каталоги и проверяют сканирование модов, установку архивов, разбор и конфликты горячих клавиш, редактирование INI, выбор ассета обновления, прогресс/отмену загрузки, безопасную распаковку, конфигурацию, каталоги переводов English/Русский, сохранение выбора языка при первом запуске, переключение языка в работающем приложении и GUI smoke-тесты на обоих языках. Временные папки удаляются автоматически.

## Структура проекта

```text
.
├── main.py
├── core/
│   ├── config.py
│   ├── i18n.py
│   ├── keybind_analyzer.py
│   ├── mod_manager.py
│   ├── scanner.py
│   ├── settings.py
│   ├── text_files.py
│   └── ue4ss_updater.py
├── ui/
│   ├── __init__.py
│   └── app.py
├── tests/
├── docs/
│   ├── ui-screenshot.png
│   ├── language-dialog.png
│   └── ui-schematic.svg
├── build.bat
├── requirements.txt
├── README.md
├── LICENSE
└── .gitignore
```

## Лицензия

MIT License. См. [LICENSE](LICENSE).
