"""Generate a full dark phonk FL Studio project from the phonk mano demo."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

from phonk_song import ARRANGEMENT, PATTERNS, BAR
from phonk_song import COW, KICK, CLAP, SNARE, PERC, CRASH, HAT, BASS, VOX

# Channels that actually play notes — routed straight to master.
CHANNELS_USED = {COW, KICK, CLAP, SNARE, PERC, CRASH, HAT, BASS, VOX}

ROOT = Path(__file__).resolve().parent
TEMPLATE = Path(r"C:\Program Files\Image-Line\FL Studio 2024\Data\Patches\Packs\Phonk\phonk mano\phonk mano.flp")
OUTPUT = ROOT / "output" / "dark_phonk.flp"

NOTES_EVENT_ID = 208 + 16          # PatternID.Notes
PLAYLIST_EVENT_ID = 208 + 25       # ArrangementID.Playlist
NEW_PAT_EVENT_ID = 64 + 1          # PatternID.New
NEW_CHAN_EVENT_ID = 64             # ChannelID.New
SAMPLE_PATH_EVENT_ID = 196         # ChannelID.SamplePath
ROUTED_TO_EVENT_ID = 22            # ChannelID.RoutedTo (I8: mixer insert index)
PLUGIN_NAME_EVENT_ID = 203         # ChannelID/PluginID.Name (TEXT+11, UTF-16 LE)
PLUGIN_STATE_EVENT_ID = 213        # PluginID.New state (DATA+5, holds VST path as UTF-8)

# Third-party VSTs referenced by the phonk mano template that are NOT installed
# here. We strip every instance so FL Studio loads the project cleanly with zero
# "missing plugin" warnings and no broken mixer-insert FX chains.
MISSING_PLUGINS = (
    "Serum", "VU Meter", "Ozone", "CamelCrusher", "OTT",
    "Radiator", "Kickstart", "Valhalla",
)

PATTERN_BASE = 20480

# Factory sample roots that ship with FL Studio (confirmed on disk).
FACTORY_PHONK_MANO = r"C:\Program Files\Image-Line\FL Studio 2024\Data\Patches\Packs\Phonk\phonk mano"
FACTORY_LEGACY = r"C:\Program Files\Image-Line\FL Studio 2024\Data\Patches\Packs\Legacy\Instruments"

# --- New sound design: dreamy whitearmor-style palette -----------------------
# Drums keep their phonk one-shots; the lead/vocal/bass channels are repointed
# to sustained factory pads/choirs/808 so the track sounds dreamy and nothing
# shows up red ("missing sample") in FL Studio.
def _phonk(name: str) -> str:
    return f"{FACTORY_PHONK_MANO}\\{name}"

def _legacy(sub: str, name: str) -> str:
    return f"{FACTORY_LEGACY}\\{sub}\\{name}"

# Dreamy lead pad (played by the cowbell channel) and choir (vocal channel).
LEAD_PAD   = _legacy("Pads",   "PAD_Fantasy_C3.wav")
CHOIR_PAD  = _legacy("Choirs", "CHR_Dream_C6.wav")
CHORD_PAD  = _legacy("Pads",   "PAD_LeanS_C3.wav")
STRING_PAD = _legacy("Strings","STR_Harpsy_C4.wav")
SUB_808    = _phonk("808 (2).wav")

# Keyword -> factory sample. Applied to EVERY channel by name, so no channel
# is left pointing at a missing producer-path (no red channels).
def _sample_for_name(name: str) -> str:
    n = name.lower()
    if "cowbell" in n: return LEAD_PAD        # the dreamy lead
    if "kick"  in n: return _phonk("Kick Mano 2.wav")
    if "clap"  in n: return _phonk("Clap Mano.wav")
    if "snare fill" in n or "fill" in n: return _phonk("Snare Fill Mano.wav")
    if "snare" in n: return _phonk("Snare Mano.wav")
    if "crash" in n: return _phonk("Crash Mano.wav")
    if "fx"    in n: return _phonk("FX Mano.wav")
    if "808"   in n or "bass" in n or "sub" in n: return SUB_808
    if "vocal" in n or "acapella" in n: return CHOIR_PAD
    if "valhalla" in n: return _legacy("Pads", "PAD_VintageBell.wav")
    return CHORD_PAD                            # Ab minor, Balance, Kordhell, etc.

# phonk mano uses 32-byte (pre-FL21) playlist items; match that exactly.
PLAYLIST_ITEM = struct.Struct("<I H H I H H 2s H 4s I I")
ITEM_FLAGS = 0x8040
ITEM_U1 = b"\x78\x00"          # (120, 0)
ITEM_U2 = b"@d\x80\x80"        # (64, 100, 128, 128)

NOTE_STRUCT = struct.Struct("<iHH iHH b B b b b b b b")


@dataclass(frozen=True)
class Note:
    position: int = 0
    flags: int = 16384            # 0x4000; do NOT set bit 0x0008 (Slide) — slide notes don't trigger
    rack_channel: int = 0
    length: int = 192
    key: int = 60
    group: int = 0
    fine_pitch: int = 120
    release: int = 64
    midi_channel: int = -128      # 0x80, matches the template's notes
    pan: int = 64
    velocity: int = 100
    mod_x: int = -128
    mod_y: int = -128

    def pack(self) -> bytes:
        return NOTE_STRUCT.pack(
            self.position, self.flags, self.rack_channel, self.length,
            self.key, self.group, self.fine_pitch, 0, self.release,
            self.midi_channel, self.pan, self.velocity, self.mod_x, self.mod_y,
        )


def _read_varint(data: bytes, pos: int) -> tuple[int, int]:
    size = 0
    shift = 0
    while pos < len(data):
        byte = data[pos]
        pos += 1
        size |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            break
        shift += 7
    return size, pos


def _write_varint(size: int) -> bytes:
    out = bytearray()
    while True:
        byte = size & 0x7F
        size >>= 7
        if size:
            byte |= 0x80
        out.append(byte)
        if not size:
            break
    return bytes(out)


def _parse_events(data: bytes) -> list[tuple[int, bytes]]:
    pos = 0
    events: list[tuple[int, bytes]] = []
    while pos < len(data):
        event_id = data[pos]
        pos += 1
        if event_id <= 63:
            payload = data[pos:pos + 1]
            pos += 1
        elif event_id <= 127:
            payload = data[pos:pos + 2]
            pos += 2
        elif event_id <= 191:
            payload = data[pos:pos + 4]
            pos += 4
        else:
            length, pos = _read_varint(data, pos)
            payload = data[pos:pos + length]
            pos += length
        events.append((event_id, payload))
    return events


def _build_events(events: list[tuple[int, bytes]]) -> bytes:
    out = bytearray()
    for event_id, payload in events:
        out.append(event_id)
        if event_id <= 63:
            out.extend(payload[:1])
        elif event_id <= 127:
            out.extend(payload[:2])
        elif event_id <= 191:
            out.extend(payload[:4])
        else:
            out.extend(_write_varint(len(payload)))
            out.extend(payload)
    return bytes(out)


def _read_flp(path: Path) -> tuple[bytes, list[tuple[int, bytes]]]:
    raw = path.read_bytes()
    if raw[:4] != b"FLhd":
        raise ValueError(f"{path} is not an FLP file")
    header = raw[:14]
    if raw[14:18] != b"FLdt":
        raise ValueError(f"{path} is missing FLdt chunk")
    return header, _parse_events(raw[22:])


def _write_flp(path: Path, header: bytes, events: list[tuple[int, bytes]]) -> None:
    payload = _build_events(events)
    out = bytearray(header)
    out.extend(b"FLdt")
    out.extend(struct.pack("<I", len(payload)))
    out.extend(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out)


def _build_clip(pattern: int, start_bar: int, length_bars: int, track: int) -> bytes:
    """32-byte pattern clip matching the phonk mano base format.

    FL Studio identifies a playlist clip as a *pattern* clip when the item_index
    field holds PATTERN_BASE (0x5000) + pattern_number. A bare small integer there
    is interpreted as an audio-clip index, which is why earlier clips produced no
    sound (FL tried to play non-existent audio clips instead of our patterns).
    """
    length = length_bars * BAR
    return PLAYLIST_ITEM.pack(
        start_bar * BAR,     # position
        PATTERN_BASE,        # pattern_base marker (0x5000)
        PATTERN_BASE + pattern,  # item_index = 0x5000 + pattern_number
        length,              # length
        500 - track,         # track_rvidx (reversed)
        0,                   # group
        ITEM_U1,             # _u1
        ITEM_FLAGS,          # item_flags
        ITEM_U2,             # _u2
        0,                   # start_offset (0 for pattern clips)
        length,              # end_offset (holds the length for pattern clips)
    )


def _replace_pattern_notes(events: list[tuple[int, bytes]], pattern_notes: dict[int, bytes]) -> None:
    """Replace the Notes (224) payload that follows each pattern's first NewPat event.

    The phonk mano base stores patterns 1-6 once each (NewPat + Notes), then repeats
    the NewPat markers without notes. We replace the notes following the FIRST
    occurrence of each pattern number we care about; any other patterns get cleared.
    """
    seen: set[int] = set()
    current_pattern: int | None = None
    for index, (event_id, _payload) in enumerate(events):
        if event_id == NEW_PAT_EVENT_ID:
            current_pattern = struct.unpack("<H", _payload)[0]
        elif event_id == NOTES_EVENT_ID and current_pattern is not None:
            pat = current_pattern
            current_pattern = None
            if pat in pattern_notes and pat not in seen:
                seen.add(pat)
                events[index] = (event_id, pattern_notes[pat])
            elif pat not in seen:
                # Clear patterns we don't use so stray notes don't play.
                seen.add(pat)
                events[index] = (event_id, b"")


def _replace_playlist(events: list[tuple[int, bytes]], playlist: bytes) -> None:
    for index, (event_id, _payload) in enumerate(events):
        if event_id == PLAYLIST_EVENT_ID:
            events[index] = (event_id, playlist)
            return
    raise RuntimeError("Playlist event not found in template")


def _encode_sample_path(path: str) -> bytes:
    """FL stores sample paths as UTF-16 LE with a trailing wide null."""
    return path.encode("utf-16-le") + b"\x00\x00"


def _repoint_all_samples(events: list[tuple[int, bytes]]) -> int:
    """Repoint EVERY Sampler channel at a valid factory sample, chosen by channel name.

    The phonk mano base points all channels at samples on the original producer's
    machine (G:\\, C:\\Users\\1\\…) — none exist here, so every channel loads as
    "missing sample" (red) and produces no audio. We give each channel a factory
    sample that exists on disk: drums keep their one-shots, the cowbell channel
    becomes a dreamy pad lead, vocal channels become choirs, bass → 808, and any
    other channel gets a sustained pad. Result: zero red channels.
    """
    current_chan: int | None = None
    current_name: str = ""
    replaced = 0
    for index, (event_id, payload) in enumerate(events):
        if event_id == NEW_CHAN_EVENT_ID:
            current_chan = struct.unpack("<H", payload)[0]
            current_name = ""
        elif event_id == PLUGIN_NAME_EVENT_ID and current_chan is not None:
            pp = payload[:-2] if payload.endswith(b"\x00\x00") else payload
            current_name = pp.decode("utf-16-le", "replace")
        elif event_id == SAMPLE_PATH_EVENT_ID and current_chan is not None:
            target = _sample_for_name(current_name)
            events[index] = (event_id, _encode_sample_path(target))
            replaced += 1
            current_chan = None
    return replaced


def _reroute_channels_to_master(events: list[tuple[int, bytes]], channels: set[int]) -> None:
    """Send each channel straight to the Master insert (0), bypassing insert FX chains.

    The phonk mano mixer routes channels through sub-mix inserts whose FX slots
    reference missing plugins (Serum/OTT/...). Those broken chains can block signal
    from ever reaching the master. Routing our channels directly to insert 0
    guarantees audio reaches the master output.
    """
    current_chan: int | None = None
    for index, (event_id, _payload) in enumerate(events):
        if event_id == NEW_CHAN_EVENT_ID:
            current_chan = struct.unpack("<H", _payload)[0]
        elif event_id == ROUTED_TO_EVENT_ID and current_chan is not None:
            chan = current_chan
            current_chan = None
            if chan in channels:
                events[index] = (event_id, struct.pack("<b", 0))


def _strip_missing_plugins(events: list[tuple[int, bytes]]) -> int:
    """Remove every instance of the missing third-party VSTs from the project.

    Mixer insert slots store a plugin as a Name (203, UTF-16 LE) + State (213, UTF-8
    VST path) pair. We drop any 203 whose name matches a missing plugin and any 213
    whose payload references a missing plugin path. Native FL plugins (Fruity Limiter,
    Soft Clipper, etc.) are built in and never match, so they are left intact.
    """
    removed = 0
    for index, (event_id, payload) in enumerate(events):
        if event_id == PLUGIN_NAME_EVENT_ID:
            pp = payload[:-2] if payload.endswith(b"\x00\x00") else payload
            name = pp.decode("utf-16-le", "replace")
            if any(m in name for m in MISSING_PLUGINS):
                events[index] = None  # type: ignore[assignment]
                removed += 1
        elif event_id == PLUGIN_STATE_EVENT_ID:
            if any(m.encode("utf-16-le") in payload or m.encode("utf-8") in payload
                   for m in MISSING_PLUGINS):
                events[index] = None  # type: ignore[assignment]
                removed += 1
    events[:] = [e for e in events if e is not None]
    return removed


# Channels to KEEP, in the order they should appear in the rack (become indices 0..N-1).
KEEP_CHANNELS = [COW, KICK, CLAP, SNARE, PERC, CRASH, HAT, BASS, VOX]


def _remap_notes(payload: bytes, remap: dict[int, int]) -> bytes:
    """Rewrite each note's rack_channel field via the index remap."""
    if not payload:
        return payload
    out = bytearray()
    for off in range(0, len(payload), NOTE_STRUCT.size):
        chunk = payload[off:off + NOTE_STRUCT.size]
        if len(chunk) < NOTE_STRUCT.size:
            out.extend(chunk)
            break
        pos, flags, rack, length, key, group, fp, u1, rel, mch, pan, vel, mx, my = NOTE_STRUCT.unpack(chunk)
        rack = remap.get(rack, rack)
        out.extend(NOTE_STRUCT.pack(pos, flags, rack, length, key, group, fp, u1, rel, mch, pan, vel, mx, my))
    return bytes(out)


def _prune_channels(events: list[tuple[int, bytes]], keep: list[int]) -> list[tuple[int, bytes]]:
    """Delete every channel block we don't use; reindex the kept ones to 0..N-1.

    Channel blocks and pattern blocks are interleaved, so we drop only a deleted
    channel's own child events (up to the next NewChan/NewPat) and keep all
    pattern/notes/playlist events. Note rack_channels are remapped to new indices.
    """
    remap = {old: new for new, old in enumerate(keep)}
    # Block boundaries: a channel block ends at the next channel, pattern, or playlist event.
    boundaries = (NEW_CHAN_EVENT_ID, NEW_PAT_EVENT_ID, PLAYLIST_EVENT_ID)
    result: list[tuple[int, bytes]] = []
    i = 0
    while i < len(events):
        eid, payload = events[i]
        if eid == NEW_CHAN_EVENT_ID:
            chan = struct.unpack("<H", payload)[0]
            if chan in remap:
                result.append((eid, struct.pack("<H", remap[chan])))
                i += 1
                while i < len(events) and events[i][0] not in boundaries:
                    result.append(events[i]); i += 1
            else:
                i += 1  # skip the deleted channel's child events
                while i < len(events) and events[i][0] not in boundaries:
                    i += 1
        elif eid == NOTES_EVENT_ID:
            result.append((eid, _remap_notes(payload, remap))); i += 1
        else:
            result.append(events[i]); i += 1
    return result


def build_project(template: Path, output: Path) -> None:
    header, events = _read_flp(template)

    pattern_notes: dict[int, bytes] = {}
    for pattern, note_items in PATTERNS.items():
        pattern_notes[pattern] = b"".join(n.to_note().pack() for n in note_items)

    _replace_pattern_notes(events, pattern_notes)

    repointed = _repoint_all_samples(events)
    print(f"Repointed {repointed} channel sample(s) to factory sounds")

    _reroute_channels_to_master(events, set(CHANNELS_USED))

    removed = _strip_missing_plugins(events)
    print(f"Stripped {removed} missing-plugin instance(s) from template")

    events = _prune_channels(events, KEEP_CHANNELS)
    # Patch FLhd.nChannels (bytes 10-12) to the kept channel count.
    header = bytearray(header)
    header[10:12] = struct.pack("<H", len(KEEP_CHANNELS))
    print(f"Pruned to {len(KEEP_CHANNELS)} channels")

    clips = b"".join(_build_clip(p, s, length, t) for (p, s, length, t) in ARRANGEMENT)
    _replace_playlist(events, clips)

    _write_flp(output, header, events)


def generate(output: Path = OUTPUT, template: Path = TEMPLATE) -> Path:
    build_project(template, output)
    # Keep a copy at output/alien.flp too, since that's the file often opened in the IDE.
    alias = output.parent / "alien.flp"
    if output != alias:
        alias.write_bytes(output.read_bytes())
    return output


if __name__ == "__main__":
    path = generate()
    print(f"Wrote {path} ({path.stat().st_size} bytes)")
    print("Open in FL Studio, SONG mode, press Play.")
