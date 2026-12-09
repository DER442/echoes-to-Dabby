import pytest
from tests.helpers import make_midi, melody
from midi_engine.midi_parser import parse_midi
from midi_engine.midi_reader import read_midi, MidiReadError
from midi_engine.note_mapper import key_x, is_black, key_index

def test_basic_times(tmp_path):
    p = make_midi(tmp_path / "a.mid", melody([60, 62]))   # 120 bpm: 480 ticks = 0.5s
    m = parse_midi(p)
    assert [n.pitch for n in m.notes] == [60, 62]
    assert m.notes[1].start == pytest.approx(0.5)
    assert m.notes[0].end == pytest.approx(400 / 960)

def test_tempo_change(tmp_path):
    ev = melody([60, 62, 64])  # ticks 0, 480, 960
    p = make_midi(tmp_path / "t.mid", ev, tempo_changes=[(480, 60)])  # 60bpm after beat 1
    m = parse_midi(p)
    assert m.notes[1].start == pytest.approx(0.5)
    assert m.notes[2].start == pytest.approx(1.5)   # 0.5 + 1.0
    assert [round(t.bpm) for t in m.tempos] == [120, 60]

def test_note_on_velocity_zero_and_overlap(tmp_path):
    ev = [(0, "on", 60, 90, 0), (240, "on", 60, 70, 0), (480, "off", 60, 0, 0), (720, "off", 60, 0, 0)]
    m = parse_midi(make_midi(tmp_path / "o.mid", ev))
    assert len(m.notes) == 2 and m.notes[0].velocity == 90 and m.notes[0].end_tick == 480

def test_pedal_and_percussion_skipped(tmp_path):
    ev = [(0, "cc", 0, 127, 0), (0, "on", 60, 80, 0), (480, "off", 60, 0, 0),
          (0, "on", 36, 100, 9), (100, "off", 36, 0, 9), (480, "cc", 0, 0, 0)]
    m = parse_midi(make_midi(tmp_path / "p.mid", ev))
    assert len(m.notes) == 1 and [p.value for p in m.pedals] == [127, 0]

def test_unterminated_note_closed(tmp_path):
    m = parse_midi(make_midi(tmp_path / "u.mid", [(0, "on", 60, 80, 0), (960, "cc", 0, 0, 0)]))
    assert m.notes[0].end == pytest.approx(1.0)

def test_bad_file(tmp_path):
    f = tmp_path / "x.mid"; f.write_bytes(b"nope")
    with pytest.raises(MidiReadError):
        read_midi(f)

def test_key_geometry():
    assert key_index(21) == 0 and key_index(108) == 87
    assert is_black(61) and not is_black(60)
    assert key_x(60) < key_x(62) < key_x(64)
    assert abs(key_x(21) + key_x(108)) < 1e-9      # symmetric about centre
    with pytest.raises(ValueError):
        key_index(20)
