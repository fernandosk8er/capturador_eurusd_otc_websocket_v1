@echo off
title IQ OPTION - CHROME CDP
set "CHROME="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined CHROME if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not defined CHROME if exist "%LocalAppData%\Google\Chrome\Application\chrome.exe" set "CHROME=%LocalAppData%\Google\Chrome\Application\chrome.exe"
if not defined CHROME echo No se encontro Google Chrome.& pause & exit /b 1
if not exist "chrome_profile" mkdir "chrome_profile"
start "" "%CHROME%" --remote-debugging-port=9222 --remote-allow-origins=* --user-data-dir="%CD%\chrome_profile" "https://iqoption.com/traderoom"
echo Inicia sesion, selecciona EURUSD-OTC y luego ejecuta 2_INICIAR_CAPTURA.bat.
