@echo off
rem Rattlebox setup from Windows. Runs tools/setup.sh in the WSL distribution.
rem Usage:  tools\setup.bat [--bootstrap] [--no-build]
rem Set RB_DISTRO to use a different distribution name (default: Rattlebox).
setlocal
if "%RB_DISTRO%"=="" set "RB_DISTRO=Rattlebox"
wsl.exe -d %RB_DISTRO% -u root -- true >nul 2>&1
if errorlevel 1 (
    echo The WSL distribution "%RB_DISTRO%" was not found. Make it one time, then run this file again:
    echo     wsl --install -d Ubuntu-24.04 --name %RB_DISTRO%
    exit /b 1
)
set "ROOT=%~dp0.."
set "ROOT=%ROOT:\=/%"
for /f "usebackq delims=" %%i in (`wsl.exe -d %RB_DISTRO% -- wslpath -a "%ROOT%"`) do set "HERE=%%i"
wsl.exe -d %RB_DISTRO% -u root -- bash "%HERE%/tools/setup.sh" %*
exit /b %errorlevel%
