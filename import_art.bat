@echo off
rem Neon Torino: double-click to bring the Blender models and materials (art/) into Unreal. Close the editor first.
rem Downloads the latest files, builds the C++ if it changed, opens the Unreal editor, runs unreal/scripts/update_all.py and closes it.
rem Not tried on Windows from the cloud session that wrote it: if a step fails, the window stays open with the error.
setlocal
cd /d "%~dp0"
set "PROJECT=%~dp0unreal\NeonTorino\NeonTorino.uproject"
set "UE=%ProgramFiles%\Epic Games\UE_5.8"
if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" (
  echo Unreal Engine 5.8 not found in "%UE%".
  echo Install it from the Epic Games Launcher, or change the UE line in import_art.bat.
  pause
  exit /b 1
)

echo [1/3] Downloading the latest version...
where git >nul 2>nul
if errorlevel 1 (
  echo Git not found: skipping the download. Use GitHub Desktop: Fetch origin, then Pull origin.
) else (
  git pull --ff-only || echo Could not update ^(local changes or another branch^): importing the current version.
  git lfs pull
)

echo [2/3] Building the game code ^(the editor does not open without it^)...
call "%UE%\Engine\Build\BatchFiles\Build.bat" NeonTorinoEditor Win64 Development -Project="%PROJECT%" -WaitMutex
if errorlevel 1 (
  echo Build failed: see the messages above. Visual Studio 2022 with "Game development with C++" is needed.
  pause
  exit /b 1
)

echo [3/3] Importing the art ^(10-20 minutes the first time: Unreal compresses the textures and builds the models^)...
"%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%PROJECT%" -ExecutePythonScript="%~dp0unreal\scripts\update_all.py"
echo Done. What was imported is in unreal\NeonTorino\Saved\Logs\NeonTorino.log ^(lines starting with "Art"^).
echo Now double-click play.bat.
pause
endlocal
