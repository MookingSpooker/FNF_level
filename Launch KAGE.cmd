@echo off
setlocal
set "FNF_GAME=%~dp0dist\Fighting_Version"
if not exist "%FNF_GAME%\mods\kage\_polymod_meta.json" (
  powershell.exe -NoProfile -File "%~dp0tools\Prepare-Fight.ps1"
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
echo KAGE Fighting Version. Choose Kage in Freeplay or KAGE: VS SUMI in Story Mode.
start "" /D "%FNF_GAME%" "%FNF_GAME%\Funkin.exe"
