@echo off
setlocal EnableExtensions

echo ============================================================
echo   LOGIN AUTOMATION BOT
echo ============================================================
echo.

REM ------------------------------------------------------------
REM 1) Python finden
REM ------------------------------------------------------------
where python >nul 2>&1
if errorlevel 1 (
    echo [FEHLER] Python wurde nicht gefunden!
    echo Bitte Python 3.12+ installieren und "Add to PATH" aktivieren.
    echo.
    pause
    exit /b 1
)

set "PYTHON_EXE=python"
echo [INFO] System-Python im PATH gefunden.

echo [INFO] Wechsle in Skript-Verzeichnis: "%~dp0"
cd /d "%~dp0"

echo.
echo ------------------------------------------------------------
echo PRUEFE PIP
echo ------------------------------------------------------------

"%PYTHON_EXE%" -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [WARN] pip nicht vorhanden -> versuche ensurepip...
    "%PYTHON_EXE%" -m ensurepip --upgrade
)

"%PYTHON_EXE%" -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [FEHLER] pip konnte nicht eingerichtet werden.
    echo Bitte Python neu installieren.
    echo.
    pause
    exit /b 1
)

echo [INFO] pip OK

echo.
echo ------------------------------------------------------------
echo PRUEFE SELENIUM
echo ------------------------------------------------------------

"%PYTHON_EXE%" -c "import selenium" >nul 2>&1
if errorlevel 1 (
    echo [WARN] selenium nicht installiert -> installiere...
    "%PYTHON_EXE%" -m pip install --upgrade selenium
    if errorlevel 1 (
        echo [FEHLER] selenium konnte nicht installiert werden.
        echo Moegliche Ursache: Proxy / kein Internet.
        echo.
        pause
        exit /b 1
    )
) else (
    echo [INFO] selenium bereits installiert.
)

echo.
echo ------------------------------------------------------------
echo STARTE BOT
echo ------------------------------------------------------------
echo.

"%PYTHON_EXE%" login_bot.py
set EXITCODE=%ERRORLEVEL%

echo.
if "%EXITCODE%"=="0" (
    echo [ERGEBNIS] OK
) else (
    echo [ERGEBNIS] FEHLGESCHLAGEN - Screenshot siehe .\output\
)

echo.
pause
exit /b %EXITCODE%