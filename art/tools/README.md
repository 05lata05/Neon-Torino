# Blender tools

Reproducible generators and checks for the art track. They run in Blender 5.3 (`blender --background --python <file>`)
or in plain Python 3.13 with Blender as a module (`pip install bpy==5.3.0 pillow numpy`).

| Script | What it does |
|---|---|
| `build_textures.py` | every texture set and `art/materials.json` (only needs numpy and Pillow; downloads from Poly Haven) |
| `nt_art.py` | the shared library: shapes with UVs in metres, collision boxes, export in Unreal's axes, preview renders |
| `build_props.py` | calibration arrow, street furniture, trees |
| `build_trees_turin.py` | more street trees of Turin (nettle tree, maples, horse chestnut, upright oak, cherry plum, a second plane), grown by the script of `build_props.py`; `-- none`: only the files |
| `build_tram.py` | the GTT tram |
| `build_santuario.py`, `build_stadium.py` | the landmarks (the second also writes positions in `art/placements.json`) |
| `build_san_marino_11.py` | via San Marino 11 (A7): building, garden, garage, and the cedar; checks that every way in is open to people and cars (`ROUTES`). After it: `npm run unreal`, `python tools/street_scene.py --layout`. `-- none`: only the files, no pictures; `-- Street Ramp`: only those pictures |
| `build_circolo_stampa.py` | Circolo della Stampa Sporting (A7): club house and indoor courts, grounds with pool and courts, brick stadium, copper beech and poplar; checks that every way in is open (`ROUTES`). After it: `npm run unreal`, `python tools/street_scene.py --layout`. `-- none`: only the files; `-- Pool Stadium`: only those pictures |
| `build_pala_inalpi.py` | Inalpi Arena (A7): outside, foyers, stands, court; checks that every way in is open (`ROUTES`). After it: `npm run unreal`, `python tools/street_scene.py --layout`. `-- none`: only the files; `-- Hall Court`: only those pictures |
| `build_piazza_santa_rita.py` | Piazza Santa Rita (A7): islands, lawns, churchyard, floodlight poles; writes trees, lamps and bins in `placements.json`. After it: `python tools/street_scene.py --layout` |
| `build_romo.py` | Romo, kebab shop in via San Marino (A7), in the open ground floor of a generated block. After it: `npm run unreal`, `python tools/street_scene.py --layout` |
| `build_stadio_recinto.py` | around the Stadio Olimpico (A7): every fence, gate and entrance shelter of OpenStreetMap, turnstiles, lights on tower and cauldron. After it: `python tools/street_scene.py --layout` |
| `build_piscina_monumentale.py` | the covered pool of 1933 beside the stadium (A7), outside and inside; checks on every run that nine ways can be walked. After it: `npm run unreal`, `python tools/street_scene.py --layout` |
| `build_centrale_latte.py` | the Centrale del Latte (A7): hall with its arches, inside too, gate on via Filadelfia, wings, water tower, chimney. After it: `npm run unreal`, `python tools/street_scene.py --layout` |
| `build_palazzo_nuoto.py` | the Palazzo del Nuoto by Arata Isozaki (A7), outside and inside; checks on every run that six ways can be walked. After it: `npm run unreal`, `python tools/street_scene.py --layout` |
| `build_sme.py`, `sme_parts.py` | School of Management and Economics (A7): palace, north wing, Nuovo Polo Didattico, all lecture rooms; checks that every room is reached from the street (`ways()`); the second file has the walls, roofs, stairs and seats. After it: `npm run unreal`, `python tools/street_scene.py --layout`. `-- none`: only the files; `-- Hall Cistern`: only those pictures; `-- draft Hall`: small and quick |
| `build_parco_rignon.py` | Parco Rignon (A7): park, Villa Amoretti, Arancera, Sala dei Centomila; checks that every path of the map and the villa's stairs are open. After it: `npm run unreal`, `python tools/street_scene.py --layout`. `-- none`: only the files; `-- Villa Gate`: only those pictures |
| `build_tina_anselmi.py` | Giardino Tina Anselmi (A7) and the hedge; writes its trees and benches in `art/placements.json` |
| `build_filadelfia.py` | Stadio Filadelfia (A7), grounds and stand; checks its ways on every run. After it: `npm run unreal`, `python tools/street_scene.py --layout` |
| `build_arco_olimpico.py` | red arch and footbridge of 2006 (A8), covered walkway to the Lingotto; checks its ways on every run. After it: `npm run unreal`, `python tools/street_scene.py --layout` |
| `build_mercati_generali.py` | former wholesale market (A8): arcades, entrance, tower; checks its ways. After it: `npm run unreal`, `python tools/street_scene.py --layout` |
| `build_lingotto.py` | Lingotto (A8): building, roof with the test track, ramps; checks the ways of cars and people. The numbers of the track are also in `Player/RoofTrack.cpp`. After it: `npm run unreal`, `python tools/street_scene.py --layout` |
| `build_work_vehicles.py` | van and taxi, with the car maker of `build_cars_turin.py` |
| `build_people.py` | eight invented people in five parts each (A6); `-- draft B C`: only those, quick pictures |
| `clay.py` | shapes out of volumes that melt into each other, for people and other soft things |
| `build_weapons.py` | what the player holds: bat, pistol, shotgun, vest (no real make) |
| `build_vehicles.py` | cars and the GTT bus |
| `build_cars_turin.py` | the seven cars most common in Turin, by class; `-- none`: only the files, `-- draft`: small pictures. How they drive is in `unreal/NeonTorino/Config/DefaultGame.ini`, `[/Script/NeonTorino.CarSpecs]` |
| `build_facades.py` | the facade kit |
| `preview_city.py` | renders a corner of the city with the data Unreal uses and the models in their place |
| `export_selected.py` | exports a model made by hand (run it from Blender's Scripting tab) |
| `check_exports.py` | reads every FBX as Unreal does: units, axes, transforms, extent |

The generators overwrite their own `.fbx`, `.blend` and renders: to change a model by hand, save the `.blend` under
another name, or remove the model from the generator, and say so in `art/ASSETS.md`.

`art/source/*.blend` hold the finished models; `art/renders/` the previews; `art/qa/` the measurements.
