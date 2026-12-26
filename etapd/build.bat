@echo off
rem Build EtapD.dll (x86) + launcher_editor.exe  dla edytorow
setlocal
cd /d "%~dp0"

set TOOL=..\.tools\mingw32\bin
set MH=..\.tools\minhook-master
set SRC=src
set OUT=build
set PATH=%TOOL%;%PATH%

if not exist "%TOOL%\g++.exe" (echo BRAK g++.exe & exit /b 1)
if not exist "%MH%\include\MinHook.h" (echo BRAK MinHook & exit /b 1)
if not exist "%OUT%" mkdir "%OUT%"

echo == MinHook ==
g++ -O2 -c "%MH%\src\buffer.c"     -o "%OUT%\mh_buffer.o"     -I"%MH%\src"
g++ -O2 -c "%MH%\src\hook.c"       -o "%OUT%\mh_hook.o"       -I"%MH%\src"
g++ -O2 -c "%MH%\src\trampoline.c" -o "%OUT%\mh_trampoline.o" -I"%MH%\src"
g++ -O2 -c "%MH%\src\hde\hde32.c"  -o "%OUT%\mh_hde32.o"      -I"%MH%\src"
g++ -O2 -c "%MH%\src\hde\hde64.c"  -o "%OUT%\mh_hde64.o"      -I"%MH%\src"
if errorlevel 1 (exit /b 1)

echo == EtapD ==
g++ -O2 -c "%SRC%\log.cpp"   -o "%OUT%\log.o"
g++ -O2 -c "%SRC%\EtapD.cpp" -o "%OUT%\EtapD.o" -I"%MH%\include" -I"%SRC%"
if errorlevel 1 (exit /b 1)

echo == link DLL ==
g++ -shared -o EtapD.dll "%OUT%\EtapD.o" "%OUT%\log.o" ^
  "%OUT%\mh_buffer.o" "%OUT%\mh_hook.o" "%OUT%\mh_trampoline.o" ^
  "%OUT%\mh_hde32.o" "%OUT%\mh_hde64.o" -static -s
if errorlevel 1 (exit /b 1)

echo == launcher ==
g++ -O2 -o launcher_editor.exe "%SRC%\launcher.cpp" -static -static-libgcc -static-libstdc++ -s
if errorlevel 1 (exit /b 1)

echo == kopiuj do katalogu gry (root) ==
copy /y EtapD.dll "..\EtapD.dll" >nul
if errorlevel 1 (echo BLAD kopiowania EtapD.dll do root & exit /b 1)
copy /y launcher_editor.exe "..\launcher_editor.exe" >nul
if errorlevel 1 (echo BLAD kopiowania launcher_editor.exe do root & exit /b 1)

echo OK
dir /b EtapD.dll launcher_editor.exe
dir /b "..\EtapD.dll" "..\launcher_editor.exe"
endlocal