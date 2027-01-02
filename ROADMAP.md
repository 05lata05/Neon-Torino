# Neon Torino roadmap — code track

Two tracks run in parallel (`docs/TEAM.md`): **this file is the code track** (Unreal, C++, data, scripts); the art
track (Blender models and materials) is **[`ROADMAP-ART.md`](ROADMAP-ART.md)**. They meet at the sync points `⇄`,
through the asset contract `art/ASSETS.md`: the code works with placeholder boxes until the art arrives.

| Code milestone           | Waits for art?    | Sync point with the art track                                                       |
| ------------------------ | ----------------- | ----------------------------------------------------------------------------------- |
| U1 foundations           | no                | ⇄ A0: the art import script tested with the calibration asset                       |
| U2 believable Santa Rita | no (placeholders) | ⇄ A1 materials, ⇄ A2 street furniture, ⇄ A4 facade kit, ⇄ A5 Santuario, ⇄ A7 places |
| U3 driving and chases    | no (placeholders) | ⇄ A3 GTT tram 8000, ⇄ A6 cars                                                       |
| U4–U6                    | no                | ⇄ A5 landmarks, ⇄ A6 people                                                         |

Automatic work: ON

> Every night a Claude session does the first free box it can do in the cloud and, if the GitHub test is green,
> merges it into `main` by itself (rules in `docs/AUTOMATION.md`). It cannot run Unreal Engine, so it skips boxes
> marked `(local)`. Boxes marked `(needs review)` stay in a pull request that you approve; boxes marked `(manual)`
> are skipped. To stop it write `PAUSED` instead of `ON` above.

How to use it: each work session takes **the first free box** of the current milestone (a box with an open pull
request is taken), claims it with a draft pull request, works on a dedicated branch (`feature/<name>`), passes
`npm test` and ticks the box here. Details in `CONTRIBUTING.md`.
A finished milestone = a Windows build in the GitHub Releases, with something new to try.

Legend: `[x]` done · `[ ]` to do · `(~N sessions)` rough estimate · `(needs review)` changes how the game looks: the owner does the merge.
Who can do a box (roles in `CONTRIBUTING.md`): no marker = data and tools, any PC or the nightly session ·
`(local)` = needs Unreal Engine on a PC · `(osm)` = edits on openstreetmap.org · `(manual)` = the owner ·
`⇄ A…` = integrates a delivery of the art roadmap (`ROADMAP-ART.md`). Blender work is only in the art roadmap.

## Vision

**Neon Torino is a GTA-style crime open world set in the real Turin.** You drive a lot, escape the police, discover
the city's landmarks and build a small empire of businesses starting from Santa Rita. It is made with
**Unreal Engine 5** for PC (Windows); friends play the builds published in the GitHub Releases.

Pillars, in order of importance:

1. **Recognisable Turin**: every zone follows the realism standard (`docs/REALISM.md`), built from real data.
2. **Driving and chases**: the heart of the fun.
3. **Money and empire**: buying and growing businesses in the district.
4. **GTA-style crime**: police, gangs, weapons, with Turin irony. The story is light, tied to the businesses.
5. **Play with friends**: a Windows build at the end of every milestone.

How it is built: the city is **generated from data** (OpenStreetMap, Arpa Piemonte → `tools/` → `unreal/import/`),
never drawn by hand; game logic in **C++** (text: it merges in Git and Claude can write it), Blueprints only to wire
things up; special models (landmarks, trams, cars) made in **Blender** on the real footprints.

---

## U0 · Unreal prototype — done

- [x] Santa Rita exported to glTF for Unreal (`tools/export_gltf.mjs` → `unreal/import/santa_rita.glb`) and first-run guide in `unreal/README.md`
- [x] Opened in Unreal 5.8 with the Vehicle template and driven around Santa Rita (manual)
- [x] Decision: Unreal becomes the game, PC only, logic in C++; the browser game is frozen (manual)

## U1 · Unreal foundations — in progress

Goal: a C++ project in the repository that everyone can open, and a level rebuilt from data with one command.

- [x] C++ project `unreal/NeonTorino` from the Vehicle template (C++), committed with Git LFS; World Partition with "one file per actor" (local) (~1)
- [x] `npm test` also checks the exporter: `unreal/import/santa_rita.glb` is valid and up to date with `data/torino.json` (~1)
- [x] Editor script `unreal/scripts/build_level.py`: imports the city, sets collision, game mode and Player Start in one go (~1)
- [x] Try `build_level.py` in the editor and fix it (local) (~1)
- [x] Gameplay data export: road graph with lanes and one-ways, tram tracks and lines, tram and bus stops → `unreal/import/santa_rita_data.json` (~1)
- [x] Art import script `unreal/scripts/import_art.py`: imports `art/exports/**` into `/Game/Art/` with fixed settings (scale, axes, collision from `UCX_`, normal maps, material instances from a master PBR material); reports names that break `art/ASSETS.md` (~1)
- [ ] ⇄ A0: try it with `SM_Calibration_Arrow`, confirm the axes, fix the pipeline doc if needed (local) (~0.5)
- [x] Automated Unreal check to run before every Unreal pull request (`check_game.bat`): the level loads, everything that lives in the city is there, the car drives and brakes, the ground holds and the game keeps its pace in four streets (~1)
- [x] `package.bat`: makes the Windows build with one double click (~0.3)
- [ ] First Windows build in the GitHub Releases and a "how to play" page for friends (manual) (~1)

## U2 · Believable Santa Rita

Goal: anyone who knows Santa Rita recognises it. Everything according to `docs/REALISM.md`.

- [ ] OpenStreetMap check of Santa Rita: missing building levels and roof shapes, shops, trees, bus and tram stops; then a data refresh (osm) (~2)
- [x] Exporter: real roof shapes and heights from OSM (`roof:shape`, `roof:height`) where mapped, pitched roofs on small buildings (needs review) (~1)
- [x] Exporter: facade types by period and use (1950s–70s blocks, historic, industrial, churches) as separate materials, UVs per floor (needs review) (~1)
- [x] Procedural facade material in Unreal: windows per floor and bay for every facade type, from an editor Python script (local) (needs review) (~1)
- [ ] ⇄ A1: the art materials (`M_Plaster_*`, `M_Asphalt_*`, `M_RoofTiles_Coppi`…) applied to the exporter's material slots, world-scale UVs (local) (needs review) (~1)
- [x] Data export of the 666 real trees, GTT stops, street lamps, bins and benches with their positions (~1)
- [x] Place them in Unreal from that export, in C++ (`City/CityProps`): trees, lamps, benches, bins, bus stops and tram shelters as placeholder shapes (~1)
- [ ] Try the street props in Unreal and fix them (local) (~1)
- [x] Mesh slots in `CityProps` for every prop of `art/ASSETS.md` (lamp, bench, bin, stop pole, shelter, tree species by OSM `genus`), placeholders when empty (~1)
- [ ] ⇄ A2: the art street furniture in the slots (local) (needs review) (~0.5)
- [x] Day and night, rain and the Turin haze with Lumen; street lights on at night (`City/CityWeather`) (local) (needs review) (~1)
- Landmark footprints for the art track: the Santuario's and the stadium's OSM outlines exported as `.obj` to `art/refs/<Landmark>/` (~0.5), in steps:
  - [x] Exporter `tools/landmark_refs.mjs` (run by `npm run unreal`) and its check in `tests/exporter.mjs` (~0.5)
  - [x] Run `npm run unreal` on a PC and commit the two `.obj` files in `art/refs/` (Git LFS uploads are blocked from the nightly session) (manual) (~0.1)
- Facade kit assembly: the pieces of `art/ASSETS.md` placed along the real footprints, floor by floor, shop fronts where there are shops, signs on the sign band (~2), in steps:
  - [x] Facade layout export: every outer wall of the 1950s–70s blocks split into floors and bays, with the kit piece of each slot (window, French window with balcony, shop front where a mapped shop is, entrance, blank party walls), in `unreal/import/santa_rita_facades.json` (~1)
  - [x] Facade kit assembly in C++ (`City/FacadeKit`): reads that file and places the pieces from mesh slots (placeholder boxes when empty), the shop signs on the shop fronts' sign band (~1)
  - [ ] Try the facade kit assembly in Unreal and fix it (local) (needs review) (~1)
- [ ] ⇄ A4: the art facade kit in the assembly (local) (needs review) (~0.5)
- [ ] ⇄ A5: the Santuario and its square placed in Unreal (local) (needs review) (~1)
- ⇄ A7: the places of Santa Rita, one by one (piazza Santa Rita, Parco Rignon, Circolo della Stampa Sporting, Giardino Tina Anselmi, via San Marino 11, Romo, then the other landmarks), in steps:
  - [ ] Outlines of the A7 places from OpenStreetMap as `.obj` in `art/refs/<Place>/`, as for the Santuario (`tools/landmark_refs.mjs`); Giardino Tina Anselmi and the grounds of the Circolo are not in `data/torino.json` as places yet (local) (~1)
  - [ ] Each delivered model placed in the level instead of its generated volume (`art/placements.json`) (local) (needs review) (~0.3 each)
  - [x] ⇄ Piazza d'Armi: after the art track's study of the park, its trees, paths and lawns checked against OpenStreetMap and placed in the level (local) (needs review) (~1)
  - [x] ⇄ Madonna delle Rose: check that the church is inside the exported map (`data/torino.json`), extend the map if not, then place the model (local) (needs review) (~0.5)
- [x] Data export for real signs of mapped Santa Rita shops and venues
- [x] Real shop and venue signs in C++: a board with the real name on the facade facing the nearest street, colour by category (~1)
- [x] Street scene from OpenStreetMap: parked cars on the sides where one can park, zebra crossings, blue lines, traffic lights, toret, containers, railings → `unreal/import/santa_rita_scatter.json` (`tools/street_scene.py`) (~1)
- [x] Trees by species: known streets from a study of Santa Rita, the others with the shares of the city's census (`tools/street_scene.py`, `City/CityProps`) (~0.5)
- [x] Street scene in C++ (`City/StreetScene`): reads that file and draws the models of `art/ASSETS.md` (~0.5)
- [ ] Check the signs in Unreal (right wall, readable from the street) and fix them (local) (needs review) (~1)

## U3 · Driving and chases

Goal: driving around Santa Rita must be fun on its own. Numbers from the browser game's `src/config.js` as a start.

- [x] Streets wide enough to drive (first of all): one-lane streets were 4.8 m wide with cars parked on both sides, often less than 2.5 m free, and a car did not pass. Carriageway of at least 7.5 m for classes R and T in the four places with the width rule (`tools/export_gltf.mjs`, `tools/street_scene.py`, `Transit/CityTraffic`, `City/CityProps`), city and street scene exported again, a test on the free width (~0.5)
- [ ] Drive the wider streets in Unreal: one-way side streets with cars on both sides, diagonal parking (local) (needs review) (~0.1)
- Driving physics (Chaos Vehicles; today the car is the one of Unreal's template), in steps:
  - [x] The player's car (needs review): engine, grip, brakes with ABS, handbrake that lets the tail go, steering that softens with speed (`Player/CarHandling`, numbers in `Config/DefaultGame.ini`); measured on a flat track: 0-100 km/h in 6.4 s, 38 m to stop from 100, 41 m in the wet (~1.5)
  - [x] Surfaces, first part (needs review): grip of asphalt, grass and wet road, grass slows down, spray sound in the wet (~0.5)
  - [x] Surfaces, second part (needs review): wheels slide and knock on the tram rails, more in the wet (~0.3)
  - [ ] Surfaces, third part: kerbs one can climb slowly; porphyry setts when the map reaches the centre (OpenStreetMap has none in Santa Rita) (local) (~0.3)
  - [x] Sound (needs review): engine, tyres, bumps, rain, city, birds, trams, siren, bells of the Santuario, steps and the two radios, all computed in `City/CitySound.h`, nothing recorded; R changes radio, V sound off (~1.5)
  - [x] Collisions (needs review): parked cars, bins, benches, railings, containers and street lamps move or fall when hit, each with its weight (`City/StreetPhysics`) (~1.5)
  - [x] Camera and feel, first part: the view widens with speed, black marks of the tyres (~0.5)
  - [x] Tyre smoke (~0.2)
  - [x] Controller vibration: crashes, landings, driving on grass (needs review with a controller in hand) (~0.1)
  - [ ] Camera and feel, second part: bumps (local) (~0.2)
- [x] The four models there are (hatchback, city car, SUV, police) each with its engine and grip (`UCarHandling::Be`) (~0.3)
- [x] Van and taxi to drive, city buses in the traffic that halt at the real stops (needs review) (~1.5)
- [x] Buses on the real GTT lines (`tools/bus_lines.py`), with number and terminus, that open their doors at their stops (needs review) (~1)
- [x] A sports car of its own (needs review): `SM_Car_Sport`, with its inside, in the traffic, the races and parked (~0.7)
- [x] ⇄ An inside for the city bus (needs review): open doorways, seats, leaves of the doors as meshes, passengers, lamps at night (~0.7)
- [x] Ride the bus: E at the open doors, 2 euros, the next stop on the screen, E again to get off (`Transit/CityTraffic`, `Player/OnFootPlayer`) (needs review) (~0.5)
- [x] ⇄ Ride the trams 4 and 10 in the same way, in the inside made in Blender, from one module to the other (`Transit/GttTram`) (needs review) (~0.7)
- [x] Traffic: a simpler traffic of our own on `santa_rita_data.json` rather than City Sample's MassTraffic (it needs lanes drawn by hand or a ZoneGraph, and gigabytes of assets); written from scratch (~1)
- [x] Speed limits (`maxspeed`) from OpenStreetMap in the gameplay data export (~1)
- Traffic on the real road graph, with traffic lights at junctions (~2), in steps:
  - [x] C++ (`Transit/CityTraffic`): cars around the player, lanes, junctions, light phases, crashes (~1.5)
  - [x] The lamps of the traffic lights follow the phases (~0.2)
  - [ ] Try it in Unreal and fix it (local) (~0.5)
- Pedestrians on the sidewalks (~1.5), in steps:
  - [x] C++ (`City/CityPeople`): passers-by around the player on the free strip of the sidewalks, they fall when hit (~1)
  - [x] Walking and running with knees and elbows, eight looks in eight colours of clothes (`City/WalkingBody`), two-handed poses with the weapons (needs review) (~0.5)
  - [ ] Try them in Unreal and fix them (local) (~0.5)
- Police and wanted level, chases, helicopter: port the browser game's rules (`src/entities/police.js`, `POLICE` in `src/config.js`) to C++ (~2), in steps:
  - [x] Wanted level, police cars by the shortest way, arrest and fine (`Transit/CityTraffic`) (~1)
  - [x] Try it in Unreal and fix it; sirens, blue lights, helicopter with searchlight from four stars (`Transit/PoliceHelicopter`) (~1)
- [x] Mesh slots in `GttTram` (one per module, door leaves that open at stops), boxes when empty (~1)
- [ ] ⇄ A3: the art tram 8000 in the slots (local) (needs review) (~0.5)
- [x] GTT trams 4 and 10 on the real tracks in C++: rails drawn from `santa_rita_data.json`, Hitachi series 8000 shape (5 modules, 28 m, doors on the right, yellow and blue), stops, braking for obstacles (rules from the browser game's `src/entities/trams.js`) (~1)
- [ ] Try the trams in Unreal and fix them, mesh slots and doors included (local) (~1)
- [x] Menu at the start and with Esc or F1 (needs review): sound, radio, graphics quality, full screen, language, keys and jobs explained, quit (`Player/GameMenu`) (~0.5)
- [x] Every model of car drives its own way (needs review): weight, engine, top speed, driven wheels, grip, brakes and steering in `DefaultGame.ini` (`Player/CarSpecs`), seven more cars in traffic, parking places and races (~1.5)
- [ ] Import the new cars and trees and drive them in the city (local) (~0.5)
- [x] Damage of the player's car (needs review): crashes take power from the engine, which smokes (`Player/CarHandling`, `Player/CarSmoke`) (~0.7)
- [x] A mechanic (green light) mends a damaged car for money; long slides are paid (needs review) (~0.7)
- [x] Dents and broken glass (`Player/CarDents`): the metal goes in where the blow lands, on the player's car and on those of the traffic; bonnets fold, panes and lamps crack, the mechanic mends them (needs review) (~0.7)
- [x] Jumps rewarded (`Player/StuntRamps`): eight ramps on lawns (invented), every jump paid by its length, the first good one from each ramp 250 euros more, kept between games (needs review) (~0.3)

## U4 · Game, money and empire

Goal: a reason to drive around and a district to conquer.

- HUD, minimap, money; text in Italian and English (~2), in steps:
  - [x] C++ (`Player/StreetHud`): map around the player with streets and tram tracks, street name, keys (~0.5)
  - [x] Money, delivery and time on the HUD (~0.3)
  - [ ] Try it in Unreal; text moved to Unreal localisation (local) (~1)
- Missions from the browser game: delivery, race, taxi, heist (~2), in steps:
  - [x] Deliveries in C++ (`Player/DeliverySystem`): marker, time limit, reward, money saved between games (~0.5)
  - [x] Taxi fares and street races against the clock (needs review): the way by road drawn on the map (`City/RoadRoute`), eight gates and three medals, fares that drop when the ride is rough (~1)
  - [x] Three other cars in the races (`Player/RaceRivals`) (needs review) (~0.7)
  - [x] Heist: three guarded crates, the police angrier at each, a hideout (invented) (needs review) (~1)
- [x] Businesses to buy (invented), earning while you play, saved (`Player/PropertySystem`) (needs review) (~1)
- [x] Garage for the cars you take: six places, kept between games (`Player/CarGarage`) (needs review) (~1)
- [x] Things to do inside the places, with F on a sea-green ring (`Player/CityActivities`): kebab, candle, penalties, free throws, swimming, diving, reading, sauna; also in the three pools (Aquatica, Torino Nuoto, gym of Sebastopoli); records kept between games (needs review) (~1)

## U5 · GTA-style crime

- Player health and armour, getting out of the car, on foot (~2), in steps:
  - [x] C++ (`Player/OnFootPlayer`, `Player/CarSkin`): E gets out, walk, run, jump, E takes any parked or slow car, which keeps its model and colour (~1)
  - [ ] Try it in Unreal and fix it (local) (~0.5)
  - [x] Health on foot (`Player/OnFootPlayer`): blows from cars and long falls hurt, a kebab and time heal, who faints wakes up in front of the Santuario with a bill (invented) (needs review) (~0.5)
  - [x] Armour: a vest from the gun shop takes four fifths of every shot (`Player/OnFootPlayer`)
- [x] Punches, weapons, gun shop (`Player/Weaponry`, `art/tools/build_weapons.py`): fists, bat, pistol, shotgun; people run away, cars stop, the police shoot back from three stars; no weapons indoors or in the real places (needs review) (~2)
- Hospital and police station, rival gangs and racket (local) (~2), in steps:
  - [x] Emergency room of the Mauriziano, police stations San Secondo and Mirafiori (`tools/shop_interiors.mjs`, `data/santa_rita_services.json`):
        one wakes up in the ward, is taken to the station after an arrest, can be seen to or settle with the police there (~1)
  - [x] Rival gang and racket on the invented businesses (`Player/Racket`): pay, fight or lose the till (~1)

## U6 · Iconic Turin

Goal: the map grows along the boulevards. **Every zone passes the `docs/REALISM.md` checklist.**

How it grows, with the boxes of the foundations and the recipe of a zone: **[`docs/EXPANSION.md`](docs/EXPANSION.md)**. A new zone starts only
when the owner says so.

- [x] Foundations of the expansion in their lean form (raw data saved, stable names, import of the changes only, one reader of the data); what is left is in the
      boxes F0–F8 of `docs/EXPANSION.md` and waits for the second zone
- [x] Santa Rita up to its real borders: corso Rosselli, via Nizza, via Passo Buole, corso Giambone (`tools/zone_strips.py`)
- [x] Clothes of the season on the realistic people: coats, scarves and hats in the cold, short sleeves in the heat

- [ ] Larger map in the exporter, loaded in pieces with World Partition (~1), in steps:
  - [x] Towards the east to via Tunisi, via Giordano Bruno and the railway: 480 m more, 362 buildings (`CLIP` in `tools/build_map.py`)
  - [ ] Loaded in pieces: F3 and F5 of `docs/EXPANSION.md` (manual)
- [ ] Borgo Filadelfia and Stadio Filadelfia (needs review) (~1–2), in steps:
  - [x] Stadio Filadelfia, outside and inside (`art/tools/build_filadelfia.py`)
  - [x] The former wholesale market and the red footbridge of 2006 (`art/tools/build_mercati_generali.py`, `art/tools/build_arco_olimpico.py`):
        the map reaches via Nizza and the whole Lingotto (2,964 buildings)
- [x] Lingotto, with the track on the roof of the former factory (needs review) (~2): `art/tools/build_lingotto.py`, up by either spiral ramp,
      timed lap with three prizes (`Player/RoofTrack`)
- [x] Shops one can enter (`tools/shop_interiors.mjs`, `art/tools/build_shop_kit.py`, `City/ShopInteriors`): a room with furniture of its
      kind, a shopkeeper and something to buy behind 407 real shop fronts, 29 of the 31 supermarkets among them
  - [x] Shops with their own opening hours (shutters down when closed), customers at the tables (~1)
  - [x] Goods taken from the shelves and paid at the till; shoppers in the aisles (~1)
- [x] The diary of the city (author's wish, 27 December 2026): the next big piece of work, before the map grows (~3), in steps:
  - [x] A calendar of one year: seasons, weather of each day from the averages of Caselle (climatestotravel.com), holidays; everything that happens is a
        function of date, hour and person, so each day differs, the year repeats and nothing has to be saved (~1)
  - [x] People with a role and a typical day: to work, to school, by bicycle, with the dog, with a pram, running, eating at a bar; only those
        near the player are simulated, the diary tells where the others are (~1)
  - [x] Events: Sunday matches at the stadium, the market of Santa Rita set up in the morning, football and runners in piazza d'Armi, fireworks at New Year and Saint John (`City/Fireworks`) (~1)
  - [x] Characters (shy, chatty, quarrelsome, kind…) and talking to people: greet, ask the way, joke, provoke; the answer depends on
        character, role, hour and on what the player did before (~1)
- The diary, next steps (~2):
  - [x] The same faces met again: sixteen neighbours with a name, a trade, a block and hours of their own, who get to know the player (`City/Neighbours`)
  - [x] Queues at the tills: customers look at the shelves, queue, pay and go out; the player waits for their turn
  - [x] Everybody has their place in school and in the offices (`City/RoomPeople`): pupils, teachers, readers, clerks, at their hours and days
  - [x] Everybody keeps their place in the day at home too (needs review): balconies and front doors (`City/HomePeople`)
  - [x] Children of their own models in nurseries, primary and middle schools (needs review)
- A city that looks alive: the author's list (2 January 2027), in this order (~6):
  - [x] 1. People who use the places (needs review): they cross at the real zebras, with the lights or when the cars stop, go into the shops and come
        out with their shopping, wait for trams and buses, get on and off (`City/CityPeople`, `crossings` of `tools/street_scene.py`)
  - [x] 2. People who stand together (needs review): friends who chat, the old on the benches, tables outside the bars, parents and pupils at the
        school gates (`City/CityGroups`, `groups` and `tables` of `tools/street_scene.py`)
    - [ ] Who smokes in front of their own front door (~0.1)
  - [ ] 3. Lived-in streets: patches and stains on the asphalt, dry leaves, posters, writings on the walls, the overhead wires of the tram, coloured
        awnings, washing hung out (~1)
  - [ ] 4. The ground between the blocks, large and grey from above: courtyards with garages, flower beds, low walls, hedges, fences (~1.5)
  - [ ] 5. Less orderly traffic: vans unloading in double file, cars that park and leave, horns, now and then an ambulance, the waste lorry at dawn (~1)
  - [ ] 6. Small life and sounds: pigeons that fly off as one walks by, dogs in the park, bells, voices from the bars, television from the windows (~0.3)
  - [ ] 7. Windows lit by who is at home, household by household (per-instance data in `City/FacadeKit`, `weather_materials.py`) (~0.5)
- [ ] People who look real (author's wish, 2 January 2027): bodies, faces and clothes of better models with a skeleton and recorded movements,
      in place of the jointed meshes of `City/WalkingBody`; licence checked first, frame rate measured with the whole street full (~2), in steps:
  - [x] Trial: a man, a woman and a boy from Microsoft Rocketbox (MIT) on the movements of the game (`City/PersonMesh`, `nt.RealPeople`)
  - [x] 22 adults and 4 children on all the looks, the player included; other colours for the children; straps of the backpack on the chest
  - [ ] More old people, coats for the winter and the school smocks (not in Rocketbox; MakeHuman has CC0 ones)
- [ ] Wanted by the author (27 December 2026), before the boxes below: grow the map towards the centre, roughly along trams 4 and 10; on
      one side as far as the Po, on the other as far as Comala and piazza Bernini. First step: the new borders of the map, loaded in pieces (~3)
- [ ] Porta Nuova and the centre up to piazza Castello and the Mole (needs review) (~3)
- [ ] The Po and the Murazzi, with the bridges (needs review) (~2)
- [ ] Superga and the hill, with real terrain from Regione Piemonte (needs review) (~2)

---

## Browser game (frozen)

The first version, in Three.js, still playable from its link and still tested by `npm test`. It is the reference
for the rules and numbers to port to Unreal (`src/config.js`, `src/gameplay/`). No new work on it.

- [x] M0 · Project base: Santa Rita from OpenStreetMap; driving, traffic, pedestrians, police with helicopter, 4 mission types, garage, radio, weather, day and night; the real landmarks; the map generator and the GitHub repository
- [x] M1 · Foundations: modules, simulated-play test, GitHub Actions, state ownership, balance in `src/config.js`, performance limits, English code with Italian and English game text
- [x] M2 (part): real building heights from Arpa Piemonte; realistic sky and horizon haze

## Ideas on hold (not yet in a milestone)

- Radio with hosts and neighbourhood news
- Sunday matches at the stadium, with crowds and traffic
- Neighbourhood market in piazza Santa Rita with animated stalls
- Drivable GTT trams
- Online play with friends (Unreal multiplayer)
- Packaged builds: add `/Game/Art` to "Additional Asset Directories to Cook", since `CityProps` finds the art models by name at run time
