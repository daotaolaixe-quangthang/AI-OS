@echo off
chcp 65001 >nul
title mitmproxy - Toggle System Proxy

:: ============================================================
:: toggle_proxy.bat - Enable/Disable Windows System Proxy
:: Double-click to toggle proxy on/off.
:: ============================================================

set PROXY_HOST=127.0.0.1
set PROXY_PORT=8080
set REG_PATH=HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings

:: ============================================================
::  USAGE GUIDE
:: ============================================================
echo.
echo  +----------------------------------------------------------+
echo  ^|         MITMPROXY TRAFFIC CAPTURE - PROXY TOGGLE        ^|
echo  +----------------------------------------------------------+
echo.
echo  FIRST-TIME SETUP ^(do this ONCE before first use^):
echo  ----------------------------------------------------------
echo  Step 1 - Install mitmproxy CA Certificate into Windows
echo.
echo    1a. Run mitmproxy once to auto-generate the cert:
echo          ^> mitmproxy
echo.
echo    1b. Press Ctrl+C to stop it. Cert is saved at:
echo          C:\Users\^<your-name^>\.mitmproxy\mitmproxy-ca-cert.cer
echo.
echo    1c. Install the cert ^(requires Admin^):
echo          ^> certutil -addstore Root "C:\Users\Admin\.mitmproxy\mitmproxy-ca-cert.cer"
echo.
echo  ----------------------------------------------------------
echo  HOW TO USE ^(every time you want to capture traffic^):
echo  ----------------------------------------------------------
echo.
echo  Step 2 - Start mitmproxy FIRST ^(before enabling proxy^):
echo.
echo    Option A - Terminal UI:
echo          ^> mitmproxy --listen-port 8080
echo.
echo    Option B - Web UI ^(recommended, easier to read^):
echo          ^> mitmweb --listen-port 8080
echo.
echo  Step 3 - Double-click toggle_proxy.bat  ^(this file^)
echo           to ENABLE system proxy.
echo.
echo  Step 4 - Open and interact with your target app.
echo           All HTTP/HTTPS traffic will be captured.
echo.
echo  Step 5 - Double-click toggle_proxy.bat again
echo           to DISABLE system proxy and restore internet.
echo           Then stop mitmproxy with Ctrl+C.
echo.
echo  IMPORTANT: mitmproxy MUST be running before you enable
echo             the proxy. If it is not running, internet
echo             access will fail for all apps.
echo.
echo  +----------------------------------------------------------+
echo.

:: ============================================================
::  READ CURRENT PROXY STATE
:: ============================================================
set CURRENT=
for /f "tokens=3" %%a in ('reg query "%REG_PATH%" /v ProxyEnable 2^>nul ^| find "ProxyEnable"') do set CURRENT=%%a

echo  Detected: ProxyEnable = [%CURRENT%]   ^(0x0=OFF, 0x1=ON^)
echo.

:: Route to correct action
if "%CURRENT%"=="0x1" goto :turn_off
goto :turn_on

:: ============================================================
:turn_off
:: ============================================================
echo  Action: Turning proxy OFF...
echo.
echo  [1/3] Disabling registry proxy...
reg add "%REG_PATH%" /v ProxyEnable /t REG_DWORD /d 0 /f >nul
echo        OK - ProxyEnable set to 0.

echo  [2/3] Clearing environment proxy variables...
set HTTPS_PROXY=
set HTTP_PROXY=
set https_proxy=
set http_proxy=
set SSL_CERT_FILE=
set REQUESTS_CA_BUNDLE=
echo        OK - HTTPS_PROXY, HTTP_PROXY, SSL_CERT_FILE cleared.

echo  [3/3] Notifying WinInet ^(so browsers refresh without restart^)...
call :notify_wininet

echo.
echo  +----------------------------------------------------------+
echo  ^|  [OFF]  System Proxy DISABLED                           ^|
echo  ^|  Internet restored to normal.                           ^|
echo  +----------------------------------------------------------+
echo.
goto :show_state

:: ============================================================
:turn_on
:: ============================================================
echo  Action: Turning proxy ON...
echo.
echo  [1/2] Enabling registry proxy...
reg add "%REG_PATH%" /v ProxyEnable /t REG_DWORD /d 1 /f >nul
reg add "%REG_PATH%" /v ProxyServer /t REG_SZ /d "%PROXY_HOST%:%PROXY_PORT%" /f >nul
reg add "%REG_PATH%" /v ProxyOverride /t REG_SZ /d "localhost;127.0.0.1;<local>" /f >nul
echo        OK - Server = %PROXY_HOST%:%PROXY_PORT%

echo  [2/2] Notifying WinInet...
call :notify_wininet

echo.
echo  +----------------------------------------------------------+
echo  ^|  [ON]   System Proxy ENABLED                            ^|
echo  ^|  Server: %PROXY_HOST%:%PROXY_PORT%                              ^|
echo  ^|  ^> Launch mitmproxy before using your target app!       ^|
echo  +----------------------------------------------------------+
echo.

:: ============================================================
:show_state
:: ============================================================
set NEW_STATE=
set SERVER=
for /f "tokens=3" %%a in ('reg query "%REG_PATH%" /v ProxyEnable 2^>nul ^| find "ProxyEnable"') do set NEW_STATE=%%a
for /f "tokens=3" %%a in ('reg query "%REG_PATH%" /v ProxyServer  2^>nul ^| find "ProxyServer"')  do set SERVER=%%a

echo  Current registry state:
echo    ProxyEnable = %NEW_STATE%   ^(0x0=OFF  /  0x1=ON^)
echo    ProxyServer = %SERVER%
echo.
echo  Press any key to close...
pause >nul
exit /b 0

:: ============================================================
:notify_wininet
:: Write a temp PS1 - use [char]34 trick to avoid quote-escaping issues
:: All ( ) | chars in echo lines are escaped with ^
:: ============================================================
set TMPPS=%TEMP%\nwi%RANDOM%.ps1

echo $q=[char]34 > "%TMPPS%"
echo $c='using System;using System.Runtime.InteropServices;public class WI{[DllImport^(' + $q + 'wininet.dll' + $q + '^)]public static extern bool InternetSetOption^(IntPtr h,int o,IntPtr b,int l^);}' >> "%TMPPS%"
echo Add-Type -TypeDefinition $c >> "%TMPPS%"
echo [WI]::InternetSetOption^([IntPtr]::Zero,39,[IntPtr]::Zero,0^) >> "%TMPPS%"
echo [WI]::InternetSetOption^([IntPtr]::Zero,37,[IntPtr]::Zero,0^) >> "%TMPPS%"

powershell -NoProfile -ExecutionPolicy Bypass -File "%TMPPS%" >nul 2>&1
if errorlevel 1 (
    echo        WARN - Browser notification failed. Restart browser to apply.
) else (
    echo        OK - Browsers notified, change applied immediately.
)

del "%TMPPS%" >nul 2>&1
exit /b 0
