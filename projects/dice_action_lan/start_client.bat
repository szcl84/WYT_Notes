@echo off
rem Starts the pygame client. See _launch.bat for details.
setlocal
set "GAME_TARGET=client"
call "%~dp0_launch.bat" %*