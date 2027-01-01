@echo off
rem Neon Torino: plays the game by itself for about a minute and says whether it works. Close Unreal first; build with play.bat.
cd /d "%~dp0"
python tools\check_game.py
pause
