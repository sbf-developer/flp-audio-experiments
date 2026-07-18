"""FL Studio factory sample paths for the dark phonk project."""

from __future__ import annotations

FACTORY = r"%FLStudioFactoryData%\Data\Patches\Packs"

# Real phonk one-shots from the factory Phonk pack + Drums pack.
SOUNDS: dict[str, str] = {
    # Drums
    "kick":      rf"{FACTORY}\Phonk\Slay\MEATY DROP KICK.wav",
    "kick2":     rf"{FACTORY}\Phonk\phonk mano\Kick Mano 2.wav",
    "snare":     rf"{FACTORY}\Phonk\phonk mano\Snare Mano.wav",
    "clap":      rf"{FACTORY}\Phonk\phonk mano\Clap Mano.wav",
    "hat":       rf"{FACTORY}\Drums\Hats\909 CH 1.wav",
    "ohat":      rf"{FACTORY}\Drums\Hats\909 OH.wav",
    "perc":      rf"{FACTORY}\Phonk\Life in Rio\Rio Perc 1.wav",
    "crash":     rf"{FACTORY}\Phonk\phonk mano\Crash Mano.wav",
    "impact":    rf"{FACTORY}\Phonk\Phonk song\[S] IMPACT 1.wav",
    # Bass / 808
    "bass808":   rf"{FACTORY}\Phonk\phonk mano\808 (2).wav",
    "reese":     rf"{FACTORY}\Phonk\Slay\IX - Phonk Reese Bass 03.wav",
    # Lead
    "cowbell":   rf"{FACTORY}\Phonk\phonk mano\!K - Cowbell (2).wav",
    "cowbell2":  rf"{FACTORY}\Phonk\Life in Rio\$B-COWBELLS (16).wav",
    # Vocals
    "vocal":     rf"{FACTORY}\Phonk\Slay\[BRAZ PHONK V.1] VOCAL (15).wav",
    "vocal2":    rf"{FACTORY}\Phonk\Slay\[BRAZ PHONK V.1] VOCAL (26).wav",
    "voxloop":   rf"{FACTORY}\Phonk\Slay\DeboraVox Vocal Loop 130 BPM [D#].wav",
}

# Channel layout (FL channel index -> sound key).
CHANNELS: dict[int, str] = {
    0: "kick",
    1: "snare",
    2: "hat",
    3: "bass808",
    4: "cowbell",
    5: "vocal",
    6: "perc",
    7: "crash",
}


def path_for(key: str) -> str:
    if key in SOUNDS:
        return SOUNDS[key]
    if key.startswith("%"):
        return key
    raise KeyError(f"Unknown sound {key!r}. Options: {', '.join(sorted(SOUNDS))}")


def channel_paths() -> dict[int, str]:
    return {idx: path_for(key) for idx, key in CHANNELS.items()}


def verify_on_disk(token: str, fl_root: str = r"C:\Program Files\Image-Line\FL Studio 2024") -> bool:
    from pathlib import Path
    if token.startswith(r"%FLStudioFactoryData%"):
        rel = token.replace(r"%FLStudioFactoryData%", "").lstrip("\\/")
        return (Path(fl_root) / rel.replace("\\", "/")).exists()
    return Path(token).exists()
