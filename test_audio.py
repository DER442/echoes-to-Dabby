import json, wave, struct
import numpy as np, pytest
from audio_engine.sample_mapper import SampleMapper, MappingError, Zone
from audio_engine.sample_decoder import read_wav
from audio_engine.ncw_loader import load_ncw, NCWUnsupportedError

def test_mapper_resolves_and_never_invents(tmp_path):
    m = SampleMapper([Zone("a.wav", 60, 58, 62, 1, 80), Zone("b.wav", 60, 58, 62, 81, 127)])
    z, shift = m.resolve(62, 100)
    assert z.file == "b.wav" and shift == 2
    with pytest.raises(MappingError):
        m.resolve(70, 100)
    j = tmp_path / "m.json"
    j.write_text(json.dumps({"zones": [z.__dict__ for z in m.zones]}))
    assert len(SampleMapper.from_json(j).zones) == 2

def test_wav_16_and_24(tmp_path):
    for width in (2, 3):
        p = tmp_path / f"w{width}.wav"
        with wave.open(str(p), "wb") as w:
            w.setnchannels(2); w.setsampwidth(width); w.setframerate(44100)
            if width == 2:
                w.writeframes(struct.pack("<hh", 16384, -16384))
            else:
                w.writeframes((4194304).to_bytes(3, "little", signed=True) + (-4194304).to_bytes(3, "little", signed=True))
        a, sr = read_wav(p)
        assert sr == 44100 and a.shape == (1, 2)
        assert a[0, 0] == pytest.approx(0.5) and a[0, 1] == pytest.approx(-0.5)

def test_ncw_refuses_without_export(tmp_path):
    n = tmp_path / "x.ncw"; n.write_bytes(b"\x00" * 8)
    with pytest.raises(NCWUnsupportedError):
        load_ncw(n)
    (tmp_path / "x.wav").write_bytes(b"")
    assert load_ncw(n).suffix == ".wav"
