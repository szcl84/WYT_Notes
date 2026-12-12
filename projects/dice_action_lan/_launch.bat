@echo off
rem =====================================================================
rem  way to be lord  --  launcher
rem
rem  Why this exists:
rem    The venv this game was developed in lives one level up, in the
rem    notes repo. Copy the game folder somewhere else and that venv is
rem    not there any more, so the old scripts fell back to plain
rem    "python" -- which on this machine is the Microsoft Store stub: it
rem    exits with code 9009 and prints nothing, so the window just
rem    flashed and closed.
rem
rem  Strategy:
rem    1. use any nearby .venv that already imports pygame
rem    2. else scan installed Python folders and PATH for one that does
rem    3. else build a private .venv inside this folder, install
rem       pygame-ce into it, then run
rem =====================================================================
setlocal
cd /d "%~dp0"
if not defined GAME_TARGET set "GAME_TARGET=client"

set "PYEXE="

call :check "%~dp0.venv\Scripts\python.exe"
call :check "%~dp0..\.venv\Scripts\python.exe"
call :check "%~dp0..\..\.venv\Scripts\python.exe"
call :check "%~dp0..\..\..\.venv\Scripts\python.exe"
if defined PYEXE goto run

call :scan "%APPDATA%\uv\python"
if defined PYEXE goto run
call :scan "%LOCALAPPDATA%\uv\python"
if defined PYEXE goto run
call :scan "%LOCALAPPDATA%\Programs\Python"
if defined PYEXE goto run
call :scanpat "%ProgramFiles%\Python*"
if defined PYEXE goto run
call :scanpat "%ProgramFiles(x86)%\Python*"
if defined PYEXE goto run
call :scanpat "C:\Python3*"
if defined PYEXE goto run
call :checkcmd python
if defined PYEXE goto run
call :checkcmd python3
if defined PYEXE goto run
call :checkcmd py
if defined PYEXE goto run

echo.
echo [setup] No Python with pygame was found.
echo [setup] Building a private .venv inside this folder ...
set "BASEPY="
call :basicscan "%APPDATA%\uv\python"
if not defined BASEPY call :basicscan "%LOCALAPPDATA%\uv\python"
if not defined BASEPY call :basicscan "%LOCALAPPDATA%\Programs\Python"
if not defined BASEPY call :basicscanpat "%ProgramFiles%\Python*"
if not defined BASEPY call :basicscanpat "C:\Python3*"
if not defined BASEPY call :basiccmd py
if not defined BASEPY call :basiccmd python
if not defined BASEPY call :basiccmd python3
if not defined BASEPY goto nopython

echo [setup] base python: %BASEPY%
%BASEPY% -m venv "%~dp0.venv"
if not exist "%~dp0.venv\Scripts\python.exe" goto venvfail
set NEWPY="%~dp0.venv\Scripts\python.exe"
%NEWPY% -m pip install --disable-pip-version-check --quiet --upgrade pip
%NEWPY% -m pip install --disable-pip-version-check --quiet pygame-ce
%NEWPY% -c "import pygame" >nul 2>&1
if errorlevel 1 goto pipfail
set PYEXE="%~dp0.venv\Scripts\python.exe"
echo [setup] done.

:run
echo [run] python: %PYEXE%
echo [run] script: %GAME_TARGET%.py
%PYEXE% "%GAME_TARGET%.py" %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
  echo.
  echo [exit] code %RC%
  pause
)
endlocal & exit /b %RC%

:nopython
echo.
echo [error] No usable Python found on this machine.
echo         Install Python 3.11 or newer from https://www.python.org/downloads/
echo         and tick "Add python.exe to PATH", then run this file again.
echo.
pause
exit /b 1

:venvfail
echo.
echo [error] Could not create .venv in this folder.
echo         Check that the folder is writable and try again.
echo.
pause
exit /b 1

:pipfail
echo.
echo [error] Installing pygame-ce failed.
echo         Check the network connection, then run this file again.
echo.
pause
exit /b 1

rem ---------------------------------------------------------------- helpers
:check
if defined PYEXE exit /b
if not exist %1 exit /b
%1 -c "import pygame" >nul 2>&1
if not errorlevel 1 set "PYEXE=%1"
exit /b

:scan
if defined PYEXE exit /b
if not exist "%~1" exit /b
for /d %%D in ("%~1\*") do call :check "%%~fD\python.exe"
exit /b

:scanpat
if defined PYEXE exit /b
for /d %%D in ("%~1") do call :check "%%~fD\python.exe"
exit /b

:checkcmd
if defined PYEXE exit /b
%~1 -c "import pygame" >nul 2>&1
if not errorlevel 1 set "PYEXE=%~1"
exit /b

:basicscan
if defined BASEPY exit /b
if not exist "%~1" exit /b
for /d %%D in ("%~1\*") do call :basic "%%~fD\python.exe"
exit /b

:basicscanpat
if defined BASEPY exit /b
for /d %%D in ("%~1") do call :basic "%%~fD\python.exe"
exit /b

:basic
if defined BASEPY exit /b
if not exist %1 exit /b
%1 -c "import sys" >nul 2>&1
if not errorlevel 1 set "BASEPY=%1"
exit /b

:basiccmd
if defined BASEPY exit /b
%~1 -c "import sys" >nul 2>&1
if not errorlevel 1 set "BASEPY=%~1"
exit /b