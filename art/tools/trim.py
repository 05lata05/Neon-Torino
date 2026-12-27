"""Strips of the facade trim sheet: read by build_textures.py (plain Python) and by the Blender scripts, which have no Pillow."""
# ---- the facade trim sheet ----
# 2 m x 2 m at 1024 px. Strips (v in metres from the bottom), all of them tile along u.
TRIM = {
    'glass': (0.00, 0.40), 'shutter': (0.40, 0.90), 'frame': (0.90, 1.00), 'railing': (1.00, 1.10),
    'slab': (1.10, 1.35), 'stone': (1.35, 1.65), 'door': (1.65, 1.85), 'dark': (1.85, 2.00),
}
