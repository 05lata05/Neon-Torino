"""Starts the game, lets unreal/scripts/check play it for about a minute and reports: python tools/check_game.py (or check_game.bat).

Needs Windows, Unreal Engine 5.8 and the compiled project; the editor and the game must be closed. Settings and saves of this run go into a
temporary folder (-UserDir): those of the player are not touched. Ends with 1 when something failed.
"""
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
UE = pathlib.Path(os.environ.get('UE', r'C:\Program Files\Epic Games\UE_5.8')) / 'Engine/Binaries/Win64/UnrealEditor.exe'
SECONDS = 300


def main():
    if not UE.exists():
        sys.exit('Unreal Engine not found: {}'.format(UE))
    if 'UnrealEditor' in subprocess.run(['tasklist'], capture_output=True, text=True, errors='replace').stdout:
        sys.exit('Unreal is open: close it first')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        log = pathlib.Path(tmp) / 'check.log'
        command = [str(UE), str(ROOT / 'unreal/NeonTorino/NeonTorino.uproject'), '-game', '-windowed', '-ResX=1280', '-ResY=720', '-nosound', '-EnablePython',
                   '-unattended', '-UserDir=' + str(pathlib.Path(tmp) / 'user'), '-abslog=' + str(log)]
        game = subprocess.Popen(command, env=dict(os.environ, UE_PYTHONPATH=str(ROOT / 'unreal/scripts/check')))
        try:
            game.wait(SECONDS)
        except subprocess.TimeoutExpired:
            game.kill()  # the one started here
            game.wait()
        text = log.read_text(encoding='utf-8', errors='replace') if log.exists() else ''
    lines = [line.split('CHECK ', 1)[1] for line in text.splitlines() if 'CHECK ' in line]
    for line in text.splitlines():
        if 'Fatal error' in line or 'Assertion failed' in line or 'Accessed None' in line:
            lines.append('FAIL log: ' + line[-200:])
    print('\n'.join(lines))
    bad = sum(line.startswith('FAIL') for line in lines)
    if not any(line.startswith('end') for line in lines):
        bad += 1
        print('FAIL: the game did not get to the end of the check')
    print('{} checks failed'.format(bad) if bad else 'the game works')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
