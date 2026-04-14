@echo off
chcp 65001 >nul
setlocal
:: ─────────────────────────────────────────────────────────────
:: _test_launch.bat  –  Isolate and test app launch independently
:: ─────────────────────────────────────────────────────────────
:: EDIT THIS: Set to the full path of your target .exe
set TARGET_APP=C:\Apps\MyDesktopApp\MyDesktopApp.exe
set CERT_PEM=%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem
set PROXY_HOST=127.0.0.1
set PROXY_PORT=8080

echo.
echo  ============================================================
echo   TEST: Launch target app with proxy env vars
echo  ============================================================
echo.
echo  TARGET_APP = %TARGET_APP%
echo.

:: Check exe exists
if not exist "%TARGET_APP%" (
    echo  [FAIL] Exe NOT found at path above.
    pause & exit /b 1
)
echo  [OK] Exe found.
echo.

:: Extract directory
for %%F in ("%TARGET_APP%") do set TARGET_APP_DIR=%%~dpF
echo  TARGET_APP_DIR = %TARGET_APP_DIR%
echo.

:: Set env vars exactly as start_capture.bat does
set HTTPS_PROXY=http://%PROXY_HOST%:%PROXY_PORT%
set HTTP_PROXY=http://%PROXY_HOST%:%PROXY_PORT%
if exist "%CERT_PEM%" (
    set SSL_CERT_FILE=%CERT_PEM%
    set REQUESTS_CA_BUNDLE=%CERT_PEM%
    echo  [OK] SSL_CERT_FILE = %CERT_PEM%
) else (
    echo  [WARN] CERT_PEM not found: %CERT_PEM%
)
echo  [OK] HTTPS_PROXY = http://%PROXY_HOST%:%PROXY_PORT%
echo.

:: Show the exact command that will run
echo  Command to execute:
echo    start "Target App - Traffic Capture" /D "%TARGET_APP_DIR%" "%TARGET_APP%"
echo.
echo  Launching in 3 seconds...
timeout /t 3 >nul

start "Target App - Traffic Capture" /D "%TARGET_APP_DIR%" "%TARGET_APP%"
echo  [OK] start command returned. Errorlevel = %errorlevel%
echo.
echo  ─── What to check ─────────────────────────────────────────
echo   A new window titled "Target App - Traffic Capture" should have opened.
echo   If nothing appeared, there is a launch issue (see below).
echo.
echo  ─── If app did NOT appear ──────────────────────────────────
echo   Try running this command MANUALLY in a CMD window:
echo     start "Test" /D "%TARGET_APP_DIR%" "%TARGET_APP%"
echo.
echo   Or just double-clicking the exe:
echo     %TARGET_APP%
echo  ─────────────────────────────────────────────────────────────
pause
endlocal
