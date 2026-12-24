@echo off
rem Rattlebox: double-click to build and play. Needs the "Rattlebox" WSL distribution, or the one that
rem RB_DISTRO names.
setlocal
if not defined RB_DISTRO set "RB_DISTRO=Rattlebox"
for /f "usebackq delims=" %%i in (`wsl.exe -d %RB_DISTRO% -- wslpath -a "%~dp0."`) do set "HERE=%%i"
wsl.exe -d %RB_DISTRO% -- bash "%HERE%/rattlebox.sh" %*
if errorlevel 1 pause
