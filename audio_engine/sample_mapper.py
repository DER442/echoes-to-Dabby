"""Key/velocity -> sample zone lookup.

Zones come ONLY from an explicit JSON mapping (derived from the NKI or a verified
process). Nothing is guessed: uncovered notes raise MappingError.

{"zones":[{"file":"a.wav","root":60,"lo_key":58,"hi_key":62,"lo_vel":1,"hi_vel":127}]}"""
import json
from dataclasses import dataclass

class MappingError(Exception):
    pass

@dataclass(frozen=True)
class Zone:
    file: str
    root: int
    lo_key: int
    hi_key: int
    lo_vel: int
    hi_vel: int

class SampleMapper:
    def __init__(self, zones):
        self.zones = list(zones)

    @classmethod
    def from_json(cls, path):
        with open(path) as f:
            d = json.load(f)
        return cls(Zone(**z) for z in d["zones"])

    def resolve(self, key, velocity):
        """Return (Zone, semitone_shift); shift = key - zone.root (for pitch shifting)."""
        hits = [z for z in self.zones
                if z.lo_key <= key <= z.hi_key and z.lo_vel <= velocity <= z.hi_vel]
        if not hits:
            raise MappingError(f"no zone covers key={key} velocity={velocity}")
        z = min(hits, key=lambda z: abs(key - z.root))
        return z, key - z.root
