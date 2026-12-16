@echo off
rem ============================================================================
rem  Open Ultron - one-click Windows installer
rem
rem  What this does:
rem    1. Checks for Python 3.11+, Node.js 22+ and Git
rem    2. Clones (or updates) the OpenUltron repo next to this file
rem    3. Creates the virtual environment with uv and installs dependencies
rem    4. Installs the HUD frontend packages
rem    5. Prints the next steps
rem
rem  What this does NOT do:
rem    - It never downloads installers by itself. If something is missing it
rem      prints the official download page and stops, so you stay in control.
rem    - It does not ask for or store any API keys.
rem ============================================================================
setlocal EnableExtensions
title Install Open Ultron

set "REPO_URL=https://github.com/codeWithNitish01/OpenUltron.git"
set "INSTALL_DIR=%~dp0OpenUltron"
set "FAILED="

echo.
echo  ============================================================
echo   Open Ultron installer
echo  ============================================================
echo.

rem ---------------------------------------------------------------------------
rem  1. Prerequisite checks
rem ---------------------------------------------------------------------------
call :check_python
if defined FAILED goto :missing
call :check_node
if defined FAILED goto :missing
call :check_git
if defined FAILED goto :missing

rem ---------------------------------------------------------------------------
rem  2. Clone or update
rem ---------------------------------------------------------------------------
if exist "%INSTALL_DIR%\.git" (
    echo [ok] Existing install found, updating...
    git -C "%INSTALL_DIR%" pull --ff-only
    if errorlevel 1 (
        echo [!!] Update failed. Your local changes may be in the way.
        echo      Fix them, or delete the OpenUltron folder and run this again.
        goto :fail
    )
) else (
    echo [..] Downloading Open Ultron into "%INSTALL_DIR%" ...
    git clone "%REPO_URL%" "%INSTALL_DIR%"
    if errorlevel 1 (
        echo [!!] Clone failed. Check your internet connection and try again.
        goto :fail
    )
)
cd /d "%INSTALL_DIR%"

rem ---------------------------------------------------------------------------
rem  3. Python environment (uv)
rem ---------------------------------------------------------------------------
where uv >nul 2>nul
if errorlevel 1 (
    echo [..] Installing uv ^(Python package manager^) with pip...
    python -m pip install --user uv
    if errorlevel 1 (
        echo [!!] Could not install uv. Try manually:  python -m pip install uv
        goto :fail
    )
)
echo [..] Installing Ultron dependencies ^(this can take a few minutes^)...
uv sync --extra desktop --extra voice --extra ultron-desktop --extra browser
if errorlevel 1 (
    echo [!!] Dependency install failed. Scroll up for the exact error.
    goto :fail
)

rem ---------------------------------------------------------------------------
rem  4. Frontend
rem ---------------------------------------------------------------------------
echo [..] Installing HUD frontend packages...
pushd frontend
call npm install
if errorlevel 1 (
    popd
    echo [!!] Frontend install failed. If it mentions npm version, run:
    echo        npm install -g npm@11.19.0
    echo      then run this installer again.
    goto :fail
)
popd

rem ---------------------------------------------------------------------------
rem  5. Next steps
rem ---------------------------------------------------------------------------
echo.
echo  ============================================================
echo   Installed successfully.
echo  ============================================================
echo.
echo   Next steps:
echo     1. Optional offline brain: install Ollama from
echo          https://ollama.com/download
echo        then run:  ollama pull qwen3.5:2b
echo     2. Optional free cloud brain: get a free key at
echo          https://build.nvidia.com   ^(NVIDIA Nemotron^)
echo          https://openrouter.ai      ^(OpenRouter free models^)
echo        and follow step 4-5 in README.md. Never share your keys.
echo     3. Start Ultron: double-click "Start Ultron.cmd" in
echo          %INSTALL_DIR%
echo     4. Say "Ultron" and ask something.
echo.
pause
exit /b 0

rem ---------------------------------------------------------------------------
rem  Helpers
rem ---------------------------------------------------------------------------
:check_python
where python >nul 2>nul
if errorlevel 1 (
    echo [!!] Python not found.
    echo      Install Python 3.11 or newer from the official site:
    echo        https://www.python.org/downloads/
    echo      Tick "Add python.exe to PATH" during setup, then re-run this file.
    set "FAILED=1"
    goto :eof
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 (
    echo [!!] Your Python is older than 3.11.
    echo      Install a newer Python from: https://www.python.org/downloads/
    set "FAILED=1"
    goto :eof
)
for /f "tokens=*" %%v in ('python --version 2^>^&1') do echo [ok] %%v
goto :eof

:check_node
where node >nul 2>nul
if errorlevel 1 (
    echo [!!] Node.js not found.
    echo      Install Node.js 22 or newer ^(LTS^) from the official site:
    echo        https://nodejs.org/
    echo      Then re-run this file.
    set "FAILED=1"
    goto :eof
)
node -e "process.exit(parseInt(process.versions.node) >= 22 ? 0 : 1)"
if errorlevel 1 (
    echo [!!] Your Node.js is older than 22.
    echo      Install Node.js 22+ ^(LTS^) from: https://nodejs.org/
    set "FAILED=1"
    goto :eof
)
for /f "tokens=*" %%v in ('node --version') do echo [ok] Node.js %%v
goto :eof

:check_git
where git >nul 2>nul
if errorlevel 1 (
    echo [!!] Git not found.
    echo      Install Git from the official site:
    echo        https://git-scm.com/download/win
    echo      Then re-run this file.
    set "FAILED=1"
    goto :eof
)
for /f "tokens=*" %%v in ('git --version') do echo [ok] %%v
goto :eof

:missing
echo.
echo  Install the missing item above, then run this file again.
echo  Nothing was downloaded or changed.
echo.
pause
exit /b 1

:fail
echo.
echo  Installation stopped. Nothing else was changed.
echo.
pause
exit /b 1
