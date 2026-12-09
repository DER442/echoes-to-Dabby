import pytest
from tests.helpers import make_midi, melody
from midi_engine.midi_parser import parse_midi
from midi_engine.midi_scheduler import MidiScheduler, PlaybackClock

def sched(tmp_path, ev, **kw):
    return MidiScheduler(parse_midi(make_midi(tmp_path / "s.mid", ev, **kw)))

def test_ordering_off_before_on_at_same_time(tmp_path):
    ev = [(0, "on", 60, 80, 0), (480, "off", 60, 0, 0), (480, "on", 60, 80, 0), (960, "off", 60, 0, 0)]
    s = sched(tmp_path, ev)
    at_half = [e.kind for e in s.events if e.time == pytest.approx(0.5)]
    assert at_half == ["note_off", "note_on"]

def test_poll_delivers_each_event_once(tmp_path):
    s = sched(tmp_path, melody([60, 62, 64]))
    got = []
    for t in [0.0, 0.1, 0.45, 0.6, 5.0, 6.0]:
        got += s.poll(t)
    assert len(got) == 6 and len({id(e) for e in got}) == 6 and s.finished

def test_chord_simultaneous(tmp_path):
    ev = []
    for p in (60, 64, 67):
        ev += [(0, "on", p, 80, 0), (480, "off", p, 0, 0)]
    s = sched(tmp_path, ev)
    assert len(s.poll(0.0)) == 3

def test_seek_and_lookahead(tmp_path):
    s = sched(tmp_path, melody([60, 62, 64]))
    s.seek(0.9)
    assert [e.pitch for e in s.poll(2.0) if e.kind == "note_on"] == [64]
    assert [e.pitch for e in s.events_between(0.4, 0.6) if e.kind == "note_on"] == [62]

class Fake:
    t = 0.0
    def __call__(self): return self.t

def test_clock_speed_pause_seek_no_drift():
    f = Fake(); c = PlaybackClock(f)
    c.play(); f.t = 1.0; assert c.now() == pytest.approx(1.0)
    c.set_speed(2.0); f.t = 2.0; assert c.now() == pytest.approx(3.0)
    c.pause(); f.t = 10.0; assert c.now() == pytest.approx(3.0)
    c.seek(1.0); c.play(); f.t = 10.5; assert c.now() == pytest.approx(2.0)
    c.stop(); assert c.now() == 0.0
    # a million small polls accumulate no error (clock is absolute, not incremental)
    c.set_speed(1.0); c.play(); base = f.t
    for _ in range(100000):
        f.t += 0.001
    assert c.now() == pytest.approx(f.t - base, abs=1e-6)
