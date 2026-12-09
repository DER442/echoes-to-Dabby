"""Event timeline + playback clock.

The scheduler never sleeps: whoever owns the audio clock calls poll(clock.now()).
In the real app the time source should be the audio stream's sample counter;
PlaybackClock accepts any monotonic callable so it can be swapped."""
from dataclasses import dataclass
from bisect import bisect_left
import time as _time

NOTE_OFF, PEDAL, NOTE_ON = 0, 1, 2   # ordering at identical timestamps

@dataclass(frozen=True)
class Event:
    time: float
    priority: int
    kind: str            # "note_on" | "note_off" | "pedal"
    pitch: int = 0
    velocity: int = 0    # velocity, or pedal value
    note: object = None

class PlaybackClock:
    def __init__(self, time_source=_time.perf_counter):
        self._src = time_source
        self._base_song = 0.0
        self._base_real = None
        self.speed = 1.0
        self.playing = False

    def now(self) -> float:
        if not self.playing:
            return self._base_song
        return self._base_song + (self._src() - self._base_real) * self.speed

    def play(self):
        if not self.playing:
            self._base_real = self._src(); self.playing = True

    def pause(self):
        self._base_song = self.now(); self.playing = False

    def stop(self):
        self._base_song = 0.0; self.playing = False

    def seek(self, t):
        self._base_song = t
        if self.playing:
            self._base_real = self._src()

    def set_speed(self, s):
        self._base_song = self.now()
        if self.playing:
            self._base_real = self._src()
        self.speed = s

class MidiScheduler:
    def __init__(self, parsed):
        ev = []
        for n in parsed.notes:
            ev.append(Event(n.start, NOTE_ON, "note_on", n.pitch, n.velocity, n))
            ev.append(Event(n.end, NOTE_OFF, "note_off", n.pitch, 0, n))
        for p in parsed.pedals:
            ev.append(Event(p.time, PEDAL, "pedal", 0, p.value))
        ev.sort(key=lambda e: (e.time, e.priority, e.pitch))
        self.events = ev
        self._times = [e.time for e in ev]
        self._cursor = 0
        self.duration = parsed.duration

    def events_between(self, t0, t1):
        """Events with t0 <= time < t1 (stateless; for animation look-ahead)."""
        return self.events[bisect_left(self._times, t0):bisect_left(self._times, t1)]

    def seek(self, t):
        self._cursor = bisect_left(self._times, t)

    def poll(self, t):
        """Return every not-yet-delivered event with time <= t, exactly once."""
        end = bisect_left(self._times, t)
        # include events exactly at t
        while end < len(self._times) and self._times[end] <= t:
            end += 1
        out = self.events[self._cursor:end]
        self._cursor = max(self._cursor, end)
        return out

    @property
    def finished(self):
        return self._cursor >= len(self.events)
