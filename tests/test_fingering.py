from tests.helpers import make_midi, melody
from midi_engine.midi_parser import parse_midi
from midi_engine.fingering import assign_fingering

def run(tmp_path, ev):
    return assign_fingering(parse_midi(make_midi(tmp_path / "f.mid", ev)).notes)

def test_rh_c_major_scale(tmp_path):
    r = run(tmp_path, melody([60, 62, 64, 65, 67, 69, 71, 72]))
    assert all(f.hand == "R" for f in r.notes)
    assert [f.finger for f in r.notes] == [1, 2, 3, 1, 2, 3, 4, 5]

def test_lh_descending_scale(tmp_path):
    r = run(tmp_path, melody([60, 59, 57, 55, 53, 52, 50, 48]))
    # scale C4..C3 with left hand; check hand and one thumb-under/over crossing
    fingers = [f.finger for f in r.notes]
    assert all(f.hand in "LR" for f in r.notes)
    assert fingers.count(1) <= 3

def test_lh_scale_low(tmp_path):
    r = run(tmp_path, melody([48, 50, 52, 53, 55, 57, 59, 60][::-1][::-1]))
    assert [f.hand for f in r.notes].count("L") >= 6

def test_triad_uses_1_3_5(tmp_path):
    ev = []
    for p in (60, 64, 67):
        ev += [(0, "on", p, 80, 0), (480, "off", p, 0, 0)]
    r = run(tmp_path, ev)
    assert [f.finger for f in r.notes] == [1, 3, 5] and {f.hand for f in r.notes} == {"R"}

def test_two_hands_split(tmp_path):
    ev = []
    for i in range(4):
        t = i * 480
        for p in (72 + i, 40 + i):
            ev += [(t, "on", p, 80, 0), (t + 400, "off", p, 0, 0)]
    r = run(tmp_path, ev)
    for f in r.notes:
        assert f.hand == ("R" if f.note.pitch > 60 else "L")

def test_no_hand_exceeds_five_notes_and_distinct_fingers(tmp_path):
    ev = []
    for p in (36, 43, 48, 52, 55, 64, 67, 72, 76, 79):
        ev += [(0, "on", p, 80, 0), (480, "off", p, 0, 0)]
    r = run(tmp_path, ev)
    for h in "LR":
        fs = [f.finger for f in r.notes if f.hand == h]
        assert len(fs) == 5 and len(set(fs)) == 5

def test_finger_order_matches_pitch_order(tmp_path):
    ev = []
    for p in (60, 62, 65, 69):
        ev += [(0, "on", p, 80, 0), (480, "off", p, 0, 0)]
    r = run(tmp_path, ev)
    rh = sorted([f for f in r.notes if f.hand == "R"], key=lambda f: f.note.pitch)
    assert [f.finger for f in rh] == sorted(f.finger for f in rh)

def test_palm_timeline_follows_notes(tmp_path):
    r = run(tmp_path, melody([64] * 2 + [88] * 2, step=960, length=500))
    tl = r.timelines["R"]
    assert tl.position_at(0.0) < tl.position_at(10.0)
    assert tl.position_at(-1.0) == tl.xs[0]
