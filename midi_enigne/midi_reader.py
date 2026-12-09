"""Load a standard MIDI file from disk."""
import mido

class MidiReadError(Exception):
    pass

def read_midi(path) -> mido.MidiFile:
    try:
        mid = mido.MidiFile(str(path))
    except Exception as e:  # mido raises many types
        raise MidiReadError(f"Cannot read MIDI file {path}: {e}") from e
    if mid.type == 2:
        raise MidiReadError("Type-2 (asynchronous) MIDI files are not supported")
    if mid.ticks_per_beat <= 0:
        raise MidiReadError("SMPTE-timed MIDI files are not supported")
    return mid
