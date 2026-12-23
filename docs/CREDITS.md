# Data credits and licences

| Data | Source | Licence | Where it is used |
|---|---|---|---|
| Roads, buildings, areas, trams, stops, shops, trees, landmarks | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) | [ODbL](https://opendatacommons.org/licenses/odbl/) | `tools/fetch_osm.py`, `tools/build_map.py` → `data/torino.json`; `tools/street_scene.py` → `data/santa_rita_street_scene.json`, `unreal/import/santa_rita_scatter.json` |
| Building heights (real eaves height within the City of Turin) | Arpa Piemonte - Geoportale, "Edifici 3D 2017" | [CC BY 2.5 Italia](http://webgis.arpa.piemonte.it/w-metadoc/_Licenze/Licenza_map_service.pdf) | `tools/fetch_heights.py` → number of levels in `data/torino.json` |
| Photographic textures: [asphalt_04](https://polyhaven.com/a/asphalt_04), [asphalt_06](https://polyhaven.com/a/asphalt_06), [bark_brown_02](https://polyhaven.com/a/bark_brown_02), [bark_platanus](https://polyhaven.com/a/bark_platanus), [brick_wall_006](https://polyhaven.com/a/brick_wall_006), [clay_roof_tiles_02](https://polyhaven.com/a/clay_roof_tiles_02), [concrete_wall_008](https://polyhaven.com/a/concrete_wall_008), [granite_tile_03](https://polyhaven.com/a/granite_tile_03), [grass_ground](https://polyhaven.com/a/grass_ground), [gravel_floor](https://polyhaven.com/a/gravel_floor), [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall), [patterned_cobblestone](https://polyhaven.com/a/patterned_cobblestone), [roof_slates_03](https://polyhaven.com/a/roof_slates_03), [rough_block_wall](https://polyhaven.com/a/rough_block_wall), [sandstone_blocks_08](https://polyhaven.com/a/sandstone_blocks_08), [tarred_gravel](https://polyhaven.com/a/tarred_gravel), [wood_planks](https://polyhaven.com/a/wood_planks) | [Poly Haven](https://polyhaven.com) | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | recoloured by `art/tools/build_textures.py` → `art/textures/` |
| Facts on the Santuario di Santa Rita (architect, dates, height of the bell tower) | [Italian Wikipedia](https://it.wikipedia.org/wiki/Chiesa_di_Santa_Rita_(Torino)) | CC BY-SA 4.0 | `art/tools/build_santuario.py` |
| Aerial photos of the gardens, looked at for the position of the trees (not copied into the project) | Regione Piemonte, Ortofoto 2010; Geoportale Nazionale, ortofoto 2012 | 2012: the service states no conditions of use; 2010: none stated | `art/tools/build_tina_anselmi.py`, `build_san_marino_11.py` |
| Photos of Turin, looked at as references (not copied into the project; list in `art/refs/README.md`) | [Panoramax](https://panoramax.fr) and [Wikimedia Commons](https://commons.wikimedia.org) contributors | see each photo | shapes and colours of the models in `art/` |

`data/torino.json` is a derivative work of this data: it stays under ODbL and the Arpa Piemonte attribution must be shown.
In the game the attribution appears on the title screen and in the HUD.

When a source is added (textures, 3D models, terrain models), add a row here.
