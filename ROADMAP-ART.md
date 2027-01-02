# Neon Torino art roadmap (Blender)

The art track, done in parallel with the code track (`ROADMAP.md`). How the two work together: `docs/TEAM.md`.
How to make an asset: `docs/ART_PIPELINE.md`. What each asset must be: `art/ASSETS.md`.

Rules: one box at a time, claimed with a draft pull request (`CONTRIBUTING.md`); every asset follows the pipeline
checklist; `⇄` marks a **sync point**: the code track imports the delivery and replies with an in-game screenshot.
The nightly Claude session does not work on this roadmap.

Order: **visual impact per hour of work.** Materials cover most of the screen; small props are repeated hundreds of
times; the tram is the hero object; facades and landmarks come once the basics look right.

| Art milestone           | Delivers                                     | Meets the code milestone               |
| ----------------------- | -------------------------------------------- | -------------------------------------- |
| A0 Pipeline             | export preset, calibration asset, references | U1 (import script)                     |
| A1 Materials            | the city's surfaces                          | U2 (materials applied by the exporter) |
| A2 Street furniture     | trees, lamps, benches, bins, stops           | U2 (`CityProps` mesh slots)            |
| A3 GTT tram 8000        | the tram, module by module                   | U3 (`GttTram` mesh slots)              |
| A4 Facade kit           | Santa Rita's 1950s–70s facades               | U2/U3 (facade assembly)                |
| A5 Landmarks            | Santuario, stadium details                   | U2/U6                                  |
| A6 Vehicles and people  | cars, pedestrians                            | U3/U4                                  |
| A7 Places of Santa Rita | single spots modelled one by one             | U2                                     |

Legend: `[x]` done · `[ ]` to do · `(~N days)` rough estimate for one person in spare time · `(needs review)` the
owner checks it in game before merging (all art does).

---

## A0 · Pipeline — first, and short

Goal: prove that an asset goes from Blender to the game with the right size, orientation and materials.

- [x] Blender set up as in `docs/ART_PIPELINE.md` §1, the **Neon Torino** FBX export preset saved (~0.5)
- [x] `SM_Calibration_Arrow` (1 × 1 × 2 m, "F" on the front, "R" on its own right) exported to `art/exports/Test/`; the axes and the scale of the file are checked by `art/tools/check_exports.py` (~0.5)
- [ ] (local) ⇄ code imports it: check size, front = Unreal +X, right = +Y (~0.1)
- [ ] Reference walk in Santa Rita: photos of a lamp, a bench, a bin, a GTT stop, a tram shelter, a tram 8000 (front, side, rear, doors), 3 typical facades, shop fronts, pavement and kerbs → `art/refs/` (~1)
- [x] Texture library: CC0 materials from Poly Haven for each row of A1, noted in `docs/CREDITS.md` (~0.5)

## A1 · Materials — the biggest gain for the time

Goal: the city's surfaces look photographic. Little or no modelling.

- [x] Plasters (ochre, yellow, cream, grey, white) with dirt at the base, tuned to the facade photos (~1)
- [x] Roofs: curved clay tiles (coppi), flat bitumen/gravel (~0.5)
- [x] Ground: city asphalt with patches, sidewalk asphalt, porphyry setts, Luserna stone kerbs (~1)
- [x] Parks and others: lawn, gravel paths, brick, stadium concrete (~0.5)
- [ ] ⇄ Code applies them (exporter materials → Unreal material instances) and posts before/after screenshots (needs review)

## A2 · Street furniture — small, repeated hundreds of times

Goal: the street feels like Turin. Each asset at detail **S/M** (`art/ASSETS.md`).

- [x] `SM_Bin_Street` and `SM_Bench_Turin` (first, to practise the full checklist) (~1)
- [x] `SM_Lamp_Turin_A`, the street lamp of Santa Rita's streets (~1)
- [x] `SM_GTT_StopPole` and `SM_GTT_TramShelter` (~1.5)
- [x] Trees: `SM_Tree_Tilia_A/B` (lime) and `SM_Tree_Platanus_A` (plane), with leaf cards and a trunk collision (~2)
- [x] More street trees (needs review), from the city's census: nettle tree, maples, horse chestnut, upright oak, cherry plum, second plane (~2)
- [x] More of Turin's streets: `SM_Toret`, `SM_Barrier_Turin`, `SM_Bollard_Stone`, `SM_Dumpster`, `SM_Lamp_Turin_B` (~1)
- [ ] ⇄ Code puts them in the `CityProps` mesh slots (needs review)

## A3 · GTT tram, Hitachi series 8000 — the hero

Goal: the tram on lines 4 and 10 as it is. Detail **L**. Photos from A0 are essential.

- [x] Blockout of the five modules at the contract lengths (7.0 / 4.4 / 5.6 / 4.4 / 6.2 m, 2.40 × 3.48 m) ⇄ code swaps the boxes, check proportions in game (~1)
- [x] Cab module: Giugiaro front, windscreen, lights, display face (~2)
- [x] Door modules with the door leaves as separate objects; middle module with the pantograph; rear module (~2)
- [x] Livery (yellow and blue) and materials: paint, glass, rubber, metal; bogie skirts (~1.5)
- [x] Inside of the tram: window holes with the panes as meshes of their own, open doorways, 36 seats after the published floor plan, driver's cab, rear lounge, way through the bellows (~2)
- [ ] ⇄ Code uses the meshes in `GttTram`, doors open at stops (needs review)

## A4 · Facade kit — Santa Rita's buildings

Goal: the 1950s–70s blocks of Santa Rita: balconies, roller shutters, shop fronts at street level.

- [x] Trim sheet for frames, sills, shutters, railings (~1)
- [x] Window with roller shutter, French window with balcony and railing (~2)
- [x] Ground floor: shop front with sign band, entrance door (~2)
- [x] Variations: other railings (diamond lattice, concrete parapet), shutters at other heights; the code mixes them (~1)
- [x] Fourteen real blocks beside the landmarks, modelled one by one from photos: three first ones, five around Giardino Tina Anselmi, six on piazza Santa Rita (`art/tools/block_kit.py`, `art/refs/Santa_Rita_Facades`) (~4)
- [x] The four buildings around via San Marino 11, the same way (`art/tools/build_blocks_san_marino_11.py`) (~1)
- [x] The ten buildings of corso Agnelli opposite the stadium, the same way (`art/tools/build_blocks_stadio.py`) (~2)
- [x] The fifteen blocks of flats in the first row around Parco Rignon, the same way (`art/tools/build_blocks_rignon.py`) (~2)
- [x] Catalogue of facade parts (`art/tools/facade_parts.py`), twin buildings (`art/tools/twins.py`) and the first of them: the six towers of corso Giambone 46 (~1)
- [ ] ⇄ Code assembles the kit on the real footprints and floors; shop signs go on the sign band (needs review)

## A5 · Landmarks

- [x] Santuario di Santa Rita da Cascia on its OSM footprint (the code track exports it to `art/refs/Santuario/`) (~4)
- [x] Stadio Olimpico Grande Torino and Olympic cauldron: stands, roof, Torre Maratona details (~3)
- [ ] ⇄ Code places them in place of the generated volumes (needs review)

## A6 · Vehicles and people

- [x] The cars most common in Turin (needs review): seven classes from the registration figures (tall city car, round three-door, elegant five-door, supermini, crossover, family 4x4, 1980s 4x4), no brands (~4)
- [x] Three city cars of typical Italian shapes, **no real brands or logos** (~4)
- [x] GTT bus (no ad wraps from real brands) (~2)
- [x] Pedestrians: simple low-poly people in three meshes (trunk, leg, arm) that the code animates; MetaHuman stays the choice for characters seen up close (~0.5)
- [x] People made again (needs review): eight looks with real proportions, faces, hands and folds, knees and elbows; modelled as melted volumes (`art/tools/clay.py`, `art/tools/build_people.py`) (~1)
- [x] What the player holds: bat, pistol, shotgun, armoured vest, no real make (`art/tools/build_weapons.py`) (~0.2)
- [ ] ⇄ Code uses them for traffic and pedestrians (needs review)

## A7 · Places of Santa Rita, one by one

Goal: whoever lives here recognises the exact spot. Same standard as the Santuario: the real OSM footprint, materials
from A1, details from photos found online (looked at, never copied into the project; listed in `art/refs/README.md`).
What no photo shows is invented and declared. Order: the owner's six places first, then by visual impact.

The owner's places:

- [x] Piazza Santa Rita (needs review): the four paved islands with their curved rows of trees, lawns, churchyard with its wall and gate, planters, lamps, two poles that light the facade of the Santuario; no tree in front of the main door. The churchyard's slabs and steps are invented: photos welcome (~2)
- [x] Parco Rignon and Villa Amoretti (needs review): the villa (public library), Arancera, Sala dei Centomila, Centro d'incontro, gates, paths, rows of limes, playground, carousel. Walked through in Unreal; back of the villa, Sala dei Centomila, kiosks and play equipment are invented: photos welcome (~4)
- [x] Circolo della Stampa Sporting, corso Agnelli 45 (needs review): club house with its hall, indoor courts, brick tennis stadium, clay courts with fences and nets, pool to wade through, changing rooms, pitches, both gates (OSM `w106227756`, 5.5 ha), all to walk through. Heights and the inside of the club house are invented: photos welcome (~4)
- [x] Giardino Tina Anselmi (needs review): paths, rows of trees, playground, fenced and lit basketball court, drinking fountain (OSM `w787876930`, 0.6 ha) (~1.5)
- [x] Via San Marino 11 and its inner garden (needs review): the 8-storey block with staircases A, B, C (OSM `w287706745`), balconies, entrance, open ground floor, garden with cedars, ramp and garage, all to walk (and drive) through. No names on the doorbells; the garage is invented: photos welcome (~2)
- [x] Romo, the kebab shop in via San Marino (needs review): shop front, sign, counter with two spits, oven, tables, to walk into (OSM `n1913734830`). Colours, lettering and the inside are invented: photos welcome. A real shop: scenery only, never the target of a crime mission (`docs/REALISM.md`) (~1)

The other landmarks, still plain volumes:

- [x] Inalpi Arena (needs review): steel box with staggered slits, foyers with bars and stairs, gallery, two rings of stands with 11,774 seats, tennis court 7.5 m below the street, players' tunnel, all to walk through (OSM `w41753512`). The plan of the foyers and most sizes inside are invented: photos welcome (~3)
- [x] Stadium surroundings (needs review): gates, entrance shelters with turnstiles and fences where OpenStreetMap has them (the ticket offices are still generated buildings), Piazzale Grande Torino; night lights on the Torre Maratona and the cauldron. How gates and turnstiles look is invented: photos welcome (~2)
- [x] Centrale del Latte (needs review): the hall hanging from its parabolic arches (to walk through), gate, wings, 22 m water tower, chimney, yards (OSM `w242182366`, photographs of 2018). The machines inside and the rear yard are invented: photos welcome (~2)
- [x] Piscina Monumentale (needs review): the front of 1933 and the whole inside: hall with ticket offices, stairs in the two wings, stands, pool, springboards, 10 m platform one can climb (OSM `w49054011`, booklet of 1933). Colours of today, wings and annexes are invented: photos welcome (~1.5)
- [x] Scuola di Management ed Economia (needs review): the whole Poveri Vecchi palace outside; inside the hall with the mosaic, corridor of busts, great stairs, the north wing from the basement to the fifth floor, the glass block, the Nuovo Polo Didattico with ramps, galleries and cistern: every named lecture and computer room can be walked into (66 ways checked). Which room is behind which door on the upper floors and all sizes inside the Nuovo Polo are invented: corrections from who studies there welcome. Not yet tried in Unreal: `import_art.py`, `build_level.py`, look at the 197 lamps (~2)
- [x] The insides of the Santuario, of the west side of the stadium and of the buildings of Parco Rignon, to walk through (needs review): `SM_Santuario_Inside`, `SM_Stadio_Inside`, `SM_Rignon_Inside`. What is invented is in the header of each script; photos welcome, above all of the changing rooms and of the smaller rooms of the villa (~4)
- [x] Palazzo del Nuoto, "Nuova Piscina Olimpica" on the map (needs review): canopy, glass front, louvres, hall, 50 m pool, stand, outside stairs, all to walk through (OSM `w106357922`, photographs of 2019). Heights, hall and furniture are invented, the pool downstairs is missing: photos welcome (~1.5)
- [x] Aquatica (needs review): the pool "Galileo Ferraris" outside and inside: covered pool, 50 m pool under the timber arches with the roof drawn back, small pool, changing rooms, weights room, sauna, fence with four gates, all to walk through. Front on the street and rooms are invented: photos welcome (~0.7)
- [x] Piscina Sebastopoli and Torino Nuoto (needs review): front, entrance, sign and the whole inside, to walk through: pools, changing rooms, gallery, spa and gym; pool hall, foyer, fitness and upper room. Fronts and rooms are invented, the gym above the pool is a deduction: photos welcome (~1)
- [x] Stadio Filadelfia (needs review): covered stand from the published plan and section, both pitches, open terraces, memorial square, remains of the old curves, gym, press room, changing rooms and the tunnel, all to walk through. Plan of the rooms and outside of the old curves are invented: photos welcome (~1.5)
- [x] Olympic arch and footbridge, former wholesale market, Lingotto with its roof track (needs review): from published drawings, sections and aerial photos; rooms, ramps and colours of the plaster are partly invented: photos welcome (~3)
- [x] Piazza d'Armi (parco Cavalieri di Vittorio Veneto), as close to the real park as possible (needs review):
  - [x] Study first, no modelling: what is in the park, starting from its trees (species, positions, sizes, rows), then paths, lawns, water, playgrounds, sports areas, monuments, benches, lamps, gates; every item with its source, gaps listed → `art/refs/Piazza_Armi/` (~1)
  - [x] Tree models still missing after the study: willow, Japanese maple, reeds (~1)
  - [x] The park in Blender from the study, with the military strip open to walk in (~3)
- [x] The schools of Santa Rita (needs review): 23 schools in 24 buildings, from nursery to secondary, every classroom, corridor, stair and gym to walk through. Thirteen follow the published plans of the city's repeated school designs; the inside of the others is invented on the real outline and number of storeys: photos welcome (~3)
- [x] The gardens of Santa Rita not done yet (needs review): 18 gardens with the paths of the map, trees of the aerial photo, playgrounds, the skatepark of via Dina. Species, lamps and play equipment are mostly invented: photos welcome (~1)
- [x] The sports grounds of Santa Rita not done yet (needs review): 16 pitches and rinks in 11 models, and the sports hall of the CRAL Reale Mutua. Lines, fences and floodlights are invented; the tennis and basketball courts of the CRAL are missing, no source says where they are (~1)
- [x] Casa del Teatro Ragazzi, former military hospital Riberi, "Opera per Torino" by Kirkeby, three more market stalls (needs review): theatre, six pavilions, glazed galleries and chapel to walk through. Heights, most rooms and the outside of the theatre are invented; the galleries end where the curved ones begin; the stalls are not used by the game yet: photos welcome, above all of the outside of the theatre (~1.5)
- [x] Church of the Madonna delle Rose, outside and inside (needs review):
  - [x] Study first, no modelling: photographs of outside and inside, plans, drawings, texts, existing 3D models with their licences (reuse what may be reused) → `art/refs/Madonna_delle_Rose/`, sources in `art/refs/README.md` (~0.5)
  - [x] The church in Blender from the study, to walk into (~2)
- [ ] ⇄ Code places each one in place of its generated volume, as it is delivered (needs review)

---

## Ideas on hold

- Shop interiors seen through the windows (one generic "interior card" texture per shop type)
- Night versions of the materials (lit windows, neon signs)
- Graffiti and posters (invented, no real brands)
