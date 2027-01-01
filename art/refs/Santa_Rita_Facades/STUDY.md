# The facades of Santa Rita: catalogue of the buildings

Written by `art/tools/study_facades.py` together with `catalog.json`: do not edit by hand, run it again.

```
python tools/fetch_osm.py                         # OSM tiles into .osm-cache/, if they are not there
python art/tools/study_facades.py .osm-cache
```

New observations go in a `seen_<name>.json` in this folder; the script merges all of them at every run.
`--photos` adds picture IDs of Mapillary to the fronts (needs a token in `MAPILLARY_TOKEN`; not tried yet).

## Attribution

- Buildings, outlines, streets, addresses, tags: © OpenStreetMap contributors, ODbL 1.0.
- Levels marked `arpa`: computed by `tools/build_map.py` from the building heights of Arpa Piemonte, CC BY 2.5.
- `seen`: the sources and licence are in each record.

## What an entry holds

- `osm`, `name`, `centre`, `outline` (outer ring only), `area` m²: metres [east, south] from the export's origin.
- `use`: the OSM `building` tag; `kind`: the use the game reads in the data (OSM, else Arpa Piemonte).
- `levels` with `levels_from`: `osm` (tag `building:levels`) or `arpa` (from a measured height, can be one off). No `levels`: unknown, the game invents them.
- `colour`, `material`, `roof`, `roof_colour`, `roof_material`, `roof_levels`, `height`, `year`: OSM tags, only where mapped.
- `addresses`: street and numbers of the address nodes inside or within 6 m, each given to the nearest building only.
- `fronts`: the parts of the outline that look at a street (axis within 35 m, or 60 m for the street of its own address, no building in between): `from`, `to`, `length` m, `faces` (degrees clockwise from north), `street` (null: the street has no name in OSM), `distance` m to its axis.
- `facade_guess`: the material the game gives the building now. **A guess of `tools/facades.mjs`, not what stands there.** Modelled buildings have none.
- `status`: `modelled` (a model of `art/placements.json`, in `models`, stands for it), `seen` (at least one record in `seen`), `to_see`.
- `minor`: garages, sheds, canopies, kiosks, and buildings without a stated use (`yes`, `service`) under 30 m².

## Totals

|  | Without minor | All |
|---|---:|---:|
| Buildings | 2796 | 2990 |
| With an address | 2313 | 2353 |
| With a front on a street | 2507 | 2592 |
| Levels from OSM | 1718 | 1756 |
| Levels from Arpa Piemonte | 940 | 1051 |
| Levels unknown | 138 | 183 |
| With a mapped colour | 80 | 80 |
| With a mapped wall material | 52 | 52 |
| With a mapped roof shape | 827 | 854 |

By status:

| status | Without minor | All |
|---|---:|---:|
| modelled | 125 | 135 |
| seen | 128 | 128 |
| to_see | 2543 | 2727 |

By use (OSM tag):

| use (OSM tag) | Without minor | All |
|---|---:|---:|
| apartments | 1027 | 1027 |
| residential | 875 | 875 |
| yes | 545 | 559 |
| garages | 0 | 133 |
| retail | 58 | 58 |
| house | 47 | 47 |
| school | 41 | 41 |
| government | 29 | 29 |
| industrial | 25 | 25 |
| roof | 0 | 23 |
| public | 21 | 21 |
| hospital | 21 | 21 |
| commercial | 19 | 19 |
| office | 12 | 12 |
| garage | 0 | 11 |
| church | 10 | 10 |
| service | 5 | 9 |
| sports_centre | 8 | 8 |
| supermarket | 8 | 8 |
| detached | 8 | 8 |
| construction | 8 | 8 |
| kiosk | 0 | 5 |
| air-supported | 4 | 4 |
| university | 3 | 3 |
| hotel | 3 | 3 |
| barracks | 3 | 3 |
| guardhouse | 0 | 2 |
| kindergarten | 2 | 2 |
| shed | 0 | 2 |
| grandstand | 2 | 2 |
| transportation | 2 | 2 |
| stadium | 2 | 2 |
| arena | 1 | 1 |
| sports_hall | 1 | 1 |
| civic | 1 | 1 |
| dormitory | 1 | 1 |
| bridge | 1 | 1 |
| gym | 1 | 1 |
| tower | 1 | 1 |
| museum | 1 | 1 |

By levels:

| levels | Without minor | All |
|---|---:|---:|
| 1 | 369 | 510 |
| 2-3 | 468 | 476 |
| 4-5 | 591 | 591 |
| 6-7 | 813 | 813 |
| 8-9 | 230 | 230 |
| 10 or more | 187 | 187 |
| unknown | 138 | 183 |

## Against data/torino.json

`data/torino.json` has 2965 buildings, the catalogue 2990:

- 2965 are in both (2965 with the same outline, 0 redrawn in OSM since);
- 26 are only here, 26 of them modelled landmarks that the game keeps apart (`L`);
- 0 are only there: duplicates of another building or changed in OSM since;
- 1 no longer stands (`data/removed_buildings.json`) and is left out here.

## Observations merged

181 records from 5 files, 35 without a building.

- no match: seen_archives.json: no OSM id, Quartiere Sebastopoli (INA-Casa), towers in via Castelgomberto near corso Sebastopoli
- no match: seen_archives.json: no OSM id, Quartiere Sebastopoli (INA-Casa), five-storey rows near via Castelgomberto
- no match: seen_archives.json: no OSM id, Helios complex, corso Sebastopoli / via Guido Reni
- no match: seen_archives.json: no OSM id, corso Sebastopoli 295
- no match: seen_archives.json: no OSM id, corso Lepanto / via Farina / via Barrili (Case Economiche Ferrovieri)
- no match: seen_archives.json: no OSM id, corso Tirreno 95
- no match: seen_east.json: no OSM id, corso Unione Sovietica 409 (Torre Mirafiori)
- no match: seen_east.json: no OSM id, via Giordano Bruno 54
- no match: seen_north.json: no OSM id, corso IV Novembre 114
- no match: seen_north.json: no OSM id, via Barletta (number not given in the notice)
- no match: seen_north.json: no OSM id, via Mombasiglio 70
- no match: seen_north.json: no OSM id, via Monfalcone 118
- no match: seen_north.json: no OSM id, via Monfalcone 126
- no match: seen_north.json: no OSM id, via Monfalcone 128
- no match: seen_north.json: no OSM id, piazza Santa Rita da Cascia area, department store corner (no number)
- no match: seen_north.json: no OSM id, corso Orbassano / corso Sebastopoli, tall corner block (no number)
- no match: seen_north.json: no OSM id, corso Orbassano / corso Sebastopoli, block on brick pillars (no number)
- no match: seen_south.json: no OSM id, corso Cosenza 123
- no match: seen_south.json: no OSM id, via Arbe 24
- no match: seen_south.json: no OSM id, via Boston 118
- no match: seen_south.json: no OSM id, via Boston 121
- no match: seen_south.json: no OSM id, via Boston 158
- no match: seen_south.json: no OSM id, via Boston 122
- no match: seen_south.json: no OSM id, via Edoardo Rubino 77
- no match: seen_south.json: no OSM id, via Edoardo Rubino 75/B
- no match: seen_south.json: no OSM id, via Guido Reni 105
- no match: seen_south.json: no OSM id, via Guido Reni 133
- no match: seen_south.json: no OSM id, via Guido Reni 219
- no match: seen_south.json: no OSM id, via Guido Reni 65
- no match: seen_south.json: no OSM id, via Guido Reni 89
- no match: seen_south.json: no OSM id, via Guido Reni 96
- no match: seen_south.json: no OSM id, via Guido Reni 8
- no match: seen_south.json: no OSM id, via Paolo Gaidano 166
- no match: seen_west.json: no OSM id, corso Orbassano, number not given
- no match: seen_west.json: no OSM id, corso Siracusa, number not given (notice point 45.044075, 7.63444)
- seen_archives.json: no OSM id, via Farina 1, 4, 6, 8: covers 3 buildings, given to all
- seen_archives.json: no OSM id, via Barletta 3, 5, via Fieramosca 1, 3, 5, via Vernazza 4, 6, corso IV Novembre 96, 100, 104: covers 3 buildings, given to all
- seen_archives.json: no OSM id, corso Sebastopoli 149, 151, 153: covers 3 buildings, given to all
- seen_east.json: via Giovanni Spano 14: number 14 is on several buildings, given to the largest
- seen_east.json: via Tunisi 63, int. 9-11: number 63 is on several buildings, given to the largest
- seen_east.json: via Tunisi 63, int. 6: number 63 is on several buildings, given to the largest
- seen_east.json: no OSM id, via Tunisi 95-97: covers 2 buildings, given to all
- seen_north.json: corso Orbassano 191 (front on the inner side road): number 191(frontontheinnersideroad) is on several buildings, given to the largest
- seen_north.json: corso Orbassano 191 (front on the street): number 191(frontonthestreet) is on several buildings, given to the largest
- seen_north.json: via Barletta 109 (inner courtyard, units such as 109/34): number 109(innercourtyard is on several buildings, given to the largest
- seen_north.json: via Caprera 47: number 47 is on several buildings, given to the largest
- seen_north.json: via Tripoli 10: number 10 is on several buildings, given to the largest
- seen_north.json: no OSM id, via Barletta 3, 5 / via Fieramosca 1, 3, 5 / via Vernazza 4, 6 / corso IV Novembre 96, 100, 104: covers 3 buildings, given to all
- seen_south.json: via San Marino 89: number 89 is on several buildings, given to the largest
- seen_west.json: corso Orbassano 191: number 191 is on several buildings, given to the largest
- seen_west.json: corso Orbassano 224/9: number 224/9 is on several buildings, given to the largest
- seen_west.json: corso Siracusa 59: number 59 is on several buildings, given to the largest

## Streets

Buildings with a front on each street and total length of those fronts, both sides together, minor buildings left out. A corner building counts on each of its streets.

| Street | Buildings | Still to see | Front length (m) |
|---|---:|---:|---:|
| Via Filadelfia | 74 | 53 | 3203 |
| Via Tripoli | 130 | 111 | 3063 |
| Corso Unione Sovietica | 82 | 65 | 2970 |
| Corso Orbassano | 101 | 80 | 2856 |
| Corso Sebastopoli | 94 | 72 | 2658 |
| Corso Carlo e Nello Rosselli | 49 | 49 | 2518 |
| Via Gorizia | 72 | 63 | 2241 |
| Corso Giovanni Agnelli | 78 | 65 | 2159 |
| Via Giordano Bruno | 44 | 39 | 2147 |
| Via Giacomo Dina | 47 | 47 | 2061 |
| Via Tunisi | 63 | 55 | 2033 |
| Via San Marino | 72 | 63 | 1972 |
| Via Barletta | 89 | 76 | 1896 |
| Via Baltimora | 73 | 61 | 1840 |
| Corso Galileo Ferraris | 46 | 39 | 1725 |
| Via Tirreno | 45 | 41 | 1543 |
| Via Mombarcaro | 69 | 67 | 1488 |
| Via Buenos Aires | 66 | 62 | 1457 |
| Via Carlo Del Prete | 37 | 35 | 1423 |
| Via Mombasiglio | 69 | 67 | 1358 |
| Via Monfalcone | 59 | 57 | 1325 |
| Via Boston | 42 | 35 | 1269 |
| Corso Siracusa | 39 | 33 | 1179 |
| Corso Cosenza | 28 | 19 | 1178 |
| Via Giovanni Spano | 49 | 43 | 1105 |
| Via Gradisca | 73 | 68 | 1097 |
| Via Pasquale Paoli | 34 | 32 | 1086 |
| Corso Bramante | 25 | 23 | 1012 |
| Via Paolo Sarpi | 40 | 38 | 1008 |
| Corso Enrico Tazzoli | 29 | 28 | 1007 |
| Corso Filippo Turati | 24 | 24 | 995 |
| Via Zino Giacomo Zini | 25 | 21 | 968 |
| Strada 1 | 1 | 1 | 945 |
| Via Nizza | 25 | 24 | 881 |
| Via Spotorno | 40 | 40 | 874 |
| Corso Eusebio Giambone | 22 | 22 | 868 |
| Via Madonna delle Rose | 22 | 20 | 837 |
| Via La Loggia | 35 | 33 | 831 |
| Via Caprera | 38 | 31 | 829 |
| Strada 5 | 1 | 1 | 812 |
| Corso Corsica | 22 | 22 | 805 |
| Via Bene Vagienna | 40 | 36 | 787 |
| Via Eleonora d'Arborea | 20 | 16 | 763 |
| Via Arnaldo da Brescia | 20 | 19 | 736 |
| Via Rovereto | 29 | 26 | 735 |
| Via Lesegno | 42 | 41 | 710 |
| Via Montevideo | 21 | 20 | 708 |
| Corso Quattro Novembre | 21 | 18 | 708 |
| Via Taggia | 20 | 19 | 696 |
| Via Arquata | 29 | 29 | 693 |
| Via Bernardo De Canal | 16 | 15 | 676 |
| Via Arduino | 20 | 20 | 665 |
| Via Albenga | 18 | 17 | 658 |
| Via Gian Domenico Cassini | 14 | 14 | 601 |
| Via Fratelli Carle | 10 | 10 | 581 |
| Piazza Tancredi Galimberti | 15 | 12 | 547 |
| Corso Re Umberto | 20 | 19 | 545 |
| Via Asuncion | 13 | 13 | 518 |
| Via Montezemolo | 27 | 26 | 510 |
| Strada 4 | 1 | 1 | 508 |
| Via Graglia | 14 | 13 | 503 |
| Via Bistagno | 28 | 25 | 503 |
| Via Bainsizza | 23 | 22 | 499 |
| Via Ricaldone | 23 | 23 | 495 |
| Via Giulio Bizzozero | 13 | 13 | 485 |
| Via Monesiglio | 28 | 24 | 483 |
| Via San Remo | 16 | 14 | 482 |
| Via Rosario Santa Fè | 8 | 7 | 480 |
| Corso Enrico De Nicola | 9 | 9 | 479 |
| Via Raffaele Cadorna | 21 | 19 | 458 |
| Via Giuseppe Piazzi | 12 | 12 | 458 |
| Via Giuseppe Vernazza | 18 | 16 | 451 |
| Via Frinco | 19 | 19 | 445 |
| Via Pier Domenico Olivero | 15 | 15 | 445 |
| Via Cesare Reduzzi | 13 | 12 | 431 |
| Via Lamberto De Bernardi | 12 | 12 | 429 |
| Via Giovanni Emanuel | 22 | 22 | 423 |
| Via Fratelli Carando | 12 | 9 | 420 |
| Largo Re Umberto | 9 | 9 | 419 |
| Corso Dante Alighieri | 10 | 10 | 402 |
| Via Bertrando Spaventa | 16 | 16 | 395 |
| Via Alassio | 6 | 6 | 393 |
| Via Alfonso Ogliaro | 13 | 12 | 392 |
| Via Lazzaro Spallanzani | 19 | 18 | 384 |
| Via Roberto Ardigò | 13 | 11 | 378 |
| Via Frugarolo | 16 | 16 | 375 |
| Via Evangelista Torricelli | 7 | 7 | 356 |
| Via Castagnevizza | 18 | 14 | 349 |
| Via Bertini | 3 | 3 | 347 |
| Via Ermanno Fenoglietti | 3 | 2 | 346 |
| Via Pomaro | 18 | 18 | 335 |
| Via Lanusei | 22 | 22 | 333 |
| Via Romolo Gessi | 12 | 11 | 332 |
| Via Poirino | 17 | 16 | 330 |
| Corso Lepanto | 13 | 13 | 330 |
| (no name) | 12 | 12 | 330 |
| Via Genova | 11 | 11 | 328 |
| Corso Monte Lungo | 8 | 7 | 326 |
| Via Elba | 14 | 13 | 324 |
| Via Vincenzo Steffenone | 12 | 12 | 324 |
| Via Anton Giulio Barrili | 21 | 21 | 322 |
| Via Saliceto | 22 | 22 | 322 |
| Corso Spezia | 9 | 9 | 319 |
| Via Filippo Acciarini | 10 | 7 | 314 |
| Via Roccabruna | 13 | 13 | 311 |
| Via Don Giovanni Grioli | 10 | 9 | 310 |
| Via Pietro Francesco Guala | 10 | 10 | 307 |
| Via Ettore Fieramosca | 9 | 7 | 304 |
| Via Cortemilia | 14 | 14 | 301 |
| Via Don Bartolomeo Grazioli | 10 | 10 | 293 |
| Via Gamalero | 17 | 17 | 286 |
| Via Ada Negri | 7 | 3 | 283 |
| Via Chisola | 4 | 4 | 282 |
| Via San Secondo | 14 | 14 | 276 |
| Via Tommaso De Cristoforis | 13 | 13 | 275 |
| Via Mario Leoni | 13 | 13 | 271 |
| Corso Giovanni Pascoli | 8 | 7 | 266 |
| Via Alfiano | 10 | 8 | 265 |
| Via Lima | 8 | 8 | 265 |
| Via Pasquale Galluppi | 15 | 14 | 262 |
| Via Osoppo | 12 | 12 | 261 |
| Via Solero | 10 | 10 | 260 |
| Via Rapallo | 11 | 11 | 247 |
| Via Felice Briccarello | 13 | 13 | 241 |
| Via Carlo Castelnuovo delle Lanze | 17 | 16 | 238 |
| Via Ferdinando Magellano | 11 | 11 | 237 |
| Piazzale San Gabriele di Gorizia | 9 | 7 | 234 |
| Via Piscina | 10 | 9 | 224 |
| Via Pordenone | 12 | 12 | 223 |
| Corso Adriatico | 5 | 5 | 216 |
| Via Francesco Valentino | 11 | 11 | 214 |
| Via Luigi Pagliani | 2 | 2 | 213 |
| Via Pio VII | 8 | 8 | 211 |
| Via Leopoldo Lanfranco | 5 | 4 | 209 |
| Via Quinto Glizio Attilio Agricola | 5 | 3 | 208 |
| Via Andrea Massena | 8 | 8 | 208 |
| Via Salvatore Farina | 15 | 12 | 204 |
| Via Ferdinando Micheli | 6 | 6 | 203 |
| Via Carlo Forlanini | 8 | 8 | 200 |
| Via Egeo | 4 | 4 | 195 |
| Via Carlo Pizzorno | 9 | 8 | 194 |
| Via Ticineto | 10 | 9 | 192 |
| Largo Orbassano | 4 | 4 | 188 |
| Via Bisalta | 9 | 9 | 187 |
| Via Lagnasco | 8 | 8 | 185 |
| Via Garessio | 11 | 11 | 184 |
| Via Giovanni Zambelli | 6 | 6 | 181 |
| Piazza Carlo Montanari | 3 | 3 | 180 |
| Strada 9 | 1 | 1 | 178 |
| Via Mario Pagano | 7 | 7 | 174 |
| Via Vado | 10 | 10 | 172 |
| Via Erasmo da Rotterdam | 8 | 8 | 170 |
| Via Broni | 9 | 9 | 169 |
| Via Orazio Antinori | 5 | 5 | 168 |
| Via Cherso | 11 | 11 | 168 |
| Corso Racconigi | 6 | 6 | 165 |
| Via Condove | 4 | 4 | 164 |
| Via Ottorino Uffreduzzi | 5 | 5 | 163 |
| Via Finalmarina | 5 | 5 | 162 |
| Via Amalia Guglielminetti | 4 | 4 | 162 |
| Via Albisola | 3 | 3 | 160 |
| Piazzale Costantino Il Grande | 7 | 6 | 159 |
| Via Busca | 3 | 3 | 153 |
| Via Ada Marchesini Gobetti | 5 | 5 | 151 |
| Via Antonio Labriola | 4 | 4 | 147 |
| Via Bellom Pescarolo | 6 | 6 | 146 |
| Via Millefonti | 8 | 8 | 140 |
| Via Berruti e Ferrero | 2 | 2 | 137 |
| Piazza Santa Rita da Cascia | 7 | 5 | 136 |
| Via Leonardo da Vinci | 5 | 5 | 135 |
| Via Thonon | 4 | 4 | 135 |
| Via Giuseppe Vicarelli | 6 | 6 | 128 |
| Via Pietro Pomponazzi | 4 | 4 | 124 |
| Via Ignazio Vian | 5 | 5 | 110 |
| Via Camogli | 6 | 6 | 109 |
| Via Monfalcone int. 27 | 7 | 7 | 106 |
| Via Carlo Martinotti | 2 | 2 | 106 |
| Via Demonte | 4 | 4 | 103 |
| Via Agostino da Montefeltro | 4 | 4 | 99 |
| Piazza Pitagora | 3 | 1 | 97 |
| Piazza Dante Livio Bianco | 1 | 1 | 96 |
| Via Lavagna | 5 | 5 | 95 |
| Via Gerolamo Savonarola | 3 | 3 | 89 |
| Via Guglielmo Oberdan | 4 | 4 | 86 |
| Corso Alcide De Gasperi | 4 | 4 | 86 |
| Via Giulio Biglieri | 3 | 3 | 81 |
| Via Jonio | 2 | 2 | 74 |
| Via Enrico Koelliker | 3 | 3 | 65 |
| Via Giovanni Michele Graneri | 3 | 3 | 65 |
| Via Amerigo Vespucci | 3 | 3 | 63 |
| Piazza Giovanni XXIII | 3 | 3 | 60 |
| Via Felice Rignon | 2 | 2 | 60 |
| Largo Tirreno | 1 | 1 | 60 |
| Via Matera | 4 | 4 | 57 |
| Via Lodovico Antonio Muratori | 1 | 1 | 53 |
| Via Enrico Dandolo | 1 | 1 | 49 |
| Corso Duca degli Abruzzi | 2 | 2 | 48 |
| Via Achille Loria | 2 | 2 | 47 |
| Via Narzole | 3 | 3 | 47 |
| Via Bassano | 2 | 2 | 44 |
| Via Giacomo Mattè Trucco | 2 | 1 | 43 |
| Via Bartolomeo Bona | 2 | 2 | 42 |
| Via Passo Buole | 1 | 1 | 33 |
| Largo Filippo Turati | 1 | 1 | 32 |
| Via Pietro Baiardi | 1 | 1 | 29 |
| Corso Mediterraneo | 1 | 1 | 26 |
| Parco Rignon | 2 | 0 | 22 |
| Via Domenico Tibone | 1 | 1 | 21 |
| Via Sebastiano Caboto | 1 | 1 | 17 |
| Via Chisone | 2 | 2 | 17 |
| Largo Turati | 1 | 1 | 17 |
| Via Vittorio Bottego | 1 | 1 | 16 |
| Via Carlo Bossoli | 1 | 1 | 13 |
