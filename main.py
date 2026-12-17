"""Entry point for UE4SS Mod & Keybind Conflict Manager."""

from __future__ import annotations

import sys


def _enable_windows_dpi_awareness() -> None:
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        # Older Windows versions may not provide shcore; customtkinter's
        # own DPI handling is still sufficient.
        pass


def main() -> None:
    _enable_windows_dpi_awareness()
    try:
        from ui.app import run
    except ImportError as exc:
        try:
            from tkinter import Tk, messagebox

            root = Tk()
            root.withdraw()
            messagebox.showerror(
                "UE4SS Mod Manager",
                "Could not start the interface. / Не удалось запустить интерфейс.\n"
                f"{exc}\n\n"
                "Install dependencies / Установите зависимости:\n"
                "pip install -r requirements.txt",
            )
            root.destroy()
        except Exception:
            pass
        raise SystemExit(1) from exc
    run()


if __name__ == "__main__":
    main()
