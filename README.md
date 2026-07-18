# alien — FL Studio FLP generator

Programmatically generates a dark, "whitearmor"-style phonk track as an FL Studio
`.flp` project by patching a base template at the binary/event level (manual TLV
parsing with `struct`, no PyFLP dependency at runtime).

## Run

```bash
pip install -r requirements.txt
python gen.py
```

Writes `output/dark_phonk.flp` (mirrored to `output/alien.flp`). Open either in
FL Studio to play the track.

## Layout

- `gen.py` — CLI entry point.
- `generate_alien_flp.py` — FLP reader/writer: note remapping, sample repointing,
  mixer rerouting, missing-plugin stripping, channel pruning, playlist clip building.
- `phonk_song.py` — musical composition (chord progression, lead, bass, drums, arrangement).
- `fl_sounds.py` — factory sample path helpers.
- `pyflp_compat.py` — small compat shim.
- `templates/` — base `.flp` template patched at build time.
- `output/` — generated `.flp` files.
- `samples/` — local sample scratch space.
