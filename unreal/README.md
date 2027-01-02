# Neon Torino in Unreal Engine

The game, made with Unreal Engine 5.8 for PC (Windows). Game logic in C++, the city generated from real data.

- `NeonTorino/`: the C++ project (Vehicle template, C++). Level `Content/Maps/SantaRita` (World Partition, one file
  per actor) with the city in `Content/SantaRita`, vehicle GameMode and Player Start at `0, 0, 100`.
- `import/santa_rita.glb`: Santa Rita as a 3D file (roads, sidewalks, parks, water, pitches, buildings with their
  real footprints, courtyards and heights, the landmarks). Generated from `data/torino.json` by
  `tools/export_gltf.mjs` (`npm run unreal`): never edit it by hand, regenerate it when the map data changes.
- `import/santa_rita_facades.json`: where the facade kit pieces go on the apartment blocks (see "Facade kit layout").
- `../art/refs/Santuario/` and `../art/refs/Stadio_Grande_Torino/`: the landmarks' real OSM outlines as `.obj` edge
  loops for the art track, written by `tools/landmark_refs.mjs` (also run by `npm run unreal`). The header of each
  file gives its pivot's position in the city, in the same local metres as `import/santa_rita_data.json`.
- `scripts/build_level.py`: editor script that rebuilds the city in the SantaRita level in one go (steps 4–6 below):
  imports the .glb, sets collision, places one actor per mesh, sets the game mode and the Player Start, saves.
  Tried in Unreal Engine 5.8. Only the meshes that are new or changed are imported (a hash for each), so Git sees only
  their files. `python tools/city_diff.py` says which blocks changed since the last commit before opening Unreal.
- `scripts/setup_collision.py`: editor script that gives the imported meshes their collision.
- `scripts/facade_materials.py`: procedural facade materials (`/Game/NeonTorino/Facades`): the master `M_Facade`
  draws a window per bay and per floor from the facade UVs (frame, sill, roller shutter, floor line; shop windows or
  a garage door on the ground floor), one instance `MI_Facade_*` per facade type. `build_level.py` runs it and puts
  the instances on the facade slots of the city meshes. Change the look by editing the `TYPES` table and running
  `build_level.py` again. Tried in Unreal Engine 5.8.
- `scripts/weather_materials.py`: what night and rain need in the materials: the parameter collection `MPC_City` (night, lit
  windows, wet ground, rain: written by `City/CityWeather` while playing), the shining shop signs, the falling rain and the
  node that `import_art.py` puts in `M_ArtPBR` (puddles, lamps, lit windows). Which texture sets get wet or shine:
  `SET_WEATHER` and `VARIANTS` in `import_art.py`. Tried in Unreal Engine 5.8.
- `import/santa_rita_scatter.json`: parked cars, crossings, blue lines, traffic lights, fountains and containers, written
  by `tools/street_scene.py` from OpenStreetMap (run it again after `npm run unreal` changes the roads).
- `scripts/update_all.py` (double-click `import_art.bat` in the main folder): `build_level.py`, then `import_art.py`.
  Not tried in the editor yet.
- `scripts/import_people.py`: the realistic people (`art/real_people/`) as skeletal meshes, `/Game/Art/RealPeople`, in the clothes of every season; run by `update_all.py`. Without
  them the people keep their jointed meshes.
- `scripts/import_art.py`: editor script that imports the art track's Blender exports (`art/exports/<Category>/SM_*.fbx`
  and `art/textures/<Set>/T_<Set>_<Map>.png`) into `/Game/Art/` with fixed settings: scale 1, files already in Unreal's axes,
  collision from the `UCX_` meshes, normal maps with the green channel flipped, ORM as linear masks, one material
  instance `MI_<Set>` per texture set from the master `/Game/Art/Materials/M_ArtPBR` (the paint of the cars, `MI_Paint_*_Car`, from `M_ArtCarPaint`: the same under clear varnish), put on the matching mesh
  slots. The Output Log lists the names that break `art/ASSETS.md` and the size in metres of every mesh. Run it after
  `git lfs pull`; it re-imports only the files that changed. The name rules are in `scripts/art_contract.py`
  (tested by `tests/test_art_contract.py`). Written without Unreal: not tried in the editor yet (box ⇄ A0).

Roofs: the OpenStreetMap roof shapes (gabled, hipped, pyramidal, skillion) where mapped, gabled roofs on small
untagged houses, flat elsewhere; the rules and what is invented are at the top of `tools/roofs.mjs`.

Facades: one material per facade type, so each can get its own texture: `Facade_Block_*` (1950s–70s apartment
blocks: ochre, yellow, cream, grey plaster and brick), `Facade_Historic_*` (older low houses), `Facade_Industrial`,
`Facade_Commercial`, `Facade_Public`, `Facade_Church`, `Facade_Garage`. The type comes from the OSM building tag or
the Arpa Piemonte use; the rules and what is guessed are at the top of `tools/facades.mjs`. Facade UVs count
**window bays and floors**: one texture tile = one bay (about 3 m, a whole number per wall) × one floor; V goes from
0 to 1 on the ground floor (4 m on apartment blocks), then +1 per floor, so a facade texture lines up with the floors.

Units: metres in the file, converted by Unreal to centimetres. The origin (0, 0, 0) is on the street next to
piazza Santa Rita, where the browser game starts. Meshes are split in 250 m tiles, one material per surface type
(asphalt, sidewalk, grass, facades…); UVs are in metres ready for real textures, except the facades (above).

## Gameplay data for traffic, transit and street furniture

`npm run unreal` also writes `import/santa_rita_data.json`. All positions are ground-plane
`[east, south]` metres relative to the **same origin as the GLB**, recorded in `coordinates.originMapMetres`.
For a point `[e, s]`, the matching glTF point is `[e, 0, s]`. Apply the same axis and unit conversion
as the city import when placing it in Unreal.

- `roadGraph.nodes` stores positions. Each directed edge `[from, to, street]` indexes the two nodes
  and one entry in `roadGraph.streets`. Follow edges in the listed direction. Two-way segments have two edges.
  Shared mapped vertices connect streets. A crossing drawn without a shared vertex creates no junction.
- Street records retain the map class and name, total mapped lane count (`null` if unknown), and the original
  one-way flag (`1` forward, `-1` reverse, `0` both). Pedestrian-only ways are excluded from the vehicle graph.
  `maxSpeedKmh` is the numeric OpenStreetMap `maxspeed` in km/h for the whole way. It is `null` when a
  supported numeric value is unavailable. Directional, conditional and symbolic limits are outside this export.
  Lane-by-lane movements and turn restrictions are outside the source data.
- `tramTracks` contains track polylines. `tramLines` keeps each route variant with its line number and ordered points.
  `tramStops` and `busStops` keep the source names and positions, including separate platforms with the same name.
- `streetFurniture` contains `trees`, `streetLamps`, `benches` and `wasteBins`. Each entry has an
  `osmNodeId` string and a `position` in the same local metres as the stops, rounded to the map's 0.5 m resolution.
  Trees also have the OSM `genus` (e.g. `Tilia`, `Platanus`) when it is mapped; `CityProps` picks the species model from it.
  Only individually mapped nodes inside the playable bounds are included. Tree rows and unmapped objects produce no points.
  Use the existing stop arrays for GTT stops. This export provides positions for a future placement pass.

- `shopSigns` contains named shops and venues as visual references for signs. Each entry contains the original
  `name`, the OSM `category` (for example `shop=bakery`), an `osmId` with an `n`, `w` or `r` prefix,
  `level` (0 if ground floor is tagged, otherwise `null`), and its local `position`.
  A point is the mapped location or a marker derived from the mapped outline. Confirm the floor, storefront and
  orientation in the editor before placing a sign. The data is for scenery, as described in [the realism standard](../docs/REALISM.md).
  To refresh `data/santa_rita_shop_signs.json` from the map tiles, run `npm run map`, then `npm run unreal`.

## Facade kit layout

`npm run unreal` also writes `import/santa_rita_facades.json`: the layout of the facade kit (`art/ASSETS.md`, A4) on
the 1950s–70s apartment blocks (facade type `block`, 3 levels or more), for the C++ assembly. Same origin and axes as
`santa_rita_data.json`. The rules and the invented details are at the top of `tools/facade_kit.mjs`.

- `unit` is 1.5 m; `pieces` maps a letter to its kit asset and width in units: `W` window with roller shutter (1),
  `B` French window with balcony (2), `S` shop front (3), `E` building entrance (2), `X` blank (1).
- Each of `buildings` has the GLB building index, its facade `material`, `levels`, `groundFloorHeight` (4 m),
  `floorHeight` (3 m), `height` and its outer `walls` in ring order, so every wall start is a corner.
- A wall goes `from` → `to`, with the outward `normal`, `kind` (`street`, `party` or `other`), `scale` (every piece is
  stretched along the wall by it, so the pieces fill the wall exactly), the `ground` floor pieces and the `upper`
  pieces (the same for every floor above). Pieces are laid from `from` to `to`.
- `shops` on a wall: the index of its `S` piece in `ground` and the real `osmId`, `name` and `category`, for the
  sign on the sign band.

`City/FacadeKit` (C++, spawned in the SantaRita level when play starts) reads this file and places the pieces: each by
its contract pivot (bottom-left corner seen from the street, front +X outwards), stretched along the wall by `scale`,
the ground floor from 0 to 4 m, then one row of `upper` per floor. Every piece has a mesh slot in the actor's Details
panel; an empty slot takes the asset of the same name from `/Game/Art` (imported by `scripts/import_art.py`), else a
placeholder is drawn: balcony slab and railing, dark shop window, entrance door (plain windows only with
`bPlaceholderWindows`, since the facade material already draws them). The real shop names go on the shop fronts' sign
band (3.4–4.0 m); `CityProps` skips those shops. Pieces farther than `CullDistance` (400 m) are not drawn. Written
without Unreal: not tried in the editor yet.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.

## What the C++ adds when play starts

`Transit/TransitSubsystem` spawns these actors in the SantaRita level, unless one was already placed by hand (to change its
settings in the Details panel):

| Class                      | What it does                                                                                                                                                                                                                                                                                                                                                                                                      | To lighten it                                                                     |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `Transit/TramNetwork`      | trams on lines 4 and 10, to get into at the stops (E)                                                                                                                                                                                                                                                                                                                                                             |                                                                                   |
| `Transit/CityTraffic`      | cars driving on the road graph around the player; buses on their real lines, to get into at the stops (E)                                                                                                                                                                                                                                                                                                         | `NumCars`                                                                         |
| `City/FacadeKit`           | windows, balconies, shop fronts on the apartment blocks                                                                                                                                                                                                                                                                                                                                                           | `CullDistance`                                                                    |
| `City/CityProps`           | single trees, lamps, benches, bins, stops, shop signs                                                                                                                                                                                                                                                                                                                                                             |                                                                                   |
| `City/StreetScene`         | parked cars, rows of trees, crossings, traffic lights, toret                                                                                                                                                                                                                                                                                                                                                      | `ParkedCars`, cull distances                                                      |
| `City/CityWeather`         | time of day, rain, haze, street lamps and headlights that light the road                                                                                                                                                                                                                                                                                                                                          | `LampLights`, `CarLights`                                                         |
| `City/CityAudio`           | plays the sounds computed in `City/CitySound.h` (tried without Unreal by `tests/city_sound.cpp`)                                                                                                                                                                                                                                                                                                                  | `Volume`                                                                          |
| `City/StreetPhysics`       | parked cars, bins, benches, railings and lamps that move when the player hits them, marks of the tyres                                                                                                                                                                                                                                                                                                            | `MaxBodies`                                                                       |
| `Player/CarHandling`       | how the player's car drives                                                                                                                                                                                                                                                                                                                                                                                       | numbers in `NeonTorino/Config/DefaultGame.ini`                                    |
| `City/CityPeople`          | people on the sidewalks, each with an errand that suits day, hour and weather; they cross at the zebras, use shops, buses and trams; talking to them (`City/PeopleTalk`)                                                                                                                                                                                                                                          | `NumPeople`                                                                       |
| `City/Neighbours`          | the sixteen people one meets again: names, trades, blocks, hours, what they say and give                                                                                                                                                                                                                                                                                                                          | the table at the top of the .cpp                                                  |
| `City/CityCalendar`        | the year: weather, holidays, school, matches, market, snow, leaves, how many people go out and why; pure functions of the date                                                                                                                                                                                                                                                                                    |                                                                                   |
| `City/CityEvents`          | market, football and runners in the park, supporters, Christmas lights                                                                                                                                                                                                                                                                                                                                            |                                                                                   |
| `City/PersonMesh`          | realistic look of a person: a skinned mesh whose bones follow the nine parts of `City/WalkingBody`, so all its poses stay; which model for which look and clothes is at the top of the `.cpp`; clothes follow the season (meshes ending in L, S, W from `art/tools/build_people_outfits.py`); `nt.RealPeople 0` for the jointed bodies, `nt.Season 0/1/2` for summer, mid-season, winter clothes (`-1`: the date) |
| `City/CityGroups`          | people who stay in a place: chats on the sidewalk, benches, tables outside the bars, parents and pupils at the school gates, by day, hour and weather; they jump aside from vehicles                                                                                                                                                                                                                              | `NumPeople` (.h)                                                                  |
| `City/HomePeople`          | people on the balconies, and those who leave by the front door and come home, by day, hour, weather and household                                                                                                                                                                                                                                                                                                 | `NumPeople`, `MostWalking` (.h)                                                   |
| `City/RoomPeople`          | pupils, teachers, readers and clerks on the chairs of schools and offices, by day and hour                                                                                                                                                                                                                                                                                                                        |                                                                                   |
| `City/Fireworks`           | fireworks at New Year and on the evening of 24 June                                                                                                                                                                                                                                                                                                                                                               |                                                                                   |
| `City/ShopInteriors`       | furniture, shopkeepers, customers who queue at the till, a basket to fill at the shelves, opening hours and shutters of the shops one can enter; the emergency room and the police stations                                                                                                                                                                                                                       | `DrawDistance`                                                                    |
| `Player/DeliverySystem`    | the jobs: parcels, taxi fares, races against three cars; money                                                                                                                                                                                                                                                                                                                                                    | rewards, speeds for times and medals                                              |
| `Player/CarSpecs`          | how each model of car drives (weight, engine, top speed, driven wheels, grip, brakes, steering) and how often it is seen                                                                                                                                                                                                                                                                                          | `[/Script/NeonTorino.CarSpecs]` in `NeonTorino/Config/DefaultGame.ini`            |
| `Player/CarGarage`         | the player's garage: a green ring, `B` puts the car away, `1`–`6` on foot takes one out                                                                                                                                                                                                                                                                                                                           | place (top of the .cpp), radius                                                   |
| `Player/RaceRivals`        | the three other cars of a street race                                                                                                                                                                                                                                                                                                                                                                             | grip in the bends, brakes (top of the .cpp); their speeds are in `DeliverySystem` |
| `Player/PropertySystem`    | eight invented businesses to buy with B (blue discs, gold once bought) that earn while you play                                                                                                                                                                                                                                                                                                                   | how fast they pay back, how much the till holds                                   |
| `Transit/PoliceHelicopter` | from four stars a helicopter follows the player with its searchlight and keeps the police on the track; a roof hides from it; blue lights of the police cars on the street                                                                                                                                                                                                                                        | `FromLevel`, `Height`, `Fuel`, `Refuel`                                           |
| `Player/Racket`            | a gang that now and then wants money from one of the businesses of the player: pay with B, fight, or lose the till                                                                                                                                                                                                                                                                                                | `Every`, `Patience`                                                               |
| `Player/CarDents`          | dents, folded bonnets, cracked panes and lamps after a crash, on the player's car and the traffic; the bodies of the cars are imported with their triangles readable by the game (`import_art.py`)                                                                                                                                                                                                                | `Fine`, `Deep` (top of the .cpp)                                                  |
| `Player/CityActivities`    | things to do on foot with F inside the places: kebab, candle, penalties, free throws, swimming, diving, reading, sauna; records                                                                                                                                                                                                                                                                                   | places, prices and rules (top of the .cpp), `Radius`                              |
| `Player/Weaponry`          | the gun shop, what the player holds, blows and shots; weapons stay in the pocket in the real places listed in the zone's `gameplay.json`                                                                                                                                                                                                                                                                          | the table at the top of the .cpp                                                  |
| `Player/StuntRamps`        | wooden ramps to jump from with the car, where the zone's `gameplay.json` says                                                                                                                                                                                                                                                                                                                                     |                                                                                   |
| `Player/RoofTrack`         | timed laps of the track on the roof of the Lingotto                                                                                                                                                                                                                                                                                                                                                               |                                                                                   |

`City/RoadRoute` finds the way by road, `Player/CarSmoke` draws the smoke; `Player/GameMenu` is the menu
(at the start and with F1 or Esc: sound, radio, graphics quality, full screen, language, keys, quit), drawn by the HUD, no Blueprint; `Player/OnFootPlayer`, `Player/CarSkin` and `Player/StreetHud` are the player on foot (with their health: cars, falls, fainting), the look of a stolen car and the HUD.
The models come from `/Game/Art`: run `import_art.bat` first. `CityTraffic`, `StreetScene` and `CityPeople` were first written without Unreal:
the logic of traffic, people and street scene was run on the real data with a stand-in for the engine, not in the editor.

## Finding your way in the code

Each file begins with what it does, what is real and what is invented. `City/` is the city and its people, `Transit/` what drives on
roads and rails, `Player/` what the player does and sees.

- **A new system**: a class of its own, one `Begin<…>` line in `Transit/TransitSubsystem.cpp`, one row in the table above.
- **One system that needs another**: `FindSystem<ACityWeather>(GetWorld())` (`City/CitySystems.h`), never a search through the level.
- **Data of the city**: `FCityData` with a file of `CityFiles` (`City/CityData.h`), the only place that knows their names. Places of a
  zone go in `data/zones/<zone>/gameplay.json`, not in the code.
- **Texts**: short ones in `City/Texts.h`, Italian and English side by side; what people say stays with them.
- **People who stay somewhere** (homes, rooms, groups) begin from `City/LentPeople`; who walks the streets is in `City/CityPeople`.
- **Large classes are in several files by subject**: traffic in `Transit/CityTraffic*.cpp` (the list is in `CityTrafficParts.h`), what is
  drawn on the screen in `Player/StreetHud*.cpp` (the list is in `StreetHud.h`).

`tests/test_game_code.py` checks the rules that a program can check. Every `.cpp` is compiled on its own (`bUseUnity = false`): names
used inside two files cannot clash, and a change compiles only its file.

## Playing

Double-click `play.bat` at the repository root: it pulls the latest changes (Git and Git LFS), builds the C++ module
if it changed and starts the game in a window (`UnrealEditor.exe … -game`), without opening the editor.

The first time, and whenever something changed in `art/` or in the map, double-click `import_art.bat` before it: it brings
the Blender models and materials into `Content/Art` (not in Git: every PC imports its own) and puts the landmarks in the
level. It saves changes to the level and to the city's materials: commit those only on purpose.

A day lasts 48 minutes and starts in the late afternoon; rain comes and goes. **T** moves the clock one hour ahead, **P** turns the
rain on or off, **N** goes to the next day and **Shift+N** a month ahead. The date is saved between games.

## A version for friends without Unreal

Double-click `package.bat` (after `import_art.bat`): it makes `unreal/Packaged/NeonTorino-Windows.zip`, to be put in the
GitHub Releases. Whoever plays unzips it and starts `NeonTorino.exe`; Windows may warn that the program is not signed.
Tried on 2026-12-26 (31 minutes, 650 MB zip): menu, driving and getting out work in the packaged game.

## Checking the game before a pull request

Close Unreal and double-click `check_game.bat` (or `python tools/check_game.py`): in about two minutes it starts the game in a
small window and checks that the level loads, that traffic, people, shops and the rest are there, that the car drives and brakes,
and that the ground holds and the frame rate is fair in four streets. It uses saves and settings of its own.

## Opening the project (Unreal Engine 5.8)

Needs Visual Studio 2022 with the "Game development with C++" workload, Git LFS (`git lfs install` before cloning,
or `git lfs pull` after) and Unreal Engine 5.8. Double-click `NeonTorino/NeonTorino.uproject`; the first time Unreal
asks to build the `NeonTorino` module: answer yes (a few minutes), then it opens the SantaRita level.
Alt+P (or the ▶ button) to play: WASD to drive, mouse to look around, Esc to stop. **E** gets out of the car (when it
stands still); on foot WASD walks, Shift runs, Space jumps, **E** takes the nearest car, parked or stopped in the traffic.
The yellow beam is a parcel to pick up: drive into it and follow the yellow square on the map.

## How the level was built

For reference and to rebuild it by hand. Steps 4–6 are done by `scripts/build_level.py`: after `npm run unreal`,
open the project, Tools → **Execute Python Script…** → `unreal/scripts/build_level.py`. It can be run again
whenever the map data changes: it replaces the city actors, it does not duplicate them.

1. **Project.** Unreal Engine 5.8 → **Games** → **Vehicle** template → **C++**, target **Desktop**, quality
   **Maximum**, no Starter Content, location this `unreal/` folder, name `NeonTorino`.
2. **Python.** The "Python Editor Script Plugin" and "Editor Scripting Utilities" are enabled in `NeonTorino.uproject`.
3. **Level.** An empty World Partition level `Content/Maps/SantaRita` (one file per actor) with Directional Light
   (atmosphere sun), Sky Atmosphere, Sky Light (real-time capture), Exponential Height Fog and Volumetric Cloud.
   It is the editor and game default map (`Config/DefaultEngine.ini`).
4. **Import.** `unreal/import/santa_rita.glb` imported into `/Game/SantaRita` with the default options; one Static
   Mesh Actor per mesh at the origin (the glTF vertices are already in world space), in the outliner folder
   `SantaRita`. The city is about 2 km wide: press F on the selection to frame it.
5. **Collision.** Tools → **Execute Python Script…** → `unreal/scripts/setup_collision.py`. The Output Log says how
   many meshes were set. If it fails: select the meshes in the Content Browser → right click → Asset Actions →
   Bulk Edit via Property Matrix → Collision Complexity = "Use Complex Collision As Simple".
6. **The car.** World Settings → **GameMode Override** → `VehicleTemplate/Blueprints/BP_VehicleAdvGameMode`.
   **Player Start** at `0, 0, 100`.

## What is real and what is not

Real (OpenStreetMap, Arpa Piemonte): positions and shapes of roads, buildings, courtyards, parks, water, pitches,
building heights, landmark shapes. Invented: 3 m sidewalks along every road, the stadium stands as one 28 m block,
levels of the 94 buildings without data, the period and colour of the facades, the shapes of the Parco Rignon trees,
most street lamps (one every 26 m where OpenStreetMap has none), which windows are lit, when it rains. Flat roofs everywhere.

## Working with Git

- Unreal assets (`.uasset`, `.umap`) are binary: they go through **Git LFS** (`.gitattributes` at the repository
  root). Install it once with `git lfs install`. Two people cannot merge changes to the same asset: agree on who
  edits which level or asset.
- `Binaries/`, `Intermediate/`, `Saved/`, `DerivedDataCache/` are rebuilt by the editor and are not committed.
- Prefer things generated from data and scripts (text) over hand-placed assets: they merge, and they update when
  the map data improves.
