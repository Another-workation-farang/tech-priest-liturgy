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


import io

class FakeDevice:
    def __init__(self, heard=()):
        self.played, self.heard = [], list(heard)
    def speaker(self): return "Fake Speakers"
    def microphone(self): return "Fake Microphone"
    def play(self, pieces): self.played.extend(pieces)
    def listen(self): yield from self.heard

@pytest.fixture
def hymn(tmp_path):
    p = tmp_path / "hymn.lit"
    p.write_bytes(SRC)
    return p

def run(*args, **kw):
    buf = io.StringIO()
    return b.binharic(*args, out=buf, **kw), buf.getvalue()

def test_speaking_plays_the_lead_and_every_burst(hymn):
    dev = FakeDevice()
    code, text = run(str(hymn), device=dev)
    n = len(b.bursts("hymn.lit", SRC))
    lines = text.splitlines()
    assert code == 0 and len(dev.played) == 1 + n
    assert lines[0] == "++ SPEAKING hymn.lit IN BINHARIC ++"
    assert lines[1].endswith(" s, through Fake Speakers") and f" in {n} bursts, about " in lines[1]
    assert lines[2].startswith(f"   burst 1 of {n}  10110001 00000000 ")
    assert lines[-1] == "++ hymn.lit IS SPOKEN ++"

def test_speaking_into_a_wav_needs_no_device(hymn, tmp_path):
    code, text = run(str(hymn), str(tmp_path / "hymn.wav"), slowly=True)
    assert code == 0 and text.splitlines()[0] == "++ SPEAKING hymn.lit SLOWLY IN BINHARIC ++"
    assert text.splitlines()[-1] == f"++ hymn.lit IS SPOKEN INTO {tmp_path / 'hymn.wav'} ++"
    with wave.open(str(tmp_path / "hymn.wav")) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 48_000)

def test_out_must_be_a_wav(hymn, tmp_path):
    assert run(str(hymn), str(tmp_path / "hymn.mp3")) == (1, "++ CANNOT SPEAK BINHARIC: -o must name a .wav file ++\n")

def test_out_naming_a_directory_is_refused_before_any_work(hymn, tmp_path):
    (tmp_path / "x.wav").mkdir()
    assert run(str(hymn), str(tmp_path / "x.wav")) == (1, f"++ CANNOT SPEAK BINHARIC: {tmp_path / 'x.wav'} is a directory ++\n")

def test_an_existing_wav_is_replaced(hymn, tmp_path):
    dest = tmp_path / "hymn.wav"
    dest.write_bytes(b"old")
    assert run(str(hymn), str(dest))[0] == 0
    with wave.open(str(dest)) as w:
        assert w.getframerate() == 48_000
    assert [p.name for p in tmp_path.iterdir() if p.suffix == ".tmp"] == []
