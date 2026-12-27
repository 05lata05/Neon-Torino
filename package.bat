@echo off
rem Neon Torino: double-click to make a version of the game for people without Unreal (Windows). Close the editor first.
rem The result is unreal\Packaged\NeonTorino-Windows.zip: send it, unzip it, start NeonTorino.exe.
rem Run import_art.bat once before it. Tried on Windows on 2026-12-26: 31 minutes, 650 MB.
setlocal
cd /d "%~dp0"
set "PROJECT=%~dp0unreal\NeonTorino\NeonTorino.uproject"
set "OUT=%~dp0unreal\Packaged"
set "DATA=%~dp0unreal\NeonTorino\Content\ImportData"
set "UE=%ProgramFiles%\Epic Games\UE_5.8"
if not exist "%UE%\Engine\Build\BatchFiles\RunUAT.bat" (
  echo Unreal Engine 5.8 not found in "%UE%": change the UE line in package.bat.
  pause
  exit /b 1
)
if not exist "%~dp0unreal\NeonTorino\Content\Art\Materials" (
  echo The Blender models are not in the game yet: double-click import_art.bat first.
  pause
  exit /b 1
)

echo [1/3] Copying the map data into the game...
if not exist "%DATA%" mkdir "%DATA%"
copy /y "%~dp0unreal\import\*.json" "%DATA%" >nul

echo [2/3] Building and packaging ^(half an hour or more the first time^)...
call "%UE%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="%PROJECT%" -noP4 -utf8output -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -archive -archivedirectory="%OUT%"
if errorlevel 1 (
  echo Packaging failed: the reason is in the red lines above.
  pause
  exit /b 1
)

echo [3/3] Zipping...
rem tar of Windows, not Compress-Archive: it can read the new .exe while an antivirus is still checking it.
if exist "%OUT%\NeonTorino-Windows.zip" del "%OUT%\NeonTorino-Windows.zip"
pushd "%OUT%\Windows"
"%SystemRoot%\System32\tar.exe" -a -c -f "..\NeonTorino-Windows.zip" *
if errorlevel 1 (echo The zip is not complete: close the game and run package.bat again. & popd & pause & exit /b 1)
popd
echo Done: "%OUT%\NeonTorino-Windows.zip"
pause
endlocal
