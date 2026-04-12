@echo off
REM ══════════════════════════════════════════════════════════════
REM Claude Talk -- Windows Source Runner
REM Use this for development/testing on Windows.
REM Note: xdotool/xclip are Linux-only. Windows requires
REM alternative input simulation (pyautogui or similar).
REM ══════════════════════════════════════════════════════════════

echo === Claude Talk -- Windows Source Runner ===

REM Activate conda
call %USERPROFILE%\miniconda3\Scripts\activate.bat base 2>nul

REM Set CPU inference (no CUDA on most Windows setups without manual config)
if not defined VD_DEVICE set VD_DEVICE=cuda
if not defined VD_COMPUTE set VD_COMPUTE=float16

set PYTHONUNBUFFERED=1

echo.
echo NOTE: Claude Talk requires xdotool and xclip for text input.
echo On Windows, you may need to use VD_TYPE_METHOD=clipboard with
echo alternative clipboard tools, or run under WSL2.
echo.

python "%~dp0voice-daemon.py" %*
