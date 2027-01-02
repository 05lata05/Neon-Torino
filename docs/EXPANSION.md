# Expanding the map: method and roadmap

How Neon Torino grows from Santa Rita to the rest of Turin. Written to be carried out by a Claude session with no other
context than this file, `CLAUDE.md` and the files a box names. It has two parts:

- **Part A, the foundations (F0–F8)**: done once, before any new zone. They make the city incremental.
- **Part B, the zone recipe (Z0–Z7)**: the same steps for every zone, with measurable gates.

**Status: the owner gave the go for the foundations and for the missing strips of Santa Rita (2 January 2027). No new zone starts without an explicit go.** The boxes live in this file, and not in
`ROADMAP.md`, so that the nightly session does not pick them up by itself. One go covers what the owner names (a box, a
phase, a whole zone), and no more.

## 1. The goal

1. A new zone reaches the realism of Santa Rita by method, not by luck.
2. What exists is never rebuilt, moved or changed by an expansion.
3. Every detail can be improved later (a Blender model, a corrected height, a better facade) by changing one source,
   and only what depends on it is built again.
4. Work, tokens and machine time depend on **what changed**, not on the size of the city.

## 2. What was measured (2 January 2027)

Taken on a temporary copy of the repository. They are the reason for the foundations.

| Measured                                                  | Result                                                                                                                                                 | Consequence                       |
| --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------- |
| Size today                                                | 7.3 km², 2,965 buildings, 742 meshes, 93,417 street objects, 188 placed models                                                                         | the baseline for the targets      |
| One small building without levels added first in the list | 50 of 742 meshes change, 132 of 1,896 facade layouts change                                                                                            | F2                                |
| One street with parking added first in the list           | 25,126 of 25,135 parked cars change                                                                                                                    | F2                                |
| Map rebuilt from the OSM tiles of 1 January               | same 2,965 outlines, **other order**; roads and areas differ from `data/torino.json`                                                                   | F1, F2                            |
| Raw data                                                  | the OSM tiles are only in `.claude/worktrees/facades/.osm-cache` (ignored by Git, 57 MB, 6 MB compressed); the Arpa heights file is nowhere on this PC | F0                                |
| Rebuilding without the Arpa file                          | 1,227 buildings without levels instead of 174, and only a warning                                                                                      | F0                                |
| `npm run map` on Windows                                  | writes accented names in cp1252 instead of UTF-8 (`open()` without an encoding)                                                                        | F0                                |
| `tools/export_gltf.mjs`, whole city                       | about 4 s                                                                                                                                              | not a problem: do not optimise it |
| `tools/street_scene.py --layout`, whole city              | about 75 s, 72% of it in two lines, the search of the walking strips                                                                                   | F4                                |
| `tests/test_street_scene.py`                              | about 80 s; every other Python test 5 s or less                                                                                                        | F4                                |
| `santa_rita_data.json` in the game                        | read and parsed again by each of more than ten actors                                                                                                  | F5                                |
| Facades, shops, props, street scene in the game           | created for the whole city at the start                                                                                                                | F5                                |
| Import in Unreal                                          | one SHA-1 for the whole `.glb`: any change imports all the meshes again                                                                                | F3                                |
| Saved businesses                                          | saved by their number in a C++ array                                                                                                                   | F6                                |

Never measured: memory, loading time and frame rate in Unreal against the size of the map. F5 begins by measuring them.

## 3. Decisions

Settled, so that no session has to weigh them again. Changing one needs the owner.

1. **One city, one level, one origin.** `ORIGIN` and `K` of `tools/build_map.py` and the export's origin (map metres
   1468, 1174) are constants for ever. The level keeps the name `SantaRita`: the C++ looks for it and its actors are saved
   under it. No level per district: trams, traffic and chases cross the borders.
2. **The cell is the unit of the computer.** The 250 m grid the exporter already uses, counted from the origin. Cells are
   what gets built, cached, imported and loaded.
3. **The zone is the unit of work, and its borders are streets.** A zone is the blocks inside a ring of real streets, never a rectangle: no
   block and no building is cut. A thing belongs to the zone that holds its centre; the street of a border, both its sides' kerbs
   included, belongs to the zone made first; a river on a border is made whole by the first zone that reaches it. Cells do not follow
   zones: a cell on a border holds things of two zones, and is simply built again when the second one arrives.
4. **Nothing of a finished zone changes** when a neighbour arrives: its border cells only gain things. Today's map was cut by a
   rectangle (dashed in the picture of section 8), not by streets: the strips that Santa Rita lacks up to its real borders are filled in F8,
   and what is already built beyond them stays and counts for the neighbour.
5. **Everything has a stable name.** Buildings, roads, trees and shops by OSM id (`w123`, `r45`, `n678`), invented things by
   the id of what they belong to plus a number. Never by position in a list.
6. **Four layers, from the most general to the most particular.** Each one wins over the one before, and none is ever
   written into another:

   | Layer         | What                                           | Where                                           | Who writes it         |
   | ------------- | ---------------------------------------------- | ----------------------------------------------- | --------------------- |
   | 1 Raw         | OSM and Arpa as downloaded, dated              | `data/raw/<zone>/` (compressed, Git LFS)        | download scripts      |
   | 2 Style       | how a zone looks where data is silent          | `data/styles/<style>.json`                      | session, from sources |
   | 3 Corrections | one fact about one real thing                  | `data/zones/<zone>/corrections.json`, by OSM id | session or owner      |
   | 4 Models      | a Blender model in place of generated geometry | `art/placements/<zone>.json`                    | art track             |

   What is generated from them is never edited.

7. **`data/torino.json` stays as it is**, for the frozen browser game. It is also the source from which Santa Rita enters the
   new format. Santa Rita is not rebuilt from newer OSM data.
8. **Code knows no place.** No street name, coordinate or zone name in the tools or in the C++ of a system: they go in data.
   Adding a zone must not need a new line of code, except for a feature no zone had before.

### Files of a zone

```
data/zones/plan.json                 borders of all the zones, as names of streets
data/zones/borders.json              their outlines, generated
data/zones/<zone>/zone.json          style, sources with date and SHA-1, state (Z0-Z7)
data/zones/<zone>/corrections.json   facts that win over the data, each with its source
data/zones/<zone>/gameplay.json      places of the game: businesses, missions, events
data/raw/<zone>/                     osm.xml.gz, arpa.json.gz
art/placements/<zone>.json           models and where they stand
docs/zones/<zone>.md                 one page: state, sources, what is invented, what is left
```

Generated, in `unreal/import/`: `city/network.json` (roads, trams and bus lines of the whole city: traffic needs it
in one piece and it is small), `cells/<x>_<y>.glb` and `cells/<x>_<y>.json`, `manifest.json` (cell → hash of its inputs and outputs).

## 4. Rules of efficiency

For the code:

1. **Build only what changed.** Each step declares its inputs; same hash, same result, skipped.
2. **No loop over the whole city inside another.** Ask a grid for what is near. One shared module per language for grid,
   polygons and decoding, not a copy in each tool.
3. **Parse once.** Raw data is read by one step; the others read its result.
4. **Measure, then optimise.** Only what the time report shows, never by taste (the exporter takes 4 s: leave it).
5. **Randomness by name**: `random(id, purpose)`, never one sequence shared by many things.
6. **In the game, near things only.** No `Tick` over all the things of the city; create and remove by cell, a few per frame.

For the session (tokens):

1. One box per session. Read the box, this file's rules and the files it names; not the whole repository.
2. **Never read generated files** (`.glb`, `.json` in `unreal/import/`, raw data). Ask a script for a number or ten rows.
3. `zone.py report` (F7) prints at most 60 lines: it is the only picture of a zone's state to read.
4. Look at pictures in **contact sheets** (many places in one image), not one at a time; whole views first, details only
   where something looks wrong.
5. Repeat with data, not with code: ten similar buildings are ten lines of a table.
6. **Two failed attempts at the same thing: stop**, write what was tried in the zone's page, go on with the next item.
7. Run only the tests of the cells touched while working, all of them once before delivering.
8. Research once: sources and links go in the zone's page, so no later session searches again.

## 5. Part A · Foundations

In order. Each box ends with its **proof**; without it the box is not done. Size: S small, M medium, L to be split in steps.

### F0 · Save the data (S) — first and urgent

- [x] The OSM tiles of 1 January 2027 and the Arpa heights are in `data/raw/santa_rita/` (6 MB, compressed without a date inside: same data, same file).
- [x] `tools/build_map.py` writes UTF-8 always and stops when the heights are missing; `tools/fetch_heights.py` takes any box.
- [ ] Fix the download grid to the world, not to the corner of the map: today moving the south or west edge changes the
      name of every tile and downloads everything again. (Needed by the first new zone, not before.)

**Proof:** on a fresh clone, without network, the map can be built; its names are valid UTF-8.

### F1 · Freeze Santa Rita (M)

- [x] The origin is a constant, in `data/zones/santa_rita/zone.json`.
- [x] `data/zones/santa_rita/ids.json`: the OSM id of every road, building and area of `data/torino.json`. Built again from the raw data, all match.
- [x] `corrections.json`: the levels that were drawn by chance for 141 buildings, by OSM id.
- [x] No file of golden hashes: **the committed export is the reference**. `python tools/city_diff.py` says block by block what changed since the
      last commit, and must say "nothing changed" when a change should not touch the city.

**Proof:** the export has the same hashes as before. From here on **every** box runs this comparison, and a difference
must be wanted and explained in the commit.

### F2 · Stable randomness (S)

- [x] `randomOf(name)` of `tools/city_data.mjs` in the exporter and the shops; in `street_scene.py` a `random.Random(name)` for each side of a street
      and each car park; in `CityProps` the OSM id of the tree. The two languages need not agree: nothing is drawn in both.
- [x] New things always go **last** in the lists (`loadCity`), so numbers in the files stay valid. References by id instead of by number: not needed any more.

Parked cars and some furniture will change **once**: accepted, then the golden hashes are written again.

**Proof:** 280 stretches of street and 178 buildings added round Santa Rita (F8): 636 of 742 meshes are the same, byte by byte, the other 106 are on the
border; of all the things standing in the streets 59 change, 58 of them within 60 m of the old border.

### F3 · Zones, cells and the incremental build (L)

Made smaller than planned (2 January 2027): the exporter takes 4 s for the whole city, so only the **import** had to follow what changed.

- [x] `unreal/scripts/build_level.py`: a hash per mesh instead of one for the whole `.glb`; it gives Unreal a `.glb` with only the meshes that are new
      or changed. One file of the city stays, no cells on disk, no manifest.
- [x] Meshes that were imported before keep their old tag (`unreal/import/legacy_hashes.json`), so nothing was written again for the change.
- [ ] The ground divided by cells, and `art/placements.json` by zone: when a second zone needs them.

**Proof:** second build in a row: nothing imported. One height corrected: only the meshes of its block are imported, and `git status` shows only their files.

### F4 · Fast street scene (S)

- [x] The search of the walking strips: stops at the first strip that cannot be beaten, and the roads near a street are looked for once.
- [x] Roads, buildings and things looked up in small cells: 9 s for the whole city instead of 50, so no parallel processes and no shorter test.

**Proof:** same output as before, byte by byte (done).

### F5 · Load only what is near (L) (local)

- [ ] **Measure first**: loading time, memory, frame rate at five fixed places, day and night, with a script; saved in `docs/PERFORMANCE.md`.
- [x] One reader of the city data for the whole game: each file is read once and shared by all the actors, then let go after 20 s (`City/CityData`).
- [ ] `UCityCells`: says which cells are near; facades, shops, props and street scene create and remove their instances by
      cell, a few milliseconds per frame, reading in the background.
- [ ] Far cells: the HLOD layers the level already has, so the skyline stays.
- [x] Cars and passers-by are chosen among the streets near the player, not among all those of the map; police routes with a heap.
- [ ] Trams, buses and traffic keep the whole network in memory but only draw near the player, as today's people do.
- [ ] `GroundHeight(east, south)`, which returns 0 for now: new code asks it instead of assuming a flat city. It opens the way to the Po and the hill.

**Proof:** same places, same pictures; no pause longer than 50 ms when crossing the whole map at full speed; memory no
higher than before. Then a stress test: the cells of Santa Rita copied beside it until the map is four times larger; memory and
frame rate near the player must stay almost the same. If they do not, **no new zone starts**.

### F6 · Places of the game in data (M)

- [x] The businesses, the garage, the armoury, the ramps and the places without weapons are in `data/zones/santa_rita/gameplay.json`: a new zone adds its own rows, no C++.
- [x] Saved businesses by name (`santa_rita.portici_cinema`) instead of number; old saves are still read.
- [ ] Activities, missions, neighbours and events: each moves the same way when the second zone needs its own.
- [ ] Streets and species of `STREET_TREES` in `street_scene.py` moved to the zone's corrections.
- [ ] A test that fails if a tool or a system contains the name of a zone or a coordinate. Done for zone names in the C++ (`tests/test_game_code.py`); left: coordinates, and the tools.

**Proof:** a saved game of today opens with the same money, businesses and records.

### F7 · Styles and report (M)

- [ ] `data/styles/santa_rita_1960.json`: everything the tools now assume. Facade types with their shares and rules (levels,
      use, roof, period), colours, width of the bays, heights of the floors, bases, roofs, sidewalks and kerbs, paving, lamps, trees, parked cars.
      A style can start from another and change only what differs.
- [ ] `zone.py report`: the table of section 7 with the numbers of Santa Rita, the twenty buildings that matter most, problems found.
- [ ] `zone.py shots`: the same views for every zone (crossings, main streets, squares, from above), in contact sheets.

**Proof:** Santa Rita built from its style matches the golden hashes; the report on it is the baseline.

### F8 · Trial of the recipe (M) (needs review)

- [x] First the missing strips of Santa Rita, up to via Nizza, corso Rosselli, via Passo Buole and corso Giambone: 178 buildings, 81 shops
      (`tools/zone_strips.py`). Streets end 30 m past the border.
- [ ] Then the pilot, zone 1, Crocetta (1.3 km², partly built already): flat, similar in density, on the way to the centre.
- [ ] Part B from beginning to end. Time, tokens and attempts of each step noted in its page.
- [ ] Recipe, targets and styles corrected with what was learnt. Only then do other zones start.

## 6. Part B · The recipe of a zone

One branch per zone (`feature/zone-<name>`), one session per step. The step reached is in `zone.json`, so any session can
go on from there. **A step starts only when the gate of the one before is passed.**

Realism grows by levels, and a zone can be released from level 2 on:

| Level          | What one sees                                                         | Steps |
| -------------- | --------------------------------------------------------------------- | ----- |
| 1 Real         | true streets, outlines, heights; one can drive and walk               | Z0–Z2 |
| 2 Believable   | right facades, trees, shops, traffic, people                          | Z3–Z4 |
| 3 Recognisable | the landmarks and the blocks around them: **the level of Santa Rita** | Z5–Z6 |
| 4 Faithful     | more real buildings, interiors, details, with no end                  | Z7    |

### Z0 · Card

- [ ] Confirm the borders: real streets, better if avenues, 1–2 km², touching the existing map, with at least one through road and, if possible, a tram line.
- [ ] `docs/zones/<zone>.md` with: what makes the place recognisable, at most ten landmarks in order of importance, periods of its
      buildings with sources, paving, typical trees, what is not flat, what the recipe cannot do yet.

**Gate:** the owner approves borders and landmarks. It is the only mandatory question until Z5.

### Z1 · Data

- [ ] Download OSM and Arpa once, save them in `data/raw/<zone>/` with their date.
- [ ] Build; read the report. Fill the gaps in this order: OSM tags, Arpa, corrections with a source, style.
- [ ] Missing things that are worth mapping in OpenStreetMap: a list for a person `(osm)`. Sessions do not edit OSM.

**Gate:** real heights at least 90% (Santa Rita 94%); no overlapping buildings; the older zones identical, border cells only added to.

### Z2 · Streets

- [ ] Streets joined with the neighbours: same width and name across the border, no dead ends made by the edge.
- [ ] Tram and bus lines continue on their real path, with their stops.
- [ ] Automatic check: from any street one can reach any other one by car, and every sidewalk on foot.
- [ ] `(local)` Import, then a scripted drive along every street: no holes, steps, falls or blocked cars.

**Gate:** the checks pass; the drive ends. **Level 1.**

### Z3 · Look

- [ ] Choose a style, or make one that starts from the nearest. Ten sample streets spread over the zone, seen in reference
      pictures (rules in `docs/REALISM.md`): write down shares and colours, not impressions.
- [ ] Parts that are missing (arcades, mezzanines, stone bases, cornices) become **one box for the art track each**, in the
      catalogue `art/tools/facade_parts.py`, with a placeholder until they arrive.
- [ ] Contact sheet next to the references; at most three rounds of corrections to the style.

**Gate:** in the sheet of the ten streets none could be taken for another district. The owner looks at one sheet.

### Z4 · Life

- [ ] Trees, lamps, stops, benches, parked cars, signs, shops to enter: generated, nothing by hand.
- [ ] People, traffic, schools and markets from data and `gameplay.json`. Rules on real shops in `docs/REALISM.md`.
- [ ] Sounds and weather work with no change; if not, it is a fault of the foundations: fix it there.

**Gate:** targets of section 7 reached; frame rate and memory within the limits of F5. **Level 2: the zone can go into `main`.**

### Z5 · Landmarks

- [ ] For each one of the card, most important first: references, measurements, model, pictures from the same points as the
      references, as in `docs/ART_PIPELINE.md`. One session each.
- [ ] Until a model arrives the generated building stays in its place: nothing waits.

**Gate:** `(needs review)` the owner approves each one.

### Z6 · Blocks that matter

The order comes from the report: **how much of a building one sees** (length on main streets and squares, height, nearness to
landmarks and stops) **× how many it solves**. For each one the cheapest way that works:

1. a better style, if the fault is common to many;
2. one correction (height, colour, use, ground floor);
3. a twin: an existing model with `copies`;
4. a card with the parts of the catalogue;
5. a model of its own, only for what one recognises.

**Gate:** the twenty buildings at the top of the list done; from the ten sample places someone who knows Turin says where
they are; the checklist of `docs/REALISM.md` complete. **Level 3.**

### Z7 · Close, and improve for ever

- [ ] The zone's page brought up to date: what is invented, what is missing, sources. Credits. Golden hashes of the zone saved.
- [ ] What was learnt goes **into the method** (style, catalogue, check, this file), not only into the zone.
- [ ] Presentation document with the new pictures.

Later details do not reopen the zone. To add a Blender model: export, one entry in the placements, `zone.py build`, import
of what changed. To remove it, delete the entry and the generated building comes back.

## 7. Targets for level 3

Santa Rita is the measure. The report compares densities, **as a share of what the data of that zone holds**: a historic centre has fewer trees and more shops, so equal numbers per km² would be wrong.

| Measure                                | Santa Rita today     | Target of a zone              |
| -------------------------------------- | -------------------- | ----------------------------- |
| Buildings with a real height           | 94%                  | 90% or more                   |
| Shops of OSM that have their sign      | to be measured in F7 | as Santa Rita                 |
| Shops one can enter                    | 410                  | same share of the shop fronts |
| Streets with a sidewalk to walk on     | to be measured in F7 | as Santa Rita                 |
| Landmarks of the card modelled         | —                    | all                           |
| Twenty most visible buildings modelled | —                    | all                           |
| Faults found by the checks             | —                    | 0                             |
| Older cells changed                    | —                    | 0, border cells only added to |

## 8. Order of the zones

![Zones of the expansion over an aerial photo](images/zones.jpg)

One zone at a time, in this order: towards the centre and the Po first, as the owner decided, then round it. The borders follow the avenues
(asked by the owner): tried on the 2,965 buildings of today's map, none is cut. To change one, edit the names of the streets in `data/zones/plan.json`, then
`python tools/zone_map.py --streets` (outlines on the real axes, checks) and `python tools/zone_map.py` (the picture).
**Borders and order approved by the owner on 2 January 2027**; only the owner changes them.

| #   | Wave | Zone                          | km² | Borders                                                                                                                           | Places                                                   | What is new for the method                       |
| --- | ---- | ----------------------------- | --- | --------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- | ------------------------------------------------ |
| 1   | 1    | Crocetta                      | 1.3 | Corso Mediterraneo, Corso Peschiera, Via Nizza, Corso Carlo e Nello Rosselli                                                      | corso Duca degli Abruzzi, corso Re Umberto, corso Turati | the recipe itself (F8)                           |
| 2   | 1    | Politecnico – OGR             | 1.3 | Corso Racconigi, Corso Vittorio Emanuele II, Corso Duca degli Abruzzi, Corso Peschiera                                            | Politecnico, OGR, Comala                                 | style of the early 20th century                  |
| 3   | 1    | San Secondo – Porta Nuova     | 1.2 | Corso Duca degli Abruzzi, Corso Vittorio Emanuele II, Via Nizza, Corso Peschiera                                                  | Porta Nuova, GAM, via Sacchi                             | big station, **arcades** begin                   |
| 4   | 1    | Porta Susa – Cittadella       | 1.4 | Corso Mediterraneo, Via Giuseppe Garibaldi, Via Venti Settembre, Corso Vittorio Emanuele II                                       | Porta Susa, Cittadella, piazza Solferino                 | modern station and tower                         |
| 5   | 1    | Via Roma – Castello           | 1.0 | Via Venti Settembre, Corso Regina Margherita, Corso San Maurizio, Via Accademia Albertina, Corso Vittorio Emanuele II             | piazza San Carlo, piazza Castello, Palazzo Reale         | historic style, stone paving, pedestrian streets |
| 6   | 1    | San Salvario                  | 1.0 | Via Nizza, Corso Vittorio Emanuele II, Corso Massimo D'Azeglio, Corso Carlo e Nello Rosselli                                      | via Madama Cristina, largo Saluzzo                       | 19th-century grid                                |
| 7   | 1    | Valentino                     | 0.8 | Corso Massimo D'Azeglio, Corso Vittorio Emanuele II, Corso Moncalieri, Corso Carlo e Nello Rosselli                               | Castello del Valentino, Borgo Medievale                  | **heights of the ground**, banks, water          |
| 8   | 1    | Borgo Nuovo – Vittorio – Mole | 0.9 | Via Accademia Albertina, Corso San Maurizio, Corso Moncalieri, Corso Vittorio Emanuele II                                         | Mole Antonelliana, piazza Vittorio, Murazzi              | bridges, Murazzi                                 |
| 9   | 1    | Gran Madre – Borgo Po         | 0.8 | Corso Moncalieri, Corso Giuseppe Gabetti, Corso Quintino Sella, Corso Giovanni Lanza                                              | Gran Madre, Monte dei Cappuccini                         | slopes                                           |
| 10  | 2    | Quadrilatero – Porta Palazzo  | 1.6 | Via Giuseppe Garibaldi, Corso Mediterraneo, Lungo Dora Agrigento, Corso Regio Parco, Corso Regina Margherita, Via Venti Settembre | Porta Palazzo, Quadrilatero Romano, Borgo Dora           | none expected                                    |
| 11  | 2    | Vanchiglia                    | 1.1 | Corso San Maurizio, Corso Moncalieri, Corso Regina Margherita, Corso Tortona, Lungo Dora Agrigento, Corso Regio Parco             | piazza Santa Giulia, Campus Einaudi                      | none expected                                    |
| 12  | 2    | Cit Turin – Bernini – Statuto | 1.5 | Corso Racconigi, Via Luigi Cibrario, Corso Mediterraneo, Corso Vittorio Emanuele II                                               | piazza Bernini, piazza Statuto                           | none expected                                    |
| 13  | 2    | San Paolo                     | 1.8 | Corso Trapani, Corso Peschiera, Corso Mediterraneo, Corso Carlo e Nello Rosselli                                                  | piazza Sabotino, piazza Robilant                         | none expected                                    |
| 14  | 2    | Molinette – Millefonti        | 1.7 | Via Nizza, Corso Carlo e Nello Rosselli, Po, Corso Eusebio Giambone                                                               | Molinette, lungo Po                                      | none expected                                    |
| 15  | 3    | Cenisia – Pozzo Strada        | 1.1 | Corso Monte Cucco, Corso Francia, Corso Racconigi, Corso Peschiera, Corso Trapani, Via Vincenzo Lancia                            | piazza Rivoli, corso Peschiera                           | none expected                                    |
| 16  | 3    | Campidoglio – Parella         | 0.9 | Corso Monte Cucco, Via Michele Lessona, Corso Racconigi, Corso Francia                                                            | Borgo Campidoglio, corso Lecce                           | none expected                                    |
| 17  | 3    | Mirafiori Nord                | 1.1 | Corso Trapani, Via Tirreno, Via Guido Reni, Corso Orbassano, Corso Enrico Tazzoli                                                 | via Guido Reni, piazza Omero                             | none expected                                    |
| 18  | 3    | Nizza – Italia '61            | 1.6 | Via Pio VII, Corso Eusebio Giambone, Po, Corso Traiano                                                                            | Italia '61, Grattacielo della Regione                    | none expected                                    |
| 19  | 3    | Mirafiori Sud                 | 1.1 | Corso Giovanni Agnelli, Corso Enrico Tazzoli, Corso Unione Sovietica, Via Passo Buole, Via Pio VII, Via Onorato Vigliani          | corso Traiano                                            | none expected                                    |

Before zone 3: arcades one can walk under, in the exporter and not by hand. Before zone 7 the ground must have real heights (terrain
model of Regione Piemonte): a foundation box of its own, which also moves roads, buildings, models and people onto `GroundHeight`.

## 9. Risks

| Risk                             | What keeps it away                                                                               |
| -------------------------------- | ------------------------------------------------------------------------------------------------ |
| An expansion spoils Santa Rita   | golden hashes in every box (F1)                                                                  |
| The game slows down as it grows  | stress test at four times the size before any zone (F5)                                          |
| Every zone looks like Santa Rita | styles from sources, and the gate of Z3                                                          |
| Endless modelling                | levels, order by visibility, the cheapest way first                                              |
| OSM changes or disappears        | dated raw data in the repository; updating a zone is a wanted step, with its list of differences |
| Git LFS grows too much           | import by cell, so that only changed assets are saved again                                      |
| Two sessions on the same files   | one branch per zone; the foundations one at a time                                               |
| Foundations that never end       | F0–F7 add no features; F8 comes right after                                                      |

## 10. How to give it to a session

> Read `docs/EXPANSION.md`, sections 3 and 4, and the box **F2**. Do only that box. Run its proof and the golden comparison,
> tick the box, write in the commit what changed and what was not tried in Unreal. Stop there.

For a zone: the same, with "the next step of `data/zones/<zone>/zone.json`". When something is not foreseen here: choose the
simplest thing that respects section 3, write it in the zone's page and go on. Ask the owner only to change a decision of section
3, for downloads from new sources, for costs, and at the gates that name them.
