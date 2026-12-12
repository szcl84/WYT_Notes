@echo off
rem Starts the authoritative game server. See _launch.bat for details.
setlocal
set "GAME_TARGET=server"
call "%~dp0_launch.bat" %*