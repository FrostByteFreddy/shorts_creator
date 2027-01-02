# Real material without accounts

`./studio find` and `./studio get` (help: `./studio get`) bring it into `videos/ID/material/` with source and licence in `sources.json` and `credits.txt`. Photos and recordings are not committed, maps are. ALWAYS ask the user before loading anything from a source that is not on the list.

| For | Source | Licence | Built in |
|---|---|---|---|
| Water, canals, coast, roads, places | OpenStreetMap (Overpass) | ODbL, name it | `get map` |
| Land, states, countries | Natural Earth | public domain | `get world` |
| Ground from above | USGS (USA), NASA Blue Marble (rest, coarse) | public domain | `get satellite` |
| Photos, old plans, documents | Wikimedia Commons, holds much of the Library of Congress | shown per file | `find photo`, `get photo` |
| Old radio, speeches, NASA, pilots | Wikimedia Commons; by hand: archive.org, nasa.gov/audio, archives.gov | per file | `find audio`, `get audio` |
| Noises | BigSoundBank | CC0 | `scripts/get_sounds.py` |
| Textures, 3D things | Poly Haven, ambientCG | CC0 | `scripts/get_assets.sh` |
| Numbers | Our World in Data, World Bank, Wikidata | CC BY, CC0 | not yet |
| Cutting people out of photos, depth for a still photo | rembg, Depth Anything V2 Small | MIT, Apache 2.0, on this PC | not yet |

## Original recordings, like the radio calls in LEMMiNO's film about Flight 370
- They come from official reports and archives. Works of the US government are free: NASA, FAA and NTSB releases, Coast Guard, presidents. Recordings of companies, TV stations and live-listening sites are NOT, even when everybody uses them. Other films are never a source.
- First question for every mystery: was anything recorded that day? Look in the official report and on archive.org.
- None exists? Then nobody may get the impression it does. Two honest ways: a real quote read by another voice, with the words "read from the report", or no voice at all. NEVER invent a call and make it crackle.

## Honest labels
A photo shows what it shows. The neighbour's mine is called the neighbour's mine. In the picture: a small line bottom left with what, where, when.
