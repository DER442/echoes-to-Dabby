import mido

def make_midi(path, events, tpb=480, tempo_changes=()):
    """events: (tick_abs, 'on'|'off', pitch, vel, channel); tempo_changes: (tick, bpm)."""
    mid = mido.MidiFile(ticks_per_beat=tpb)
    tr = mido.MidiTrack(); mid.tracks.append(tr)
    tr.append(mido.MetaMessage("track_name", name="Test", time=0))
    items = [(t, 0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(b))) for t, b in tempo_changes]
    if not any(t == 0 for t, _ in tempo_changes):
        items.append((0, 0, mido.MetaMessage("set_tempo", tempo=500000)))
    for t, kind, p, v, ch in events:
        if kind == "on":
            items.append((t, 1, mido.Message("note_on", note=p, velocity=v, channel=ch)))
        elif kind == "off":
            items.append((t, 1, mido.Message("note_off", note=p, velocity=0, channel=ch)))
        else:   # 'cc'
            items.append((t, 1, mido.Message("control_change", control=64, value=v, channel=ch)))
    items.sort(key=lambda x: (x[0], x[1]))
    last = 0
    for t, _, m in items:
        m.time = t - last; last = t; tr.append(m)
    mid.save(str(path)); return path

def melody(pitches, step=480, length=400):
    ev = []
    for i, p in enumerate(pitches):
        ev += [(i * step, "on", p, 80, 0), (i * step + length, "off", p, 0, 0)]
    return ev
