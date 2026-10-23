@echo off
rem Steam 下载期间阻止睡眠（可熄屏）。关闭本窗口即解除。
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0steam-keepawake.ps1" %*
pause
