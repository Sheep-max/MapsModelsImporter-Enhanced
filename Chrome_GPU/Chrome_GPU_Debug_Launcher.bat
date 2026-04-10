@echo off
chcp 65001 >nul
title Maps Models Importer - Chrome GPU Capture Tool

echo ================================================
echo   Maps Models Importer - Chrome GPU Capture Tool
echo   Support RenderDoc 1.13 ~ 1.43
echo ================================================
echo.
echo  Select mode:
echo.
echo   [1] Universal Mode (RenderDoc 1.13 ~ 1.43)
echo       Works with ALL tested versions
echo       Requires: Run RenderDoc as Administrator
echo.
echo   [2] Legacy Mode (RenderDoc 1.13 ~ 1.26)
echo       Classic inject, no admin needed
echo       Does NOT work with 1.27+
echo.
choice /c 12 /n /m "Enter 1 or 2 (recommended: 1): "
if errorlevel 2 goto :rd_legacy
if errorlevel 1 goto :rd_universal

:: ============================================================
:: Universal Mode (RenderDoc 1.13 ~ 1.43)
:: Tested: 1.13, 1.15, 1.20, 1.23, 1.24, 1.25, 1.26,
::         1.27, 1.30, 1.31, 1.32, 1.43
:: ============================================================
:rd_universal
echo.
echo [Universal Mode - RenderDoc 1.13~1.43]
echo.

set RENDERDOC_DISABLE_D3D11_DEBUG_LAYER=1
set RENDERDOC_DISABLE_API_VALIDATION=1
set RENDERDOC_HOOK_EGL=0

echo Closing all Chrome processes...
taskkill /F /IM chrome.exe >nul 2>&1
timeout /t 3 /nobreak >nul

echo Starting Chrome...
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" ^
--no-sandbox ^
--disable-gpu-sandbox ^
--disable-features=RendererCodeIntegrity,GpuSandboxStartEarly,ProcessIsolation ^
--disable-direct-composition=1 ^
--gpu-startup-dialog ^
--disable-software-rasterizer ^
--force_high_performance_gpu ^
--disable-gpu-watchdog ^
--disable-gpu-driver-bug-workarounds

echo.
echo ================================================
echo.
echo   IMPORTANT: Run RenderDoc as Administrator!
echo              Temporarily disable antivirus
echo.
echo   [Step 1] GPU dialog pops up, note the PID
echo            *** DO NOT click OK ***
echo.
echo   [Step 2] RenderDoc ^> File ^> Inject into Process
echo            Refresh list, find chrome.exe with same PID
echo            (the one with --type=gpu-process)
echo            Select ^> Inject ^> Wait "Injection succeeded"
echo.
echo   [Step 3] After injection, click OK
echo.
echo   [Step 4] Open Google Earth/Maps
echo            Wait for 3D to load fully
echo            RenderDoc ^> Capture Frame or press F12
echo.
echo   [Verify] Valid .rdc should be ^> 50MB
echo.
echo ================================================
pause
goto :eof

:: ============================================================
:: Legacy Mode (RenderDoc 1.13 ~ 1.26)
:: Tested: 1.13, 1.15, 1.20, 1.23, 1.24, 1.25, 1.26
:: Does NOT work with 1.27+
:: ============================================================
:rd_legacy
echo.
echo [Legacy Mode - RenderDoc 1.13~1.26]
echo.

set RENDERDOC_HOOK_EGL=0

echo Closing all Chrome processes...
taskkill /F /IM chrome.exe >nul 2>&1
timeout /t 3 /nobreak >nul

echo Starting Chrome...
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" ^
--no-sandbox ^
--disable-gpu-sandbox ^
--gpu-startup-dialog ^
--disable_direct_composition=1

echo.
echo ================================================
echo.
echo   [Step 1] GPU dialog pops up - DO NOT click OK
echo.
echo   [Step 2] RenderDoc ^> File ^> Inject into Process
echo            Search "chrome", inject GPU process
echo.
echo   [Step 3] After injection, click OK
echo.
echo   [Step 4] Open Google Maps/Earth, capture 3D scene
echo            Press F12 or PrintScreen to capture
echo.
echo ================================================
pause
goto :eof
