"""Assign each chord/cluster of pitches to left/right hand with a Viterbi search.

Approximation: the hand-position state carried between clusters is taken from the
best path into each state (standard beam-1 Viterbi on a non-Markov cost)."""
from config import CHORD_TOLERANCE_S

LH_HOME, RH_HOME, PIVOT = 48.0, 72.0, 60

def cluster_notes(notes, tol=CHORD_TOLERANCE_S):
    clusters = []
    for n in sorted(notes, key=lambda n: (n.start, n.pitch)):
        if clusters and n.start - clusters[-1][0].start <= tol:
            clusters[-1].append(n)
        else:
            clusters.append([n])
    return clusters

def _span_pen(ps):
    return 0.0 if len(ps) < 2 else max(0, ps[-1] - ps[0] - 12) * 2.0

def _gap_weight(gap):
    return 1.0 if gap < 0.6 else 0.35 if gap < 2.0 else 0.1

def split_hands(clusters):
    """clusters: list of note lists. Returns list of (left_pitches, right_pitches)."""
    pitch_sets = [sorted({n.pitch for n in c}) for c in clusters]
    times = [c[0].start for c in clusters]
    layers = []
    prev = {None: (0.0, None, LH_HOME, RH_HOME)}
    prev_t = None
    for ps, t in zip(pitch_sets, times):
        n = len(ps)
        ks = range(max(0, n - 5), min(n, 5) + 1) if n <= 10 else [5]
        cur = {}
        gw = _gap_weight(0.0 if prev_t is None else t - prev_t)
        for k in ks:
            lh, rh = ps[:k], ps[k:]
            local = _span_pen(lh) + _span_pen(rh)
            local += sum(0.15 * max(0, p - PIVOT + 1) for p in lh)
            local += sum(0.15 * max(0, PIVOT - p) for p in rh)
            if lh and rh and lh[-1] > rh[0]:
                local += 10.0
            lc = sum(lh) / len(lh) if lh else None
            rc = sum(rh) / len(rh) if rh else None
            best = None
            for pk, (pc, _, plp, prp) in prev.items():
                c = pc + local
                if lc is not None: c += 0.08 * abs(lc - plp) * gw
                if rc is not None: c += 0.08 * abs(rc - prp) * gw
                if best is None or c < best[0]:
                    best = (c, pk, lc if lc is not None else plp, rc if rc is not None else prp)
            cur[k] = best
        layers.append(cur)
        prev, prev_t = cur, t
    # backtrack
    out, k = [], min(prev, key=lambda s: prev[s][0]) if prev else None
    for i in range(len(layers) - 1, -1, -1):
        ps = pitch_sets[i]
        out.append((ps[:k], ps[k:]) if len(ps) <= 10 else (ps[:5], ps[5:]))
        k = layers[i][k][1]
    return out[::-1]
