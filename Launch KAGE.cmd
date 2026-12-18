@echo off
setlocal
set "FNF_GAME=%USERPROFILE%\Downloads\funkin-windows-64bit"
if exist "%~dp0game\Funkin.exe" set "FNF_GAME=%~dp0game"
if not exist "%FNF_GAME%\Funkin.exe" (
  echo Game not found. Set FNF_GAME in this launcher to your game folder.
  pause
  exit /b 1
)
if not exist "%FNF_GAME%\mods\kage\_polymod_meta.json" (
  echo KAGE is missing. Run tools\Install-Mod.ps1 -Mod kage first.
  pause
  exit /b 1
)
echo Choose Kage in Freeplay or KAGE: VS SUMI in Story Mode.
start "" /D "%FNF_GAME%" "%FNF_GAME%\Funkin.exe"
