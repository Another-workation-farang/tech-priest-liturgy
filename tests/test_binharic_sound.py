import array, os, pathlib, shutil, subprocess, wave
import pytest
ggwave = pytest.importorskip("ggwave")
from liturgy import binharic as b

SRC = (pathlib.Path(__file__).parents[1] / "examples" / "constructs.lit").read_bytes()  # 3 bursts

def chant(register, rate=b.RATE, last_gap=True, skip=None):
    out = b.bursts("hymn.lit", SRC)
    pcm = b.silence(b.LEAD, rate)
    for i, x in enumerate(out):
        if i == skip:
            continue
        pcm += b.render(x, register, rate)
        if last_gap or i < len(out) - 1:
            pcm += b.silence(b.GAP, rate)
    return out, pcm

@pytest.mark.parametrize("register", ["spoken", "spoken slowly"])
def test_each_register_is_heard_only_by_its_own_receiver(register):
    out, pcm = chant(register)
    with b.Ear(b.RATE) as ear:
        heard = ear.hear(pcm + b.silence(1))
    assert heard == [(register, x) for x in out]

def test_a_chant_completes_from_pieces_of_both_registers():
    _, fast = chant("spoken", skip=1)
    _, slow = chant("spoken slowly", skip=0)
    g = b.Gathering()
    with b.Ear(b.RATE) as ear:
        heard = ear.hear(fast + b.silence(1)) + ear.hear(slow + b.silence(1))
    for _, payload in heard:
        g.add(payload)
    assert {r for r, _ in heard} == {"spoken", "spoken slowly"}
    assert g.complete and b.unseal(g.blob()) == (b"hymn.lit", SRC)

def test_many_ears_in_turn_do_not_exhaust_ggwave():
    for _ in range(10):
        b.Ear(b.RATE).close()

def test_a_stereo_44k_wav_is_read_from_its_first_channel_and_heard(tmp_path):
    out, pcm = chant("spoken", rate=44_100)
    mono = array.array("h", pcm)
    both = array.array("h", [s for v in mono for s in (v, 0)])
    p = tmp_path / "memo.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(44_100); w.writeframes(both.tobytes())
    assert b.read_recording(str(p)) == (pcm, 44_100)
    with b.Ear(44_100) as ear:
        assert [x for _, x in ear.hear(pcm + b.silence(1, 44_100))] == out

def test_without_ffmpeg_a_non_wav_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    (tmp_path / "memo.m4a").write_bytes(b"\0" * 64)
    with pytest.raises(b.BinharicFault, match="ffmpeg is not installed to read it; a WAV would do"):
        b.read_recording(str(tmp_path / "memo.m4a"))

@pytest.mark.parametrize("chunk", [4096, 1001, 333])
@pytest.mark.parametrize("rate", [44_100, 48_000])
@pytest.mark.parametrize("register", ["spoken", "spoken slowly"])
def test_hearing_in_uneven_chunks_across_calls(register, rate, chunk):
    out, pcm = chant(register, rate=rate)
    pcm += b.silence(1, rate)
    heard = []
    with b.Ear(rate) as ear:
        for i in range(0, len(pcm), chunk):
            heard += ear.hear(pcm[i:i + chunk])
    assert heard == [(register, x) for x in out]
