@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.11+ was not found in PATH.
    pause
    exit /b 1
)

python -c "import customtkinter, PyInstaller" >nul 2>nul
if errorlevel 1 (
    echo Installing runtime and build dependencies...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Dependency installation failed.
        pause
        exit /b 1
    )
)

echo Building UE4SS-Mod-Manager.exe...
python -m PyInstaller --noconfirm --clean --noconsole --onefile --collect-all customtkinter --name UE4SS-Mod-Manager main.py
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    pause
    exit /b 1
)

if not exist "dist\UE4SS-Mod-Manager.exe" (
    echo [ERROR] Build did not produce dist\UE4SS-Mod-Manager.exe.
    pause
    exit /b 1
)

echo.
echo Done: dist\UE4SS-Mod-Manager.exe
endlocal
