@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
echo ============================================
echo  Trucking News - 1080p Reel render (GPU)
echo ============================================
echo Looking for Blender...
set "BL="
powershell -NoProfile -Command "$r=@(); foreach($d in (Get-PSDrive -PSProvider FileSystem).Root){$r+=$d+'Program Files\Blender Foundation'; $r+=$d+'Blender'}; $r+=$env:USERPROFILE+'\Downloads'; $r+=$env:USERPROFILE+'\Desktop'; $r+=$env:LOCALAPPDATA+'\Programs'; $f=$r | Where-Object {Test-Path $_} | ForEach-Object {Get-ChildItem -Path $_ -Filter blender.exe -Recurse -Depth 3 -ErrorAction SilentlyContinue} | Select-Object -First 1; if($f){$f.FullName}" > "%TEMP%\bl.txt"
set /p BL=<"%TEMP%\bl.txt"
if not defined BL (
  echo Blender not found. Drag blender.exe into this window and press Enter.
  set /p BL=Path: 
)
set "BL=%BL:"=%"
if not defined BL exit /b 1
echo Using: "%BL%"
echo Getting the latest scene from GitHub...
powershell -NoProfile -Command "try{Invoke-WebRequest -UseBasicParsing 'https://raw.githubusercontent.com/shakhzod121010-code/trucking-media/main/templates/scene.py' -OutFile '%~dp0scene.py'; 'ok'}catch{'kept local copy'}"
echo Rendering 1080x1920 frames on the GPU. This takes about 45-50 minutes.
echo You can close and re-run this file later - it continues where it stopped.
"%BL%" --background --python "%~dp0render_local.py"
echo Packing frames...
if exist "%~dp0frames_1080.zip" del "%~dp0frames_1080.zip"
powershell -NoProfile -Command "Compress-Archive -Path '%~dp0work\frames\*' -DestinationPath '%~dp0frames_1080.zip' -Force"
echo.
echo ============================================
echo  DONE. Now go to Claude and type:  tayyor
echo  (frames_1080.zip is ready in this folder)
echo ============================================
pause
