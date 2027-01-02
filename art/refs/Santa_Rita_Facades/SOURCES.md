# Santa Rita facades: existing 3D models and archives

Checked on 2027-01-01. Rule applied: no model without a clear free licence; Google 3D Tiles forbidden. "Looked at only" means
facts may be noted, but pictures, drawings and text must not be copied into the project.

**Verdict.** No ready-made 3D facades or measured elevations of Santa Rita's blocks of flats that the project may use were
found. What exists and is open stops at footprints, heights and point clouds. The best facade evidence found is one
thesis with photographs of two complexes, and the city's 1984 heritage catalogue with dates and addresses. The buildings are in
`seen_archives.json`.

## 1. 3D models and measured drawings

| Source                                                                                                                          | What it is                                                                                                                                                                          | Santa Rita?                                                                                                                                            | Licence                                                                                                                                           | May we use it?                                                                       |
| ------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| [Turin3D](https://huggingface.co/datasets/links-ads/Turin3D) ([paper](https://arxiv.org/abs/2504.05882))                        | Aerial LiDAR point cloud, January 2022, almost 70 M points, 57 blocks, 7 labels (one is "building"). Not models, no facade classes                                                  | No: the paper says about 1.43 km² in the city centre                                                                                                   | MIT on the card                                                                                                                                   | Licence yes, but no use here                                                         |
| [Turin Urban Road Dataset](https://doi.org/10.5194/isprs-archives-XLIX-B1-2026-565-2026) (Politecnico digital twin, ISPRS 2026) | Mobile mapping (1,100 points/m² on the road), aerial LiDAR (30-40 points/m²), 360° photos, BIM of road objects. About roads, not facades                                            | The text names no street or district                                                                                                                   | Paper CC BY 4.0. Data "not yet publicly released"; on request to researchers under an agreement                                                   | No data to use. The best raw source if it is ever opened                             |
| Politecnico / Comune digital twin ([article](https://www.polito.it/node/14651), search summary only)                            | Point cloud of the city made with the Comune                                                                                                                                        | Not stated                                                                                                                                             | No public download found                                                                                                                          | No                                                                                   |
| [Sketchfab](https://sketchfab.com)                                                                                              | Own search, 5 queries, first 24 results each                                                                                                                                        | Nothing recognisable as a Santa Rita block of flats. "Torino Santa Rita" gave no result. One model is called "Turin Olympico2" (not opened)            | That one: no licence shown, not downloadable                                                                                                      | No                                                                                   |
| CGTrader, TurboSquid, 3D Warehouse                                                                                              | Web search only                                                                                                                                                                     | Only central monuments came up (Palazzo Carignano, Palazzo Madama, Palazzo del Lavoro)                                                                 | Not checked                                                                                                                                       | Nothing to use. Weak check, see the last section                                     |
| GitHub: [torino-isometric](https://github.com/LoriHubGit/torino-isometric)                                                      | Whole city in the browser, about 118,000 buildings with shape and height from the City's technical map. Its readme says the windows of ordinary buildings are placed by the program | The readme says the whole municipality                                                                                                                 | Code MIT. Data apart: ODbL (OSM), CC BY 4.0 (City, Region), timetable non-commercial                                                              | No facades to take. Useful as proof that open heights exist: go to the original data |
| Zenodo                                                                                                                          | Two queries; the first 12 of 35 results read                                                                                                                                        | Nothing on buildings of Turin                                                                                                                          | -                                                                                                                                                 | No                                                                                   |
| [awesome-citygml](https://github.com/OloOcki/awesome-citygml)                                                                   | List of open 3D city models                                                                                                                                                         | No line on Turin, Piedmont or Italy                                                                                                                    | -                                                                                                                                                 | No                                                                                   |
| [aperto.comune.torino.it](https://aperto.comune.torino.it)                                                                      | Open data of the Comune; searched for "edifici"                                                                                                                                     | 5 datasets, none 3D and none on facades                                                                                                                | CC BY                                                                                                                                             | No                                                                                   |
| Geoportale of the Comune                                                                                                        | Technical map                                                                                                                                                                       | Could not be opened                                                                                                                                    | Not read on the site; torino-isometric gives CC BY 4.0 for City data                                                                              | Footprints and heights, once the licence is read on the site                         |
| BDTRE, Regione Piemonte ([2026 edition](https://www.regione.piemonte.it/web/node/22863))                                        | Topographic database with a buildings class                                                                                                                                         | Regional, so presumably yes; the Turin sheet was not opened                                                                                            | [2015 edition CC BY 2.5](https://wiki.openstreetmap.org/wiki/Piemonte/BDTRE-2015); CC BY 4.0 on another BDTRE record (both from search summaries) | Volumes at most, after reading the licence of the edition. No facades found in it    |
| OpenStreetMap `building:part`                                                                                                   | Query on 45.030-45.056 N, 7.625-7.665 E                                                                                                                                             | 13 parts, with levels and a few roof materials. Of 3,519 buildings: 2,133 have levels, 877 roof shape, 79 colour, 52 material, 23 height, 4 start date | ODbL                                                                                                                                              | Yes, as now. Volumes and a few colours, no facades                                   |

## 2. Archives, theses and photographs

### Useful

- **C. De Marco, _Edilizia residenziale sociale nel secondo Novecento a Torino_**, Politecnico di Torino, 2021-22
  ([PDF, 35 MB](https://anatomiaurbana.polito.it/tesi/DeMarco.pdf)). Text searched for Santa Rita, pictures seen.
  - Pages 94-98, **Quartiere Sebastopoli** (INA-Casa, 1958-59, group led by Carlo Mollino): towers and five-storey rows in
    via Castelgomberto; photos of 1959, the 1960s-70s and 2022, one flat plan.
  - Pages 123-128, **Condominio Pitagora** (1969-74, Co.Ar.): front, courtyard side, details, flat plans.
  - Page 162, **Helios complex** (corso Sebastopoli / via Guido Reni): original klinker tiles replaced with slightly larger
    porcelain stoneware tiles.
  - No licence found in the text: looked at only. Its aerial views are Google Maps images: do not use them.
- **_Beni culturali ambientali nel Comune di Torino_ (1984), Quartiere 11 S. Rita**, on MuseoTorino, printed pages 469-477
  ([first page](https://www.museotorino.it/resources/pdf/books/151/files/assets/common/downloads/page0473.pdf), then `page0476` to
  `page0481`). Short entries with address, type and period, useful for dating. Only the text was read, and it describes almost
  no facade. No licence seen: looked at only.
- **[Ingenio, 18 October 2022](https://www.ingenio-web.it/articoli/rifacimento-dei-balconi-con-riqualificazione-energetica-a-torino-con-gras-calce/)** on
  "Sebastopoli 295": four buildings of the late 1960s, 35,000-40,000 m² of facade redone with external insulation and ventilated
  stoneware cladding. **Photos older than this work show the wrong facade.** The contractor (Secap) and the road match the Helios
  complex above; that they are the same place is likely, not proved.

### The theses named in the request

All six are public on webthesis, CC BY-NC-ND 3.0: facts may be noted, no picture or drawing may be reused or adapted.

| Thesis                                             | Subject                                                                      | For Santa Rita facades                                                                       |
| -------------------------------------------------- | ---------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| [27592](https://webthesis.biblio.polito.it/27592/) | Open spaces of religious buildings; Santa Rita according to search summaries | Not about housing. PDF (78 MB) not opened                                                    |
| [14150](https://webthesis.biblio.polito.it/14150/) | "Oltre il quartiere Santa Rita", metro line 2 and green spaces               | On the district, at urban scale. PDF (184 MB) not opened: may hold street photos             |
| [32345](https://webthesis.biblio.polito.it/32345/) | Retrofit of an ATC public housing block in Turin                             | The abstract does not say where. PDF not opened                                              |
| [9952](https://webthesis.biblio.polito.it/9952/)   | Piazza Respighi, 1945-80                                                     | Another district (Barriera di Milano). Good on how ordinary blocks of those years were built |
| [11736](https://webthesis.biblio.polito.it/11736/) | Former Viberti area                                                          | Another district (Pozzo Strada)                                                              |
| [19047](https://webthesis.biblio.polito.it/19047/) | ATC block of 1910                                                            | Another district (Vanchiglia)                                                                |

### Worth a visit or a request

- [Thesis 3060](https://webthesis.biblio.polito.it/3060/): growth of exactly this area (corso Cosenza, Sebastopoli, Siracusa,
  Unione Sovietica), two case studies. Only the abstracts are online.
- [Thesis 3599](https://webthesis.biblio.polito.it/3599/): the demolished La Grangia farm and the new building in its place. No full text online.
- C. Benedetti, _Il patrimonio edilizio torinese degli anni Cinquanta e Sessanta_
  ([PDF, 40 MB](https://anatomiaurbana.polito.it/tesi/Benedetti.pdf)): the right period, not opened because of the download limit. **Read this next.**
- Politecnico archive, F. Dolza papers: a search summary mentions elevations and plans of a tower house of the Sebastopoli quarter, 1958. These would be the only real elevations found. The file on iris.polito.it refused the download.
- [Anatomia Urbana](https://anatomiaurbana.polito.it/beni.html) (Politecnico and Comune, for the new PRG): the section on residential
  buildings is still "in compilazione".
- Wikimedia Commons: many files on the church; one Gabinio view is titled "Panorama verso nord est dal campanile della chiesa di Santa
  Rita da Cascia" (084B9). Titles only, pictures and licences not checked.

## 3. What could not be checked

- **Geoportale of the Comune**, and so the PRG sheets: the connection failed twice. It was not forced.
- **iris.polito.it** answered 403; left alone.
- **3D Warehouse, CGTrader, TurboSquid**: not searched on their own sites. A paid model could exist.
- **GitHub**: two of four queries hit the rate limit. **Hugging Face**: dataset names only, apart from Turin3D.
- **MuseoTorino**: the two search addresses tried did not work, so single building sheets were not searched.
- **digit.biblio.polito.it**: seen only through web search; the record of the 1984 volumes did not answer.
- **Archivio Edilizio of the Comune**: not searched. It is the natural place for the original elevations of each building.
- **Stamperia Artistica Nazionale**, corso Siracusa 37 (1959-60): a search summary says flats replaced it in 2010; the sheet
  (IN_139) did not download, so it is not in the JSON.
