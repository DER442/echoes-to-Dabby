"""Turn a MidiFile into notes, pedal events, tempo map and time signatures
with tempo-accurate times in seconds."""
from dataclasses import dataclass, field
from bisect import bisect_right
import pathlib
from config import DEFAULT_TEMPO_US
from midi_engine.midi_reader import read_midi

@dataclass(frozen=True)
class Note:
    start: float
    end: float
    pitch: int
    velocity: int
    track: int
    channel: int
    start_tick: int
    end_tick: int

@dataclass(frozen=True)
class PedalEvent:
    time: float
    value: int          # CC64 0..127, >=64 is down

@dataclass(frozen=True)
class TempoEvent:
    time: float
    tick: int
    bpm: float

@dataclass(frozen=True)
class TimeSignature:
    time: float
    numerator: int
    denominator: int

@dataclass
class ParsedMidi:
    title: str
    ticks_per_beat: int
    notes: list
    pedals: list
    tempos: list
    time_signatures: list
    duration: float
    track_names: list = field(default_factory=list)

class TempoMap:
    def __init__(self, changes, tpb):
        """changes: iterable of (tick, tempo_us)."""
        pts = {0: DEFAULT_TEMPO_US}
        for tick, us in sorted(changes):
            pts[tick] = us          # later change at same tick wins
        self.ticks = sorted(pts)
        self.tempos = [pts[t] for t in self.ticks]
        self.tpb = tpb
        self.secs = [0.0]
        for i in range(1, len(self.ticks)):
            dt = self.ticks[i] - self.ticks[i - 1]
            self.secs.append(self.secs[-1] + dt * self.tempos[i - 1] / 1e6 / tpb)

    def to_seconds(self, tick: int) -> float:
        i = bisect_right(self.ticks, tick) - 1
        return self.secs[i] + (tick - self.ticks[i]) * self.tempos[i] / 1e6 / self.tpb

def parse_midi(path_or_mid, skip_percussion=True) -> ParsedMidi:
    mid = read_midi(path_or_mid) if not hasattr(path_or_mid, "tracks") else path_or_mid
    tpb = mid.ticks_per_beat
    tempo_changes, sigs_raw, pedals_raw, track_names = [], [], [], []
    raw_notes = []   # (start_tick, end_tick, pitch, vel, track, channel)
    max_tick = 0
    for ti, track in enumerate(mid.tracks):
        tick, open_notes, name = 0, {}, None
        for msg in track:
            tick += msg.time
            if msg.type == "set_tempo":
                tempo_changes.append((tick, msg.tempo))
            elif msg.type == "time_signature":
                sigs_raw.append((tick, msg.numerator, msg.denominator))
            elif msg.type == "track_name" and name is None:
                name = msg.name
            elif msg.type == "control_change" and msg.control == 64:
                pedals_raw.append((tick, msg.value, msg.channel))
            elif msg.type == "note_on" and msg.velocity > 0:
                if skip_percussion and msg.channel == 9:
                    continue
                open_notes.setdefault((msg.channel, msg.note), []).append((tick, msg.velocity))
            elif msg.type in ("note_off", "note_on"):
                if skip_percussion and msg.channel == 9:
                    continue
                stack = open_notes.get((msg.channel, msg.note))
                if stack:
                    st, vel = stack.pop(0)   # FIFO pairing
                    raw_notes.append((st, tick, msg.note, vel, ti, msg.channel))
        for (ch, pitch), stack in open_notes.items():   # unterminated notes
            for st, vel in stack:
                raw_notes.append((st, tick, pitch, vel, ti, ch))
        track_names.append(name or f"Track {ti}")
        max_tick = max(max_tick, tick)
    tm = TempoMap(tempo_changes, tpb)
    notes = sorted(
        (Note(tm.to_seconds(s), tm.to_seconds(e), p, v, t, c, s, e)
         for s, e, p, v, t, c in raw_notes),
        key=lambda n: (n.start, n.pitch))
    pedals = sorted((PedalEvent(tm.to_seconds(t), v) for t, v, _ in pedals_raw), key=lambda p: p.time)
    tempos = [TempoEvent(tm.to_seconds(t), t, 6e7 / us) for t, us in zip(tm.ticks, tm.tempos)]
    sigs = [TimeSignature(tm.to_seconds(t), n, 2 ** d) for t, n, d in sorted(sigs_raw)]
    duration = max([tm.to_seconds(max_tick)] + [n.end for n in notes])
    title = track_names[0] if track_names and not track_names[0].startswith("Track ") else \
        pathlib.Path(str(path_or_mid)).stem if isinstance(path_or_mid, (str, pathlib.Path)) else "Untitled"
    return ParsedMidi(title, tpb, notes, pedals, tempos, sigs, duration, track_names)
