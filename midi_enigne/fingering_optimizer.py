"""Dynamic-programming fingering for ONE hand.

Hand model: finger f sits at natural semitone offset OFF[f] from the thumb
(C D E F G). The hand position h = pitch - s*OFF[f] (s=+1 right, -1 left).
Transition cost = how far h must move, or a thumb-under / finger-over cost when
the finger order contradicts the pitch direction (single notes only)."""
from itertools import combinations
from midi_engine.note_mapper import is_black

OFF = {1: 0, 2: 2, 3: 4, 4: 5, 5: 7}
WEAK = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.3, 5: 0.4}
CROSS_BASE = {2: 3.0, 3: 2.0, 4: 3.0, 5: 8.0}

def _candidates(pitches, hand):
    n = len(pitches)
    if n <= 5:
        out = []
        for combo in combinations(range(1, 6), n):
            out.append(tuple(combo) if hand == "R" else tuple(reversed(combo)))
        return out
    fingers = [1 + round(i * 4 / (n - 1)) for i in range(n)]
    return [tuple(fingers) if hand == "R" else tuple(reversed(fingers))]

def _local(pitches, fingers, hand):
    cost = 0.0
    for p, f in zip(pitches, fingers):
        cost += WEAK[f]
        if is_black(p):
            cost += 1.0 if f == 1 else 0.4 if f == 5 else 0.0
    for i in range(len(pitches) - 1):
        g = abs(pitches[i + 1] - pitches[i])
        e = abs(OFF[fingers[i + 1]] - OFF[fingers[i]])
        cost += 0.5 * abs(g - e) + 4.0 * max(0, g - (e + 5))
    return cost

def _hand_pos(pitches, fingers, s):
    return sum(p - s * OFF[f] for p, f in zip(pitches, fingers)) / len(pitches)

def _shape(d):
    d = max(0.0, d - 1.0)   # adjacent fingers legitimately span 1-2 semitones
    return d if d <= 4 else 4 + 0.4 * (d - 4)

def _trans(p1, f1, p2, f2, hand, gap):
    s = 1 if hand == "R" else -1
    w = 1.0 if gap < 0.6 else 0.35 if gap < 2.0 else 0.1
    if len(p1) == 1 and len(p2) == 1:
        a, b, fa, fb = p1[0], p2[0], f1[0], f2[0]
        if a == b:
            return 0.0 if fa == fb else 0.7
        if fa == fb:
            return 2.0 + w * _shape(abs(b - a))
        dp = b - a
        mismatch = (dp > 0) != (s * (fb - fa) > 0)
        if mismatch:
            thumb = (fb == 1 and fa >= 2) or (fa == 1 and fb >= 2)
            if thumb and abs(dp) <= 5:
                other = fa if fb == 1 else fb
                return CROSS_BASE[other] + 0.5 * abs(dp)
            return 25.0
        return w * _shape(abs(dp - s * (OFF[fb] - OFF[fa])))
    h1 = _hand_pos(p1, f1, s)
    h2 = _hand_pos(p2, f2, s)
    return w * _shape(abs(h2 - h1))

def optimize_hand(seq, hand):
    """seq: list of (time, sorted_pitch_list). Returns list of finger tuples."""
    if not seq:
        return []
    cands = [_candidates(ps, hand) for _, ps in seq]
    dp = [[_local(seq[0][1], c, hand) for c in cands[0]]]
    back = [[None] * len(cands[0])]
    for i in range(1, len(seq)):
        gap = seq[i][0] - seq[i - 1][0]
        row, brow = [], []
        for c in cands[i]:
            loc = _local(seq[i][1], c, hand)
            best, arg = None, 0
            for j, pc in enumerate(cands[i - 1]):
                v = dp[i - 1][j] + _trans(seq[i - 1][1], pc, seq[i][1], c, hand, gap)
                if best is None or v < best:
                    best, arg = v, j
            row.append(best + loc); brow.append(arg)
        dp.append(row); back.append(brow)
    j = min(range(len(dp[-1])), key=dp[-1].__getitem__)
    out = []
    for i in range(len(seq) - 1, -1, -1):
        out.append(cands[i][j]); j = back[i][j]
    return out[::-1]
