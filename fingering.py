"""Top-level fingering: notes -> (hand, finger) per note + palm timelines."""
from dataclasses import dataclass
from midi_engine.hand_splitter import cluster_notes, split_hands
from midi_engine.fingering_optimizer import optimize_hand
from midi_engine.hand_position import HandTimeline, palm_x

@dataclass(frozen=True)
class FingeredNote:
    note: object
    hand: str     # "L" | "R"
    finger: int   # 1 (thumb) .. 5 (little)

@dataclass
class FingeringResult:
    notes: list
    timelines: dict   # {"L": HandTimeline, "R": HandTimeline}

def assign_fingering(notes) -> FingeringResult:
    clusters = cluster_notes(notes)
    splits = split_hands(clusters)
    result = {}
    timelines = {}
    for hand, idx in (("L", 0), ("R", 1)):
        seq, owners = [], []
        for ci, (cl, sp) in enumerate(zip(clusters, splits)):
            ps = sp[idx]
            if ps:
                seq.append((cl[0].start, list(ps))); owners.append(ci)
        fingers = optimize_hand(seq, hand)
        ts, xs = [], []
        for (t, ps), ci, fs in zip(seq, owners, fingers):
            fmap = dict(zip(ps, fs))
            for n in clusters[ci]:
                if n.pitch in fmap:
                    result[id(n)] = FingeredNote(n, hand, fmap[n.pitch])
            ts.append(t); xs.append(palm_x(ps, fs, hand))
        timelines[hand] = HandTimeline(ts, xs)
    ordered = [result[id(n)] for c in clusters for n in c if id(n) in result]
    return FingeringResult(ordered, timelines)
