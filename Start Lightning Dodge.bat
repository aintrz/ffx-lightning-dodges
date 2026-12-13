@echo off
setlocal EnableExtensions
cd /d "%~dp0"

call :resolve_python
if not "%PYEXE%"=="" goto have_python

echo Python 3.10 or newer was not found.
echo Installing Python 3.12...
where winget >nul 2>&1
if errorlevel 1 goto no_winget

winget install --id Python.Python.3.12 -e --scope user --accept-package-agreements --accept-source-agreements
call :resolve_python
if not "%PYEXE%"=="" goto have_python

echo.
echo Python was installed, but this window cannot see it yet.
echo Close this window and double-click Start Lightning Dodge.bat again.
pause
exit /b 1

:no_winget
echo.
echo winget is not available, so Python could not be installed automatically.
echo Install Python 3.10 or newer from https://www.python.org/downloads/windows/
echo Turn on "Add python.exe to PATH", then run this file again.
pause
exit /b 1

:have_python
echo Using %PYEXE%
echo Installing Python requirements...
"%PYEXE%" -m pip install --disable-pip-version-check -r "%~dp0requirements.txt"
if errorlevel 1 goto try_ensurepip
goto check_tk

:try_ensurepip
"%PYEXE%" -m ensurepip --upgrade
if errorlevel 1 goto pip_failed
"%PYEXE%" -m pip install --disable-pip-version-check -r "%~dp0requirements.txt"
if errorlevel 1 goto pip_failed

:check_tk
"%PYEXE%" -c "import tkinter" >nul 2>&1
if errorlevel 1 (
  echo.
  echo This Python has no tkinter. Install the official Python from python.org.
  echo The Windows Store build sometimes leaves the window toolkit out.
  pause
  exit /b 1
)

call :launch
exit /b 0

:pip_failed
echo.
echo Could not install requirements from requirements.txt.
pause
exit /b 1

:launch
for %%I in ("%PYEXE%") do set "PYDIR=%%~dpI"
if exist "%PYDIR%pythonw.exe" (
  start "" "%PYDIR%pythonw.exe" "%~dp0lightning_dodge.py"
  exit /b 0
)
start "" "%PYEXE%" "%~dp0lightning_dodge.py"
exit /b 0

:resolve_python
set "PYEXE="
where py >nul 2>&1
if not errorlevel 1 call :python_from py -3
if not "%PYEXE%"=="" exit /b 0
if exist "%LocalAppData%\Programs\Python\Launcher\py.exe" (
  call :python_from "%LocalAppData%\Programs\Python\Launcher\py.exe" -3
)
if not "%PYEXE%"=="" exit /b 0
exit /b 1

:python_from
set "PYEXE="
set "LAUNCHER=%~1"
set "LAUNCHER_ARG=%~2"
for /f "delims=" %%E in ('call "%LAUNCHER%" %LAUNCHER_ARG% -c "import sys; print(sys.executable) if sys.version_info >= (3, 10) else None"') do set "PYEXE=%%E"
exit /b 0
