"""Catalogue of the parts that the fronts of Santa Rita are made of: each balcony, window and stair strip is described once, here,
and block_kit.py draws it wherever a card names it. A better part makes every block that uses it better.

    bays('window balcony_bars_white:w window*2')        a side of a block, from left to right as seen from outside

A word is a part, then, if needed, /width in metres, :wall (a letter of WALLS) and *times. FINISHES holds what a whole block shares.

    blender --background --python art/tools/facade_parts.py -- C:/some/folder           one picture of each part
    python art/tools/facade_parts.py C:/some/folder                                     the sheet art/renders/Facade_Parts.jpg

Where they come from: the blocks already modelled one by one (the last field says which), whose sources are at the top of their scripts:
OpenStreetMap, Arpa Piemonte and, looked at only, Google Earth. The widths are those most common there; the depths are judged by eye.
"""
import re
import sys
from pathlib import Path

PAINT, WHITE, CONCRETE, MAROON = 'M_Paint_White', 'M_Plaster_White', 'M_Concrete_Fair', 'M_Paint_Maroon'
ROSE, ORANGE, BROWN, SAND_BRICK = 'M_Brick_Rose', 'M_Brick_Turin', 'M_Brick_Brown', 'M_Brick_Sand'
GREEN, TILES = 'M_Metal_DarkGreen', 'M_RoofTiles_Coppi'
WALLS = dict(w=WHITE, g='M_Plaster_Grey', c='M_Plaster_Cream', s='M_Plaster_Sand', o='M_Plaster_Ochre', e='M_Plaster_Sage', l='M_Plaster_Blue',
             r=ROSE, t=ORANGE, b=BROWN, p=SAND_BRICK, f=CONCRETE)


def rail(kind, mat, slab, out, deep, **more):
    return dict(rail=kind, rail_mat=mat, slab=slab, out=out, deep=deep, **more)


# name: (kind of block_kit, usual width, style of that bay, where it is seen)
PARTS = {
    'wall': ('P', 1.0, {}, 'everywhere'),
    'window': ('W', 3.4, dict(window=1.3), 'most blocks'),
    'window_wide': ('W', 3.5, dict(window=1.6), 'via San Marino 119-121'),
    'window_small': ('N', 1.9, {}, 'kitchens and bathrooms, most blocks'),
    'window_pair': ('WW', 6.0, dict(window=1.3), 'corso Agnelli 20-26'),
    'window_strip': ('WW', 5.2, dict(window=1.2, strip=WHITE), 'corso Agnelli 2 and 10'),
    'window_framed': ('W', 3.5, dict(window=1.3, head=2.5, grid=ROSE, grid_side=0.27, grid_high=0.75), 'corso Giambone 46'),
    'window_banded': ('W', 3.4, dict(window=1.3, band=WHITE), 'via Filadelfia 181-215'),
    'window_slit': ('W', 1.7, dict(window=1.0, sill=2.0, head=2.6, grid=None), 'corso Giambone 46'),
    'window_ribbon': ('V', 4.3, dict(frame=PAINT), 'piazza Santa Rita 8'),
    'shutters_tall': ('S', 4.0, {}, 'via Buenos Aires 106'),
    'balcony_bars_white': ('B', 4.2, rail('bars', PAINT, WHITE, 0.9, 0.6, step=0.22), 'corso Siracusa 123, via Tripoli 68-72'),
    'balcony_bars_green': ('B', 2.6, rail('bars', GREEN, 'M_Concrete_Stadium', 0.9, 0.4, step=0.2), 'corso Orbassano 126'),
    'balcony_bars_grey': ('B', 3.6, rail('bars', 'M_Metal_Grey', WHITE, 0.9, 0.35, step=0.2), 'corso Agnelli 4-14'),
    'balcony_bars_thick': ('B', 6.0, rail('bars', PAINT, WHITE, 1.0, 0.8, step=0.24, bar=0.03), 'via Buenos Aires 112-116'),
    'balcony_pair': ('BB', 8.2, rail('bars', PAINT, WHITE, 0.5, 0.9, step=0.22), 'via Filadelfia 207 and 215'),
    'balcony_solid_white': ('B', 5.4, rail('solid', PAINT, WHITE, 1.1, 0.6), 'corso Orbassano 219-221'),
    'balcony_solid_maroon': ('B', 5.4, rail('solid', MAROON, CONCRETE, 1.1, 0.5), 'corso Orbassano 227, corso Siracusa 115'),
    'balcony_solid_wood': ('B', 3.3, rail('solid', 'M_Wood_Bench', CONCRETE, 0.9, 0.6), 'Condominio Pitagora'),
    'balcony_solid_brick': ('B', 4.4, rail('solid', ROSE, WHITE, 0.35, 1.2), 'corso Giambone 46, on the cut corners'),
    'balcony_panels': ('B', 3.8, rail('panels', 'M_Metal_Grey', WHITE, 1.2, 0.8), 'via Buenos Aires 106'),
    'gallery_bars_white': ('G', 5.0, rail('bars', PAINT, WHITE, 1.2, 0.5, step=0.2), 'via Tripoli 68-72, corso Agnelli 32: turns the corner'),
    'loggia_bars_green': ('B', 3.1, rail('bars', GREEN, CONCRETE, 0.2, 1.1, step=0.22), 'via Boston 92-108'),
    'loggia_bars_white': ('L', 3.4, rail('bars', PAINT, WHITE, 0.0, 1.5, step=0.2), 'piazza Santa Rita 6 and 7'),
    'loggia_solid_maroon': ('B', 4.0, rail('solid', MAROON, WHITE, 0.3, 1.2), 'via Filadelfia 181 and 187'),
    'loggia_solid_concrete': ('L', 9.8, rail('solid', CONCRETE, CONCRETE, 0.5, 0.9), 'via San Marino 11 bis-21'),
    'stairs_grid': ('T', 1.9, {}, 'via San Marino 129, via Boston 92-108'),
    'stairs_shaft': ('CW', 2.5, dict(shaft=WHITE, shaft_depth=0.3), 'via Buenos Aires 106-116, corso Agnelli 4-8'),
    'stairs_recess': ('D', 1.4, {}, 'via Buenos Aires 112-116'),
    'stairs_slats': ('H', 3.0, dict(slats='M_Leather_Brown'), 'via San Marino 11 bis-21'),
}
# what a whole block shares: walls, base, roof
FINISHES = {
    'rose_banded': dict(wall=ROSE, band=WHITE, base=ROSE, belt=WHITE, roof=TILES, eaves=WHITE, over=0.7),
    'rose_plain': dict(wall=ROSE, base=ROSE, belt=CONCRETE, roof='M_Roof_Slates', over=0.7),
    'orange': dict(wall=ORANGE, base='M_Plaster_Grey', roof=TILES, eaves=WHITE, over=0.7),
    'brown': dict(wall=BROWN, base='M_Plaster_Grey', roof=TILES, eaves=WHITE, over=0.6),
    'sand_framed': dict(wall=SAND_BRICK, base=ROSE, belt=ROSE, roof='flat', over=0.35, parapet=0.2, portholes=False, eaves=WHITE),
    'plaster_white': dict(wall=WHITE, base=WHITE, roof=TILES, eaves=WHITE, over=0.7),
    'plaster_cream': dict(wall='M_Plaster_Cream', base=WHITE, roof=TILES, eaves=WHITE, over=0.7),
    'plaster_ochre': dict(wall='M_Plaster_Ochre', base=WHITE, roof=TILES, eaves=WHITE, over=0.7, shutter=GREEN),
}
WORD = re.compile(r'([a-z_]+)(?:/([0-9.]+))?(?::([a-z]))?(?:\*([0-9]+))?')


def bays(text, **style):
    """The bays of a side for block_kit.py; `style` is added to every bay (what one block does in its own way)."""
    out = []
    for word in text.split():
        m = WORD.fullmatch(word)
        if not m or m[1] not in PARTS or (m[3] and m[3] not in WALLS):
            raise ValueError(f'not a part of the catalogue: {word}')
        kind, width, own, _where = PARTS[m[1]]
        out += [(kind, float(m[2] or width), WALLS[m[3]] if m[3] else None, {**own, **style})] * int(m[4] or 1)
    return out


def pictures(folder):
    """One picture of each part, two floors of it between two plain strips."""
    import bpy  # noqa: F401 (first: it makes bmesh importable)
    import nt_art as nt
    from block_kit import Block
    for name, (_kind, width, _style, _where) in PARTS.items():
        nt.reset()
        size = width + 1.2
        ring = [(0, 0), (size, 0), (size, 6), (0, 6)]
        plain = ('', [('P', 1.0)])
        block = Block('SM_Part', ring, 180, 3, dict(FINISHES['rose_plain'], first=0.3, roof='flat', over=0.1, parapet=0.1, portholes=False),
                      {(180, size): ('', bays(f"wall/0.6 {name}{':p' if name == 'window_framed' else ''} wall/0.6")), (0, size): plain, (90, 6.0): plain, (270, 6.0): plain})
        block.build().place()
        nt.studio((0, 0, 3), (0, -20, 5), 32, sun=(48, 0, 35))
        far = max(11.0, size * 1.9)
        nt.camera((0, -3, 3.2), (-far * 0.35, -far, 5.5), 40)
        nt.render(Path(folder) / f'{name}.jpg', (480, 360), 10)


def sheet(folder):
    from PIL import Image, ImageDraw, ImageFont
    columns, w, h, text = 5, 384, 288, 44
    rows = -(-len(PARTS) // columns)
    page = Image.new('RGB', (columns * w, rows * (h + text)), 'white')
    draw = ImageDraw.Draw(page)
    bold, plain = ImageFont.truetype('arialbd.ttf', 17), ImageFont.truetype('arial.ttf', 13)
    for i, (name, part) in enumerate(PARTS.items()):
        x, y = i % columns * w, i // columns * (h + text)
        page.paste(Image.open(Path(folder) / f'{name}.jpg').resize((w, h)), (x, y))
        draw.text((x + 6, y + h + 3), name, 'black', bold)
        draw.text((x + 6, y + h + 23), part[3][:58], '#555555', plain)
    page.save(Path(__file__).resolve().parents[1] / 'renders' / 'Facade_Parts.jpg', quality=88)


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if '--' in sys.argv:
        pictures(sys.argv[sys.argv.index('--') + 1])
    else:
        sheet(sys.argv[1])
