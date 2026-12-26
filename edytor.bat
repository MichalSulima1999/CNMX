@echo off
rem ============================================================================
rem  edytor.bat -- uruchamia edytor map z nakladka EtapD.dll
rem
rem  Uzycie:
rem    edytor.bat              -> menu wyboru edytora
rem    edytor.bat podstawowy   -> Edytor podstawowy.exe
rem    edytor.bat remik        -> Remik's Editor.exe
rem
rem  EtapD dziala TYLKO w edytorach. Gre uruchamia sie przez modlauncher.exe.
rem  Build nakladki: etapd\build.bat (MinGW i686 + MinHook).
rem ============================================================================
setlocal
cd /d "%~dp0"

if /i "%~1"=="podstawowy" goto :podstawowy
if /i "%~1"=="1" goto :podstawowy
if /i "%~1"=="remik" goto :remik
if /i "%~1"=="2" goto :remik
if "%~1"=="" goto :menu
echo Nieznany argument: %~1
echo Uzycie: edytor.bat [podstawowy ^| remik]
pause
exit /b 2

:menu
echo Wybierz edytor map (z nakladka EtapD):
echo   1 = Edytor podstawowy
echo   2 = Remik's Editor
choice /c 12 /n /m "Wybor [1/2]: "
if errorlevel 2 goto :remik
if errorlevel 1 goto :podstawowy
exit /b 1

:podstawowy
if not exist "Edytor podstawowy.exe" (
  echo BRAK: Edytor podstawowy.exe
  pause
  exit /b 1
)
if not exist "launcher_editor.exe" (
  echo BRAK: launcher_editor.exe - zbuduj: etapd\build.bat
  pause
  exit /b 1
)
if not exist "EtapD.dll" (
  echo BRAK: EtapD.dll - zbuduj: etapd\build.bat
  pause
  exit /b 1
)
launcher_editor.exe "Edytor podstawowy.exe"
exit /b %errorlevel%

:remik
if not exist "Remik's Editor.exe" (
  echo BRAK: Remik's Editor.exe
  pause
  exit /b 1
)
if not exist "launcher_editor.exe" (
  echo BRAK: launcher_editor.exe - zbuduj: etapd\build.bat
  pause
  exit /b 1
)
if not exist "EtapD.dll" (
  echo BRAK: EtapD.dll - zbuduj: etapd\build.bat
  pause
  exit /b 1
)
launcher_editor.exe "Remik's Editor.exe"
exit /b %errorlevel%
