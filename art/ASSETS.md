# Asset contract

What the code expects from every model. The code builds against this table with placeholder boxes; a model that
respects it replaces the placeholder without code changes. Change a row only in a pull request (see `docs/TEAM.md`).

Conventions (details in `docs/ART_PIPELINE.md`): metres, real size; **pivot** as written; **front** = the side
that faces Unreal's +X (Blender's −Y: `art/tools/nt_art.py` turns it while exporting). The asset's own right is
Unreal's +Y (Blender's −X).
Detail: **S** seen from a moving car (silhouette + material), **M** seen on foot, **L** seen up close (hero).
Status: `placeholder` (code boxes) → `blockout` → `model` → `in game`.

## Pipeline test (A0)

| Asset | Size (m) | Pivot / front | Budget | Detail | Status | Used by |
|---|---|---|---|---|---|---|
| `SM_Calibration_Arrow` | 1 × 1 × 2, arrow pointing front, letter "F" on the front, "R" on the asset's own right | base centre / arrow tip | 1k tris | S | model (FBX checked; Unreal pending) | import test |

Calibration-only materials: `M_Calibration_Body`, `M_Calibration_Arrow`, `M_Calibration_Letter`. The colours and bevel are invented test graphics, not references to real Turin objects.

## Materials (A1) — tileable, UVs in metres

How many metres each texture covers is in `art/materials.json`, written with the textures by
`art/tools/build_textures.py`. The city slots each one goes on are in `unreal/scripts/art_contract.py` (`CITY_SLOTS`).

| Material | What | Where in game | Status |
|---|---|---|---|
| `M_Plaster_Ochre`, `M_Plaster_Yellow`, `M_Plaster_Cream`, `M_Plaster_Grey`, `M_Plaster_White` | painted plaster, slightly dirty at the base | facades (exporter materials `Facade_*`) | model |
| `M_Brick_Turin` | exposed brick | facades `Facade_Brick`, industrial buildings | model |
| `M_RoofTiles_Coppi` | curved clay tiles | pitched roofs `Roof_Tiles` | model |
| `M_Roof_Flat` | bitumen / gravel flat roof | flat roofs `Roof` | model |
| `M_Asphalt_City`, `M_Asphalt_Sidewalk` | road and sidewalk asphalt with patches | `Asphalt`, `Sidewalk` | model |
| `M_Paving_Blocks`, `M_Ground_Planes` | interlocking concrete blocks; bare earth with dry grass and plane leaves | gardens (A7) | model |
| `M_Travertine` | upright slabs of travertine, 40 cm wide | via San Marino 11 (A7) | model |
| `M_Leaves_Cedrus` | flat spray of cedar needles (cut by alpha) | cedars (A7) | model |
| `M_Clay_Court` | red clay with the marks of the drag net | tennis courts (A7) | model |
| `M_Turf_Sport` | artificial grass | pitches, padel (A7) | model |
| `M_Hard_Court_Blue`, `M_Hard_Court_Grey`, `M_Hard_Court_Green`, `M_Hard_Court_Orange` | acrylic court, plain colours | indoor courts (A7) | model |
| `M_Steel_Embossed` | stainless steel sheets pressed in relief, a joint every metre | Inalpi Arena (A7) | model |
| `M_Mosaic_Marble`, `M_Stone_Rubble`, `M_Plywood_Orange`, `M_Paint_Green`, `M_Glass_Bronze` | mosaic floor of 1886, rough stone between brick piers, seats of the lecture rooms, green paint, printed glass | School of Management (A7) | model |
| `M_Seat_Grey`, `M_Metal_Bronze`, `M_Floor_Resin`, `M_Panel_Dark` | plastic seat, bronze-coloured metal, polished floor, dark wall panel | Inalpi Arena (A7) | model |
| `M_Water_Pool`, `M_Water_Deep`, `M_Water_Pond` (dark green) | water seen from above, opaque: colour of the bottom, net of light, waves | pool (A7) | model |
| `M_Polycarbonate` | translucent multiwall sheet (masked set: light passes, nothing is cut) | indoor courts, canopy, air dome (A7) | model |
| `M_Chain_Link` | green wire mesh (cut by alpha) | court fences, nets (A7) | model |
| `M_Windscreen_Green`, `M_Paint_Sky` | plain colours: windscreen cloth, light blue paint | courts, pool (A7) | model |
| `M_Leaves_Fagus` | spray of copper beech leaves (cut by alpha) | copper beeches (A7) | model |
| `M_Marble_White`, `M_Rubber_Play` | name plates; soft floor of the playgrounds | gardens (A7) | model |
| `M_Porphyry_Cobbles` | porphyry setts (tram stops, squares) | `Path`, squares | model |
| `M_Luserna_Stone` | Luserna stone kerbs and slabs | kerbs, bases | model |
| `M_Grass_Park`, `M_Gravel_Park` | park lawn, park paths | `Grass`, `Path` | model |
| `M_Concrete_Stadium` | weathered concrete | stadium, `Concrete` | model |
| `M_Bark_Tilia`, `M_Bark_Platanus`, `M_Leaves_Tilia`, `M_Leaves_Platanus` | bark, leaf cards cut by alpha | trees | model |
| `M_Bark_Celtis`, `M_Bark_Prunus`, `M_Leaves_Celtis`, `M_Leaves_Acer`, `M_Leaves_Acer_Red`, `M_Leaves_Aesculus`, `M_Leaves_Quercus`, `M_Leaves_Prunus`, `M_Leaves_Salix` | smooth grey bark, red-brown bark with rings, leaf cards cut by alpha | trees of `build_trees_turin.py` and `build_trees_armi.py` | model |
| `M_Wood_Bench`, `M_Metal_DarkGreen`, `M_Metal_Grey`, `M_Metal_Black` | wooden slats, painted and galvanised metal | street furniture | model |
| `M_GTT_Yellow`, `M_GTT_Blue`, `M_Paint_White`, `M_Paint_Red`, `M_Paint_Teal`, `M_Paint_Silver`, `M_Paint_Black`, `M_Paint_Blue`, `M_Paint_Maroon`, `M_Paint_Police` | vehicle and sign paints | tram, stops, cars | model |
| `M_Glass_Dark`, `M_Rubber_Black`, `M_Light_White`, `M_Light_Red`, `M_Light_Green`, `M_Light_Amber`, `M_Light_Blue`, `M_Light_Off_Red`, `M_Light_Off_Green`, `M_Skin` | glass, tyres, lamps lit and off, people |
| `M_Glass_Cracked` | car window with a web of cracks from the middle, 2 m across; put on by the game (`Player/CarDents`) | broken panes and lamps of the cars | code |
| `M_Cloth_Navy`, `M_Cloth_Grey`, `M_Cloth_Beige`, `M_Cloth_Wine`, `M_Cloth_Green`, `M_Cloth_Black`, `M_Cloth_White`, `M_Cloth_Red`, `M_Cloth_Sky`, `M_Denim`, `M_Leather_Brown`, `M_Hair_Dark`, `M_Hair_Brown`, `M_Hair_Blond`, `M_Hair_Grey`, `M_Skin_Fair`, `M_Skin_Dark`, `M_Lips`, `M_Eye_White` | clothes, shoes, hair, skin, eyes | people | model |
| `M_Road_Paint_White`, `M_Road_Paint_Blue` | worn road paint | crossings, paid parking | model |
| `M_Facade_Trim` | trim sheet: glass, shutter slats, frames, railings, slab, stone, wood, dark metal | facade kit | model |
| `M_Stone_Rustic`, `M_Stone_Ashlar`, `M_Stone_Light`, `M_Roof_Slates`, `M_Clock_Face` | rough and smooth stone, pale trim, slates, tower clock | Santuario, bollards | model |
| `M_Marble_Brown`, `M_Glass_Yellow`, `M_Concrete_Fair`, `M_Roof_Copper` | dark marble, yellow panes, light concrete with the marks of the boards, green copper sheets | Madonna delle Rose (A7) | model |
| `M_Tiles_White`, `M_Tiles_Cream`, `M_Tiles_Grey`, `M_Wood_Glulam` | glazed white tiles, cream edge tiles, grey floor tiles, glued timber | public pools (A7) | model |
| `M_Tiles_Beige`, `M_Tiles_Navy`, `M_Tiles_Blue`, `M_Floor_Beech` | pale floor tiles, dark blue tiles, light blue tiles, floor of a gym | Piscina Sebastopoli, Torino Nuoto (A7) | model |
| `M_Seat_Granata`, `M_Panel_Granata`, `M_Turf_Mown_Light`, `M_Turf_Mown_Dark` | maroon seats, maroon metal panels, two stripes of mown grass | Stadio Filadelfia (A7) | model |
| `M_Marble_Green`, `M_Marble_Cipollino`, `M_Marble_Rose`, `M_Marble_Cream`, `M_Mosaic_Gold`, `M_Mosaic_Virtues`, `M_Vault_Painted`, `M_Stained_Glass`, `M_Church_Paintings` | marbles, gold mosaic, painted vaults, windows and paintings, all generated | inside of the Santuario | model |
| `M_Hall_Ceiling`, `M_Hall_Wall`, `M_Plaster_Red` | painted ceiling and walls of the hall, red plaster | inside of Villa Amoretti | model |
| `M_Display` | dark LED panel, the code writes the line on it | tram | model |
| `M_Stop_Sign` | stop panel: lines, list of stops, generic text | GTT stops | model |

## Street furniture (A2) — placed by `City/CityProps` from OpenStreetMap

| Asset | Size (m) | Pivot / front | Budget | Detail | Status | Count in game |
|---|---|---|---|---|---|---|
| `SM_Tree_Tilia_A`, `_B` (lime) | ~10 tall (code scales 0.7–1.2) | base of the trunk | 20k tris + leaf cards | S | model | 666 single trees, ~5000 along the mapped rows |
| `SM_Tree_Platanus_A`, `_B` (plane tree) | ~14 and ~15 tall | base of the trunk | 20k | S | model | boulevards |
| `SM_Tree_Celtis_A`, `_B` (nettle tree) | ~12 and ~10 tall | base of the trunk | 20k | S | model | corso Sebastopoli, via De Canal, rows and single trees |
| `SM_Tree_Acer_A`, `SM_Tree_Acer_B` (Norway maple, green and dark red) | ~10.5 and ~9.5 tall | base of the trunk | 20k | S | model | rows; the red one along corso Cosenza |
| `SM_Tree_Aesculus_A` (horse chestnut) | ~13 tall | base of the trunk | 20k | S | model | rows and single trees |
| `SM_Tree_Quercus_A` (upright oak) | ~13.5 tall, 4 wide | base of the trunk | 20k | S | model | middle of corso Cosenza |
| `SM_Tree_Prunus_A` (cherry plum) | ~6 tall | base of the trunk | 20k | S | model | rows and single trees |
| `SM_Tree_Cedrus_A` (cedar) | ~17 tall, 12 wide | base of the trunk | 20k | S | model | 6 |
| `SM_Tree_Fagus_A` (copper beech) | ~15 tall, 10 wide | base of the trunk | 20k | S | model | 28 |
| `SM_Tree_Populus_A` (Lombardy poplar) | ~20 tall, 5 wide | base of the trunk | 20k | S | model | 10 |
| `SM_Tree_Salix_A` (rosemary willow) | ~6 tall and wide | base of the trunk | 20k | S | model | 24, round the pond of Piazza d'Armi |
| `SM_Tree_Acer_Japan_A` (Japanese maple, red) | ~3.5 tall | base of the trunk | 20k | S | model | 21, Piazza d'Armi |
| `SM_Reeds` (bulrush, sedge, yellow iris; no collision) | ~1.7 wide, 2 tall | base centre | 4k | S | model | 203, edge of the pond |
| `SM_Hedge_Park` (evergreen bush, in rows it is a hedge) | 2.0 long, 1.1 deep, 2.0 tall | base centre / long side | 6k | S | model | 9 |
| `SM_Lamp_Turin_A` | pole 7.0, arm 1.3 towards front | base of the pole / arm side | 3k | S | model | 34 |
| `SM_Bench_Turin` | 1.8 long, 0.5 deep, seat 0.45 high | centre of the base / seat side | 2k | M | model | 256 |
| `SM_Bin_Street` | Ø 0.5, 0.9 tall | base centre / opening side | 1k | S | model | 52 |
| `SM_GTT_StopPole` | 2.8 tall, panel 0.72 × 1.10 | base / sign face | 1.5k | M | model | 120 |
| `SM_GTT_TramShelter` | 4.0 wide, 1.6 deep, 2.6 tall | centre of the base / open side | 6k | M | model | 31 |
| `SM_Toret` (Turin's bull's-head fountain) | 1.1 tall | base centre / spout | 6k | M | model | 49 |
| `SM_Barrier_Turin` (green railing with crosses) | 2.0 long, 1.05 tall | base centre / long side | 1.5k | M | model | ~250 |
| `SM_Bollard_Stone` | Ø 0.35, 0.94 tall | base centre | 0.8k | S | model | 4 |
| `SM_Dumpster` | 1.4 × 1.1 × 1.3 | base centre / foot side | 2.5k | S | model | 39 |
| `SM_TrafficLight_Turin` | 3.4 tall | base of the pole / side seen by the cars; lamps 0.30 m in front of the pole at 2.49 (green) and 3.04 m (red), lit by the code | 4k | M | model | ~400 |
| `SM_Road_Stripe`, `SM_Road_Dash`, `SM_Road_Line_Blue` | 3 × 0.5, 3 × 0.12, 5.3 × 0.12, flat | centre / along the road | 20 | S | model | ~9300, ~6000, ~1900 |
| `SM_Lamp_Turin_B` (five lanterns, squares) | 5.5 tall | base centre | 6k | S | model | not placed yet |

The last seven rows and the parked cars are placed by `City/StreetScene` from `unreal/import/santa_rita_scatter.json`
(`tools/street_scene.py`); the others by `City/CityProps`.

## GTT tram — Hitachi series 8000 (A3) — `Transit/GttTram`

Real: 28 m, 2.40 wide, 3.48 tall, five modules on three bogies, single-ended, two double doors (1.30 m) on the
**right side** of each suspended module, blue cab and roof, yellow lower sides,
black band of windows and doors (design Giugiaro). One mesh per module:

| Asset | Length (m) | Pivot / front | Budget | Detail | Status |
|---|---|---|---|---|---|
| `SM_GTT8000_Module0` (cab, on bogie) | 7.0 | centre of the module at rail-top height / cab end | 60k | L | model |
| `SM_GTT8000_Module1` (suspended, 2 doors) | 4.4 | same | 30k | L | model |
| `SM_GTT8000_Module2` (on bogie, pantograph) | 5.6 | same | 40k | L | model |
| `SM_GTT8000_Module3` (suspended, 2 doors) | 4.4 | same | 30k | L | model |
| `SM_GTT8000_Module4` (rear, lounge, on bogie) | 6.2 | same | 50k | L | model |

Doors as separate objects named `SM_GTT8000_DoorLeaf` (one leaf, 0.65 × 2.1 m, pivot at its hinge side, the leaf going
from the pivot towards Unreal's −Y; the code mirrors it for the other half of the door). The line-number display at
the top of the windscreen has its own slot, `M_Display`; its centre is 2.58 m up.

## Facade kit (A4) — 1950s–70s blocks of Santa Rita

Grid: floor height 3.0 m (ground floor 4.0 m), bay widths 1.5 / 3.0 / 4.5 m, wall plane at y = 0, pivot at the
bottom-left corner, front = street side. One trim sheet for all pieces.

| Asset | Bay (m) | Budget | Detail | Status |
|---|---|---|---|---|
| `SM_Facade_Window_Shutter` (window + roller shutter, half down) | 1.5 | 2k | M | model |
| `SM_Facade_FrenchWindow_Balcony` (door + slab + railing) | 3.0 | 5k | M | model |
| `SM_Facade_Window_Closed`, `SM_Facade_Window_Low`, `SM_Facade_Window_Open` (the same window, shutter down, low, up) | 1.5 | 2k | M | model |
| `SM_Facade_Balcony_Lattice` (white railing with diamonds), `SM_Facade_Balcony_Parapet` (concrete) | 3.0 | 5k | M | model |
| `SM_Facade_Ground_Shop` (shop front with sign band 0.6 m) | 4.5 | 4k | L | model |
| `SM_Facade_Ground_Entrance` (building entrance) | 3.0 | 3k | L | model |
| `SM_Facade_Blank`, `SM_Facade_Corner`, `SM_Facade_Cornice` | 1.5 / – / per metre | 0.5k | S | not needed for now: the building's own wall shows there |

The pieces have no wall of their own: the city's facade material hides its painted windows near the camera, where the
kit is drawn (`unreal/scripts/facade_materials.py`).

## Landmarks (A5)

| Asset | Based on | Detail | Status |
|---|---|---|---|
| `SM_Santuario_SantaRita` | OSM footprint (`art/refs/Santuario/`), 40 m bell tower, photos | L | model |
| `SM_Santuario_Inside` (nave, aisles, dome, apses, high altar, organ, side altars, windows, mosaics, pews; shares the pivot of the church) | the parish's leaflet and history, MuseoTorino, photos; the windows' and paintings' subjects are simplified | L | model |
| `SM_Stadio_Grande_Torino_Details` (stands, roof) | OSM outlines, photos | M | model |
| `SM_Torre_Maratona` | OSM outline, 40 m, photo | M | model |
| `SM_Stadio_Inside` (west side: atrium, corridor, changing rooms, press rooms, tunnel to the pitch, stairs to the tiers) | rooms from the drawings in a thesis of the Politecnico, photos; sizes and furniture partly invented | M | model |
| `SM_Braciere_Olimpico` (2006 Olympic cauldron) | OSM position, 57 m | M | model |

Pivot of the Santuario: middle of the front, front = Blender's −Y. The others lie along the city's axes (Blender +X =
east, +Y = north). Where each one goes and which generated volume it replaces: `art/placements.json`, read by
`unreal/scripts/import_art.py`.

## Places of Santa Rita (A7)

| Asset | Based on | Budget | Detail | Status |
|---|---|---|---|---|
| `SM_Giardino_Tina_Anselmi` (ground, paths, kerbs, basketball court, playground, marble plate) | OSM outline, paths and court; aerial and press photos | 60k | M | model |
| `SM_Via_San_Marino_11` (block of flats, open ground floor, garden, ramp, garage) | OSM outline and entrances; aerial photos, photos of a sale notice | 190k | M | model |
| `SM_Circolo_Stampa_Club` (club house with its hall, five indoor courts) | OSM outlines; aerial photos, photos | 150k | M | model |
| `SM_Circolo_Stampa_Grounds` (clay courts, pool, changing rooms, air dome, pitches, paths, walls and gates) | OSM, aerial photos, photos | 260k | M | model |
| `SM_Circolo_Stampa_Stadium` (brick tennis stadium, partly below the street) | OSM outline; aerial photos, photos | 60k | M | model |
| `SM_Parco_Rignon` (ground, paths, wall of the court, gates, railings, playgrounds, carousel, kiosks) | OSM outline, paths, areas; aerial photos, photos | 160k | M | model |
| `SM_Villa_Amoretti` (villa with its stairs, modern library behind it) | OSM outline, photos | 150k | M | model |
| `SM_Arancera_Rignon` (half circle of glazed arches, court) | OSM outline, photos | 60k | M | model |
| `SM_Centomila_Rignon` (Sala dei Centomila, Centro d'incontro, garage) | OSM outlines, one photo of the Centro d'incontro | 60k | S | model |
| `SM_Rignon_Inside` (villa with its painted hall and stairs, library, reading room, Arancera, Sala dei Centomila, Centro d'incontro; shares the pivot of the park) | history of the villa by the city libraries, MuseoTorino, photos of the hall; the plan of the smaller rooms is invented | 60k | M | model |
| `SM_Pala_Inalpi` (Inalpi Arena: steel box, glazed ground floor with foyers, bars and stairs, fence) | OSM outline; aerial photos, photos | 120k | M | model |
| `SM_Pala_Inalpi_Bowl` (court 7.5 m below the street, stands, gallery, ceiling, scoreboard) | depth from Archweb; photos | 90k | M | model |
| `SM_Pala_Inalpi_Seats` (11,774 seats, no collision: the bowl has it) | photos | 140k | S | model |
| `SM_Piazza_Santa_Rita` (four paved islands, traffic islands, lawns, churchyard with its wall and gate, planters, floodlight poles) | OSM outlines and trees; aerial photos | 45k | M | model |
| `SM_Romo` (kebab and pizza shop to walk into: front with its board, counter with two spits, oven, fridge, tables) | OSM position and wall; the rest invented | 45k | M | model |
| `SM_Stadio_Recinto` (fences, gates, entrance shelters with turnstiles, paving of Piazzale Grande Torino) | OSM fences, gates, shelters and outline; the rest invented | 90k | S | model |
| `SM_Piscina_Monumentale` (the covered pool of 1933 to walk into: hall, stairs, stands, pool, 10 m platform) | OSM outline; booklet of 1933 (sizes, photographs) | 140k | M | model |
| `SM_Centrale_Latte` (milk plant: hall under ten parabolic arches to walk through, gate, wings, water tower, chimney, yards) | OSM outlines, heights of hall and tower; photographs of 2018 | 140k | M | model |
| `SM_Palazzo_Nuoto` (swimming palace of 2011 to walk into: canopy, hall, 50 m pool, stand, outside stairs) | OSM outline; photographs of 2019 | 140k | M | model |
| `SM_SME` (School of Management and Economics, the Poveri Vecchi palace: outside of the closed blocks, central pavilion, chimney, railing) | OSM outlines; drawings of 1883, photos | 190k | M | model |
| `SM_SME_Wing` (hall, corridor of busts, great stairs, north wing on seven floors with its rooms, glass block with the Jona room) | drawings of 1883, list of rooms of the university, photos | 190k | L | model |
| `SM_Armi_Park` (Piazza d'Armi: lawns, paths, the three pools) | OSM, aerial photos; study in `refs/Piazza_Armi/` | 60k | S | model |
| `SM_Armi_Pond` (pond to wade in, broken wooden fence, hide for watching birds) | OSM outline, city council papers | 60k | S | model |
| `SM_Armi_Sport` (military sports ground, open in the game: track, pitches, riding field and hall, 15 buildings to walk into) | OSM, aerial photos | 260k | M | model |
| `SM_Armi_Play` (playgrounds, rides, bowls, dog areas, cat colony, kiosks, the monument, "Punti di vista") | OSM, photos | 160k | M | model |
| `SM_Madonna_Rose` (church of 1961-63: walls, roof, forecourt, ramp, low side buildings) | `art/refs/Madonna_delle_Rose/STUDY.md` | 60k | M | model |
| `SM_Madonna_Rose_Inside` (upper church, lower church, sacristy; same pivot) | same | 90k | M | model |
| `SM_Aquatica` (municipal pool "Galileo Ferraris": both pools, small pool, changing rooms, fence) | `art/refs/Aquatica/STUDY.md` | 90k | M | model |
| `SM_Piscina_Sebastopoli` (two pools, foyer, gallery, changing rooms, spa, gym above) | `art/refs/Piscina_Sebastopoli/STUDY.md` | 90k | M | model |
| `SM_Torino_Nuoto` (pool hall, foyer, porch) | `art/refs/Torino_Nuoto/STUDY.md` | 60k | M | model |
| `SM_Torino_Nuoto_Street` (building along via Filadelfia: changing rooms, fitness, upper room) | same | 60k | M | model |
| `SM_Filadelfia` (Stadio Filadelfia: both pitches, open terraces, square with steles, obelisk, ticket office, remains of the old curves, walls, masts) | `art/refs/Filadelfia/STUDY.md` | 90k | M | model |
| `SM_Filadelfia_Stand` (the covered stand: seats, gallery, hall, gym, press room, changing rooms below ground, tunnel to the pitch) | same | 120k | M | model |
| `SM_Arco_Olimpico` (red arch of 2006 with its stays, footbridge over the railway, spiral stair, covered walkway to the Lingotto) | `art/refs/Passerella_Olimpica/STUDY.md` | 60k | M | model |
| `SM_Mercati_Generali` (former wholesale market of 1934: two halls of parabolic arches, entrance with the tower, middle pavilion) | `art/refs/Mercati_Generali/STUDY.md` | 90k | M | model |
| `SM_Lingotto` (the long factory: five storeys, courts, inner garden, hall of the ground floor, stair to the roof, head building) | `art/refs/Lingotto/STUDY.md` | 200k | M | model |
| `SM_Lingotto_Track` (its roof: test track with the banked curves, islands of plants, gallery box with canopy, dome, helipad) | same | 90k | M | model |
| `SM_Lingotto_Ramps` (the two spiral ramps, from the street to the track) | same | 90k | M | model |
| `SM_Armi_Basket` (basketball court repainted in 2021; its own pivot) | OSM, a photo | 30k | M | model |
| `SM_SME_Polo` (Nuovo Polo Didattico: green roof, ramps, galleries, cistern, rooms on three floors down to 7.4 m) | OSM outline, list of rooms, photos | 120k | L | model |
| `SM_SME_Seats` (seats, desks, tables, books, signs of the rooms; no collision: the other meshes have it) | seats per room of the university | 260k | S | model |

Folder `art/exports/Landmarks/`. Pivot and front are in `art/placements.json`; a place on open ground has no `hides`.
A model that takes the place of a generated building has `replaces` (a point inside it, [east, south], or a list
of points when it stands for several buildings): the exporter gives
that building a mesh of its own, called as `hides`. If it goes below the street, `opening` is the outline cut out of the
ground (`openFront`, the two ends of a wall of the export: its ground floor is left open, for a shop one walks into; the pitch or pool of the map that lies in an opening goes too): inside it the model must have its own floor, with `UCX_` shapes (`collide_hull` in `nt_art.py` for ramps and stairs).
`replacesLandmarks` does the same for the shapes under `L` in `data/torino.json` (ids: `rignon`, `villaAmoretti`...). The four models of
Parco Rignon share pivot and front, and so do the four of the School of Management and the first four of Piazza d'Armi.
Trees, benches, bins, lamps and hedges of a place are not in its mesh: its script lists them under `props` in the same
file and `python tools/street_scene.py --layout` puts them in the game. A fifth number is the height above or below the
street (cars in the garage); `ownTrees`: the trees of the map inside `instead` are left to the script too; `lights` are lamps that really light covered places, `keepClear` spots without parked cars.

## Vehicles and people (A6)

Cars of typical Italian city shapes **without real brands or logos**; pedestrians via MetaHuman (code track) or
simple low-poly people. Pivot: centre on the ground, front = the car's nose.

| Asset | Size (m) | Budget | Detail | Status |
|---|---|---|---|---|
| `SM_Car_Hatchback`, `SM_Car_City_Tall`, `SM_Car_SUV` (complete, for parked cars and simple traffic) | 3.95 / 3.65 / 4.2 long | 25k | M | model |
| `SM_Car_Hatchback_Body`, `SM_Car_City_Tall_Body`, `SM_Car_SUV_Body` (no wheels) | same | 25k | M | model |
| `SM_Car_City_Square`, `SM_Car_City_Square_Body` (squared-off tall city car) | 3.69 long | 25k | M | model |
| `SM_Car_Retro`, `SM_Car_Retro_Body` (small round three-door) | 3.57 long | 25k | M | model |
| `SM_Car_Chic`, `SM_Car_Chic_Body` (small elegant five-door) | 3.84 long | 25k | M | model |
| `SM_Car_Supermini`, `SM_Car_Supermini_Body` (plain five-door supermini) | 4.09 long | 25k | M | model |
| `SM_Car_Crossover`, `SM_Car_Crossover_Body` (small crossover) | 4.08 long | 25k | M | model |
| `SM_Car_Offroad`, `SM_Car_Offroad_Body` (family 4x4) | 4.34 long | 25k | M | model |
| `SM_Car_Old_4x4`, `SM_Car_Old_4x4_Body` (boxy little 4x4 of the 1980s) | 3.38 long | 25k | M | model |
| `SM_Car_Police`, `SM_Car_Police_Body` (light blue and white, light bar, no emblems) | 3.95 long | 25k | M | model |
| `SM_Car_Wheel` | Ø 0.60, 0.20 wide, pivot at its centre, outside = the car's right side | 3k | M | model |
| `SM_GTT_Bus` | 12 × 2.55 × 3.25, three double doors on the right | 40k | M | model |

The paint is the first slot of the cars (`M_Paint_…`): the code can put any other paint on it. Wheel centres (forward of
the pivot, metres): hatchback ±1.24, tall car −1.15 / 1.17 (radius 0.29), SUV −1.30 / 1.32 (radius 0.335);
the seven of `build_cars_turin.py`: `Transit/CarModels.cpp` (checked by `tests/test_cars_trees.py`).

| Asset | What | Budget | Detail | Status |
|---|---|---|---|---|
| `SM_Person_A`, `SM_Person_B`, `SM_Person_C`, `SM_Person_D`, `SM_Person_E`, `SM_Person_F`, `SM_Person_G`, `SM_Person_H` | trunk and head: coat with scarf, jacket with long hair and bag, sweater with backpack (the player), elderly with a hat, red sweater with curls, shirt with glasses, elderly in a coat, hoodie with cap | 22k | S | model |
| `SM_Person_A_Leg`, `SM_Person_B_Leg`, `SM_Person_C_Leg`, `SM_Person_D_Leg`, `SM_Person_E_Leg`, `SM_Person_F_Leg`, `SM_Person_G_Leg`, `SM_Person_H_Leg` | one thigh, pivot at the hip, used for both | 1.8k | S | model |
| `SM_Person_A_Shin`, `SM_Person_B_Shin`, `SM_Person_C_Shin`, `SM_Person_D_Shin`, `SM_Person_E_Shin`, `SM_Person_F_Shin`, `SM_Person_G_Shin`, `SM_Person_H_Shin` | one shin with the shoe, pivot at the knee | 4.2k | S | model |
| `SM_Person_A_Arm`, `SM_Person_B_Arm`, `SM_Person_C_Arm`, `SM_Person_D_Arm`, `SM_Person_E_Arm`, `SM_Person_F_Arm`, `SM_Person_G_Arm`, `SM_Person_H_Arm` | one upper arm, pivot at the shoulder, used for both | 1.8k | S | model |
| `SM_Person_A_Forearm`, `SM_Person_B_Forearm`, `SM_Person_C_Forearm`, `SM_Person_D_Forearm`, `SM_Person_E_Forearm`, `SM_Person_F_Forearm`, `SM_Person_G_Forearm`, `SM_Person_H_Forearm` | one forearm with the hand, pivot at the elbow | 5.2k | S | model |
| `SM_Weapon_Bat`, `SM_Weapon_Pistol`, `SM_Weapon_Shotgun` | in the player's hand (`Player/Weaponry`): pivot in the hand, front = where it points; no real make | 2k | S | model |
| `SM_Weapon_Vest` | armoured vest on the trunk of `SM_Person_C`: pivot on the ground between the feet | 2k | S | model |

People are five meshes each, four of them used twice, so the code can make them walk by turning hips, knees, shoulders and
elbows, without a skeleton. Pivot of the trunk: on the ground between the feet, front = the face. Hips at 0.90 m, ±0.095 m
to the sides; knees 0.43 m below; shoulders at 1.40 m, ±0.188 m (B, E, G ±0.166); elbows 0.29 m below, all times the
person's height / 1.75: A 1.78, B 1.68, C 1.75, D 1.66, E 1.70, F 1.82, G 1.61, H 1.73. The game also swaps the `M_Cloth_…`
materials for others of the same family. Invented people: nobody real.
