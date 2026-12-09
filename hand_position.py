"""Palm-position timeline (metres along the keyboard) from a fingering."""
from dataclasses import dataclass
from bisect import bisect_right
from midi_engine.note_mapper import key_x

# lateral offset of each fingertip from palm centre for a RIGHT hand (m)
FINGER_LATERAL = {1: -0.045, 2: -0.022, 3: 0.0, 4: 0.020, 5: 0.040}
PREP_WINDOW = 0.25   # seconds the hand takes to travel before the next chord

def palm_x(pitches, fingers, hand):
    s = 1 if hand == "R" else -1
    return sum(key_x(p) - s * FINGER_LATERAL[f] for p, f in zip(pitches, fingers)) / len(pitches)

@dataclass
class HandTimeline:
    times: list
    xs: list

    def position_at(self, t):
        if not self.times:
            return 0.0
        i = bisect_right(self.times, t) - 1
        if i < 0:
            return self.xs[0]
        if i + 1 >= len(self.times):
            return self.xs[i]
        t0, t1 = self.times[i], self.times[i + 1]
        start = max(t0, t1 - PREP_WINDOW)
        if t <= start:
            return self.xs[i]
        u = min(1.0, (t - start) / (t1 - start))
        u = u * u * (3 - 2 * u)
        return self.xs[i] + (self.xs[i + 1] - self.xs[i]) * u
