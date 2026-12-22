"""Unreal Editor script: everything in one go, what import_art.bat runs.

1. build_level.py: opens the Santa Rita level and re-imports the city if unreal/import/santa_rita.glb changed;
2. import_art.py: imports the Blender models and materials, dresses the city, places the landmarks.

Written without Unreal (from the Python API documentation): not tried in the editor yet.
"""
import os
import runpy

HERE = os.path.dirname(os.path.abspath(__file__))
for name in ('build_level.py', 'import_art.py'):
    runpy.run_path(os.path.join(HERE, name), run_name='__main__')
