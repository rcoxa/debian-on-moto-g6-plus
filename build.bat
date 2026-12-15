@echo off
rem SPDX-License-Identifier: GPL-2.0-only
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "result=1"
if not "%~3"=="" goto usage
if /i "%~1"=="check" goto check
if not "%~1"=="" goto compile
echo Debian on the Moto G6 Plus - host checks only
echo [1] Check files with Windows Python
echo [2] Compile with an existing Debian WSL distribution
echo [3] Compile with an existing Ubuntu-24.04 WSL distribution
echo [4] Exit
choice /c 1234 /n /m "Choose 1 to 4: "
if errorlevel 4 goto cancel
if errorlevel 3 goto ubuntu
if errorlevel 2 goto debian
if errorlevel 1 goto check
goto done
:debian
set "distro=Debian"
goto wsl
:ubuntu
set "distro=Ubuntu-24.04"
goto wsl
:compile
set "distro=%~1"
:wsl
where wsl.exe >nul 2>&1 || goto usage
set distro | findstr /r /x "distro=[A-Za-z0-9][A-Za-z0-9._-]*" >nul || goto usage
echo Running the Linux compiler in WSL. No USB device is needed.
if defined EVERT_WSL_USER goto named
wsl.exe -d %distro% --exec bash ./build.sh "%~2"
goto record
:named
set EVERT_WSL_USER | findstr /r /x "EVERT_WSL_USER=[a-z_][a-z0-9_-]*" >nul || goto usage
wsl.exe -d %distro% --user %EVERT_WSL_USER% --exec bash ./build.sh "%~2"
goto record
:check
set "python=python"
where py.exe >nul 2>&1 && set "python=py -3"
%python% -B tests\check.py || goto done
%python% -B tests\test_privacy.py
:record
set "result=%errorlevel%"
goto done
:cancel
set "result=0"
goto done
:usage
echo Usage: build.bat check   or   build.bat DISTRO [LINUX_SOURCE_PATH]
:done
if not "%result%"=="0" echo Check the prerequisites and error messages in docs\build.md.
if "%~1"=="" pause
popd
exit /b %result%
