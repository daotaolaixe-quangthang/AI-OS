@echo off
chcp 65001 >nul
setlocal
title mitmproxy - All-in-One Traffic Capture

:: ============================================================
:: start_capture.bat - All-in-one mitmproxy traffic capture
:: Windows 10/11 compatible
:: Features:
::   - Auto-checks and installs mitmproxy if missing
::   - Auto-generates and installs CA cert if missing
::   - User selects capture mode: mitmdump / mitmproxy / mitmweb
::   - Prompts for target .exe path to launch with proxy env vars
::   - Starts capture tool in separate window
::   - Press ENTER (no Ctrl+C needed) to stop and cleanup
:: ============================================================

set PROXY_HOST=127.0.0.1
set PROXY_PORT=8080
set REG_PATH=HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings
set CERT_FILE=%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer
set CERT_PEM=%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem

:: Locate capture addon script (required for saving JSON)
set CAPTURE_SCRIPT=
if exist "%~dp0capture_addon.py" set CAPTURE_SCRIPT=%~dp0capture_addon.py

:: ============================================================
::  HEADER
:: ============================================================
echo.
echo  +----------------------------------------------------------+
echo  ^|      MITMPROXY ALL-IN-ONE TRAFFIC CAPTURE TOOL          ^|
echo  +----------------------------------------------------------+
echo  ^|  Proxy   : %PROXY_HOST%:%PROXY_PORT%                              ^|
echo  +----------------------------------------------------------+
echo.
echo  WORKFLOW:
echo    1. Auto-check mitmproxy + CA cert
echo    2. Choose capture mode ^(mitmdump / mitmproxy / mitmweb^)
echo    3. Enter path to target .exe ^(inherits proxy env vars^)
echo    4. Capture tool starts in new window, app auto-launches
echo    5. Press ENTER here to stop and restore internet
echo.
if defined CAPTURE_SCRIPT (
    echo  Addon   : %CAPTURE_SCRIPT%
    echo  Captures: %CD%\captures\
    echo  Tip: Run this bat FROM your project folder to save captures there.
) else (
    echo  Addon : ^[none^] - capture_addon.py not found
)
echo.

:: ============================================================
:: STEP 1/4  -  Locate mitmproxy tools
:: ============================================================
echo  +----------------------------------------------------------+
echo  ^|  STEP 1/4  -  Checking mitmproxy installation           ^|
echo  +----------------------------------------------------------+
echo.

set MITMDUMP=
set MITMPROXY_EXE=
set MITMWEB=

for /f "delims=" %%i in ('where mitmdump 2^>nul') do if not defined MITMDUMP set MITMDUMP=%%i

if not defined MITMDUMP (
    for %%p in (
        "%LOCALAPPDATA%\Programs\Python\Python313\Scripts\mitmdump.exe"
        "%LOCALAPPDATA%\Programs\Python\Python312\Scripts\mitmdump.exe"
        "%LOCALAPPDATA%\Programs\Python\Python311\Scripts\mitmdump.exe"
        "%LOCALAPPDATA%\Programs\Python\Python310\Scripts\mitmdump.exe"
        "%APPDATA%\Python\Python313\Scripts\mitmdump.exe"
        "%APPDATA%\Python\Python312\Scripts\mitmdump.exe"
        "C:\Python313\Scripts\mitmdump.exe"
        "C:\Python312\Scripts\mitmdump.exe"
        "C:\Python311\Scripts\mitmdump.exe"
    ) do (
        if exist %%p if not defined MITMDUMP set MITMDUMP=%%~p
    )
)

if not defined MITMDUMP goto :install_mitmproxy

:: Derive mitmproxy.exe and mitmweb.exe from same Scripts folder
for %%F in ("%MITMDUMP%") do set SCRIPTS_DIR=%%~dpF
if exist "%SCRIPTS_DIR%mitmproxy.exe" set MITMPROXY_EXE=%SCRIPTS_DIR%mitmproxy.exe
if exist "%SCRIPTS_DIR%mitmweb.exe"   set MITMWEB=%SCRIPTS_DIR%mitmweb.exe

echo  [OK] mitmproxy found.
echo       mitmdump  : %MITMDUMP%
if defined MITMPROXY_EXE echo       mitmproxy : %MITMPROXY_EXE%
if defined MITMWEB      echo       mitmweb   : %MITMWEB%
echo.
goto :check_cert

:: ============================================================
:install_mitmproxy
:: ============================================================
echo  [!] mitmproxy is NOT installed.
echo.
echo  Install command: pip install mitmproxy
echo.
set /p CONFIRM_INSTALL="  Auto-install now? (Y/N): "
if /i not "%CONFIRM_INSTALL%"=="Y" (
    echo  Aborted. Run manually: pip install mitmproxy
    pause
    exit /b 1
)
echo.
echo  Installing mitmproxy (may take 1-2 minutes)...
echo.
pip install mitmproxy
if errorlevel 1 python -m pip install mitmproxy
if errorlevel 1 (
    echo.
    echo  [ERROR] Installation failed. Try manually:
    echo    pip install mitmproxy
    pause
    exit /b 1
)
echo.
echo  [OK] Installed. Re-launching script...
timeout /t 2 >nul
endlocal
call "%~f0"
exit /b

:: ============================================================
:check_cert
:: ============================================================
echo  +----------------------------------------------------------+
echo  ^|  STEP 2/4  -  Checking CA certificate file             ^|
echo  +----------------------------------------------------------+
echo.

if exist "%CERT_FILE%" goto :cert_file_ok

echo  [!] CA cert not found. Running mitmdump 4s to generate...
echo.
start /b "" "%MITMDUMP%" --listen-port 18080 >nul 2>&1
timeout /t 4 >nul
taskkill /f /im mitmdump.exe >nul 2>&1
timeout /t 1 >nul

if exist "%CERT_FILE%" (
    echo  [OK] Certificate generated.
    echo.
    goto :check_cert_trusted
)
echo  [ERROR] Certificate generation failed.
echo  Run mitmproxy manually once to generate cert, then re-run.
pause
exit /b 1

:cert_file_ok
echo  [OK] Certificate file found: %CERT_FILE%
echo.

:: ============================================================
:check_cert_trusted
:: ============================================================
echo  +----------------------------------------------------------+
echo  ^|  STEP 3/4  -  Checking Windows certificate trust store  ^|
echo  +----------------------------------------------------------+
echo.

certutil -store Root 2>nul | findstr /i "mitmproxy" >nul 2>&1
if not errorlevel 1 (
    echo  [OK] Certificate is already trusted by Windows.
    echo.
    goto :choose_mode
)

echo  [!] mitmproxy CA cert NOT trusted by Windows yet.
echo  A UAC prompt will appear - click YES to install.
echo.
powershell -NoProfile -Command "Start-Process -FilePath 'certutil' -ArgumentList @('-addstore', 'Root', '%CERT_FILE%') -Verb RunAs -Wait" >nul 2>&1
timeout /t 2 >nul

certutil -store Root 2>nul | findstr /i "mitmproxy" >nul 2>&1
if not errorlevel 1 (
    echo  [OK] Certificate installed. Windows now trusts mitmproxy CA.
    echo.
    goto :choose_mode
)

echo  [WARN] Could not verify cert. To install manually as Admin:
echo    certutil -addstore Root "%CERT_FILE%"
echo.
set /p CERT_SKIP="  Continue anyway? (Y/N): "
if /i not "%CERT_SKIP%"=="Y" (
    pause
    exit /b 1
)
echo.

:: ============================================================
:choose_mode
:: ============================================================
echo  +----------------------------------------------------------+
echo  ^|  STEP 4/4  -  Choose capture mode                      ^|
echo  +----------------------------------------------------------+
echo.
echo    [1] mitmdump  -  Headless, saves capture to JSON file
echo                     Best for scripted / automated capture.
echo.
echo    [2] mitmproxy -  Terminal UI, inspect traffic live
if not defined MITMPROXY_EXE echo                     ^[NOT FOUND^]
echo.
echo    [3] mitmweb   -  Web browser UI at http://127.0.0.1:8081
echo                     Easiest to read and filter traffic.
if not defined MITMWEB echo                     ^[NOT FOUND^]
echo.

:ask_mode
set MODE=
set /p MODE="  Enter choice (1 / 2 / 3): "
if "%MODE%"=="1" goto :ask_target_app
if "%MODE%"=="2" goto :ask_target_app
if "%MODE%"=="3" goto :ask_target_app
echo  Invalid choice. Please enter 1, 2, or 3.
goto :ask_mode

:: ============================================================
:ask_target_app
:: ============================================================
echo.
echo  +----------------------------------------------------------+
echo  ^|  TARGET APP  -  App to launch under capture            ^|
echo  +----------------------------------------------------------+
echo.
echo  Enter the FULL PATH to the .exe you want to monitor.
echo  The app will be launched automatically with these settings:
echo.
echo    HTTPS_PROXY        = http://%PROXY_HOST%:%PROXY_PORT%
echo    HTTP_PROXY         = http://%PROXY_HOST%:%PROXY_PORT%
echo    SSL_CERT_FILE      = %CERT_PEM%
echo    REQUESTS_CA_BUNDLE = %CERT_PEM%
echo.
echo  These ensure Python/requests apps trust the mitmproxy cert.
echo  Leave blank to launch the app yourself later.
echo.
echo  Examples:
echo    C:\Apps\MyDesktopApp\MyDesktopApp.exe
echo    C:\Program Files\SomeApp\SomeApp.exe
echo.
set TARGET_APP=
set /p TARGET_APP="  Path to .exe (or Enter to skip): "
:: Strip surrounding quotes if user pasted with quotes
if defined TARGET_APP set TARGET_APP=%TARGET_APP:"=%
echo.
if "%MODE%"=="1" goto :mode_mitmdump
if "%MODE%"=="2" goto :mode_mitmproxy
if "%MODE%"=="3" goto :mode_mitmweb

:: ============================================================
:mode_mitmdump
:: ============================================================
call :enable_proxy
echo  +----------------------------------------------------------+
echo  ^|  [2/3] Starting mitmdump in new window                 ^|
echo  +----------------------------------------------------------+
echo.
if not defined CAPTURE_SCRIPT goto :mitmdump_no_addon
start "MitmProxy Capture" "%MITMDUMP%" -s "%CAPTURE_SCRIPT%" --listen-port %PROXY_PORT% --ssl-insecure
echo  [OK] Addon active - traffic will be saved to captures/ folder.
goto :launch_app_and_wait
:mitmdump_no_addon
start "MitmProxy Capture" "%MITMDUMP%" --listen-port %PROXY_PORT% --ssl-insecure
echo  [WARN] No capture_addon.py - traffic not auto-saved to file.
goto :launch_app_and_wait

:: ============================================================
:mode_mitmproxy
:: ============================================================
if not defined MITMPROXY_EXE (
    echo  [ERROR] mitmproxy TUI not found. Use mode 1 or 3.
    pause
    exit /b 1
)
call :enable_proxy
echo  +----------------------------------------------------------+
echo  ^|  [2/3] Starting mitmproxy TUI in new window            ^|
echo  +----------------------------------------------------------+
echo.
if defined CAPTURE_SCRIPT (
    start "MitmProxy Capture" "%MITMPROXY_EXE%" -s "%CAPTURE_SCRIPT%" --listen-port %PROXY_PORT% --ssl-insecure
    echo  [OK] Addon active - traffic will be saved to captures/ folder.
) else (
    start "MitmProxy Capture" "%MITMPROXY_EXE%" --listen-port %PROXY_PORT% --ssl-insecure
    echo  [WARN] No capture_addon.py - traffic not auto-saved to file.
)
goto :launch_app_and_wait

:: ============================================================
:mode_mitmweb
:: ============================================================
if not defined MITMWEB (
    echo  [ERROR] mitmweb not found. Use mode 1 or 2.
    pause
    exit /b 1
)
call :enable_proxy
echo  +----------------------------------------------------------+
echo  ^|  [2/3] Starting mitmweb in new window                  ^|
echo  +----------------------------------------------------------+
echo.
if defined CAPTURE_SCRIPT (
    start "MitmProxy Capture" "%MITMWEB%" -s "%CAPTURE_SCRIPT%" --listen-port %PROXY_PORT% --web-port 8081 --ssl-insecure
    echo  [OK] Addon active - traffic will be saved to captures/ folder.
) else (
    start "MitmProxy Capture" "%MITMWEB%" --listen-port %PROXY_PORT% --web-port 8081 --ssl-insecure
    echo  [WARN] No capture_addon.py - traffic not auto-saved to file.
)
echo  [^>^>] Open browser at: http://127.0.0.1:8081
goto :launch_app_and_wait

:: ============================================================
:launch_app_and_wait
:: ============================================================
echo  [OK] Capture tool is starting...
echo.
echo  Waiting 7 seconds for mitmproxy to fully initialize...
echo  (Check the new "MitmProxy Capture" window - it should be ready before the app starts)
echo.
timeout /t 7 >nul
echo.
if not defined TARGET_APP goto :skip_app_launch

echo  Launching target app in its own window...
echo    %TARGET_APP%
echo.
:: Extract exe directory so /D sets correct working dir (DLLs load properly)
for %%F in ("%TARGET_APP%") do set TARGET_APP_DIR=%%~dpF
:: Non-empty title guarantees new console window (prevents parent console attach)
:: /D sets working dir to exe folder so Qt/Python DLLs are found correctly
start "Target App - Traffic Capture" /D "%TARGET_APP_DIR%" "%TARGET_APP%"
echo  [OK] App launched in its own window.
echo  [OK] Working dir : %TARGET_APP_DIR%
echo  [OK] Env vars   : HTTPS_PROXY, SSL_CERT_FILE, REQUESTS_CA_BUNDLE inherited.
echo.
goto :show_wait_prompt

:skip_app_launch
echo  No app path entered.
echo  Launch your app manually. To inherit proxy settings, run FROM this window:
echo    start "MyApp" /D "G:\path\to\app\folder" "G:\path\to\app\folder\app.exe"
echo.

:show_wait_prompt
echo.
echo  +----------------------------------------------------------+
echo  ^|  CAPTURE IS RUNNING - READ BEFORE TOUCHING KEYBOARD    ^|
echo  +----------------------------------------------------------+
echo.
echo  - App is running in its own window.
echo  - Traffic is captured by mitmproxy.
if "%MODE%"=="3" echo  - View requests at: http://127.0.0.1:8081
echo.
echo  !! DO NOT press Ctrl+C here - it will skip cleanup !!
echo.
echo  When done capturing:
echo    1. Close or stop your target app
echo    2. Come back to THIS window
echo    3. Press ENTER below to stop mitmproxy and restore internet
echo.
echo  +---------------------------------------------------------+
echo  Press ENTER to stop:
set /p STOP_SIGNAL=
goto :cleanup

:: ============================================================
:cleanup
:: ============================================================
echo.
echo  +----------------------------------------------------------+
echo  ^|  [3/3] Stopping capture and restoring internet...      ^|
echo  +----------------------------------------------------------+
echo.
echo  Stopping mitmproxy processes...
taskkill /f /im mitmdump.exe >nul 2>&1
taskkill /f /im mitmproxy.exe >nul 2>&1
taskkill /f /im mitmweb.exe >nul 2>&1
echo  [OK] Capture stopped.
echo.
echo  Disabling system proxy...
reg add "%REG_PATH%" /v ProxyEnable /t REG_DWORD /d 0 /f >nul
set HTTPS_PROXY=
set HTTP_PROXY=
set https_proxy=
set http_proxy=
set SSL_CERT_FILE=
set REQUESTS_CA_BUNDLE=
call :notify_wininet
echo  [OK] System proxy DISABLED. Internet restored.
echo.
if defined CAPTURE_SCRIPT echo  Capture output: %CD%\captures\
 echo  Override: set MITM_CAPTURE_DIR=C:\path\to\your-project\captures
echo.
echo  Press any key to close...
pause >nul
endlocal
exit /b 0

:: ============================================================
:enable_proxy
:: Subroutine - enables system proxy and sets SSL env vars
:: ============================================================
echo.
echo  +----------------------------------------------------------+
echo  ^|  [1/3] Enabling System Proxy %PROXY_HOST%:%PROXY_PORT%               ^|
echo  +----------------------------------------------------------+
echo.
reg add "%REG_PATH%" /v ProxyEnable   /t REG_DWORD /d 1 /f >nul
reg add "%REG_PATH%" /v ProxyServer   /t REG_SZ    /d "%PROXY_HOST%:%PROXY_PORT%" /f >nul
reg add "%REG_PATH%" /v ProxyOverride /t REG_SZ    /d "localhost;127.0.0.1;<local>" /f >nul
set HTTPS_PROXY=http://%PROXY_HOST%:%PROXY_PORT%
set HTTP_PROXY=http://%PROXY_HOST%:%PROXY_PORT%
if exist "%CERT_PEM%" (
    set SSL_CERT_FILE=%CERT_PEM%
    set REQUESTS_CA_BUNDLE=%CERT_PEM%
    echo  [OK] SSL_CERT_FILE = %CERT_PEM%
) else (
    echo  [WARN] mitmproxy-ca-cert.pem not found. Python SSL may fail.
)
call :notify_wininet
echo  [OK] Proxy ON  ^| HTTPS_PROXY = http://%PROXY_HOST%:%PROXY_PORT%
echo  [OK] REQUESTS_CA_BUNDLE and SSL_CERT_FILE set.
echo.
exit /b 0

:: ============================================================
:notify_wininet
:: Subroutine - notifies WinInet so browsers refresh without restart
:: Uses temp PS1 file to avoid batch quote-escaping issues
:: ============================================================
set TMPPS=%TEMP%\nwi%RANDOM%.ps1
echo $q=[char]34 > "%TMPPS%"
echo $c='using System;using System.Runtime.InteropServices;public class WI{[DllImport^(' + $q + 'wininet.dll' + $q + '^)]public static extern bool InternetSetOption^(IntPtr h,int o,IntPtr b,int l^);}' >> "%TMPPS%"
echo Add-Type -TypeDefinition $c >> "%TMPPS%"
echo [WI]::InternetSetOption^([IntPtr]::Zero,39,[IntPtr]::Zero,0^) >> "%TMPPS%"
echo [WI]::InternetSetOption^([IntPtr]::Zero,37,[IntPtr]::Zero,0^) >> "%TMPPS%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%TMPPS%" >nul 2>&1
del "%TMPPS%" >nul 2>&1
exit /b 0
