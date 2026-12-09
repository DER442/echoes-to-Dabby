"""NCW handling.

NCW is Native Instruments' proprietary compressed format. This module does NOT
decode it. It identifies NCW inputs and locates the audio you exported from
Kontakt (or another legitimate tool) so the rest of the pipeline can use it."""
import pathlib

AUDIO_EXTS = (".wav", ".flac")

class NCWUnsupportedError(Exception):
    pass

def find_exported_audio(ncw_path):
    p = pathlib.Path(ncw_path)
    for ext in AUDIO_EXTS:
        for cand in (p.with_suffix(ext), p.parent / "exported" / (p.stem + ext)):
            if cand.exists():
                return cand
    return None

def load_ncw(path):
    """Return the path of a decodable audio file for `path`, or raise with instructions."""
    p = pathlib.Path(path)
    if p.suffix.lower() != ".ncw":
        return p
    found = find_exported_audio(p)
    if found:
        return found
    raise NCWUnsupportedError(
        f"{p.name} is a proprietary NCW file and no exported WAV/FLAC was found next to it "
        f"or in ./exported/. Export the instrument's samples from Kontakt (or use a "
        f"decoder whose licence you have verified) and place '{p.stem}.wav' alongside it.")
