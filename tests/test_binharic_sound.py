import array, os, pathlib, shutil, subprocess, sys, wave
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


def spoken_wav(hymn, tmp_path, slowly=False, name="spoken.wav"):
    assert run(str(hymn), str(tmp_path / name), slowly=slowly)[0] == 0
    return tmp_path / name

def pcm_of(wav_path):
    return b.read_recording(str(wav_path))[0]

@pytest.mark.parametrize("slowly", [False, True])
def test_a_recording_is_heard_byte_for_byte_and_not_run(hymn, tmp_path, monkeypatch, slowly):
    hymn.write_bytes(b"\xef\xbb\xbf" + SRC.replace(b"\n", b"\r\n"))  # BOM and CRLF survive untouched
    wav = spoken_wav(hymn, tmp_path, slowly)
    there = tmp_path / "there"; there.mkdir(); monkeypatch.chdir(there)
    code, text = run(str(wav))
    assert code == 0 and (there / "hymn.lit").read_bytes() == hymn.read_bytes()
    assert text.splitlines()[0] == f"++ HEARKENING TO {wav} ++"
    where = os.path.join(os.curdir, "hymn.lit")
    assert text.splitlines()[-1] == f"++ hymn.lit IS HEARD: {where} ({len(hymn.read_bytes())} bytes) ++"
    assert sorted(p.name for p in there.iterdir()) == ["hymn.lit"]

def test_a_recording_that_stops_at_the_last_burst_is_still_heard(hymn, tmp_path, monkeypatch):
    wav = spoken_wav(hymn, tmp_path)
    pcm = pcm_of(wav)[: -2 * round(b.GAP * b.RATE)]  # the trailing gap cut off
    b.write_wav(str(tmp_path / "cut.wav"), pcm)
    there = tmp_path / "there"; there.mkdir(); monkeypatch.chdir(there)
    assert run(str(tmp_path / "cut.wav"))[0] == 0 and (there / "hymn.lit").read_bytes() == SRC

@pytest.mark.skipif(os.name == "nt", reason="a file name cannot hold ':' on Windows")
def test_a_name_that_is_not_plain_becomes_heard_lit(tmp_path, monkeypatch):
    odd = tmp_path / "c:hymn.lit"
    odd.write_bytes(SRC)
    wav = spoken_wav(odd, tmp_path)
    there = tmp_path / "there"; there.mkdir(); monkeypatch.chdir(there)
    code, text = run(str(wav))
    assert code == 0 and (there / "heard.lit").read_bytes() == SRC
    assert "   the name it carried is not a plain .lit file name; written as heard.lit" in text.splitlines()

def test_an_existing_name_goes_to_the_next_in_the_series(hymn, tmp_path, monkeypatch):
    wav = spoken_wav(hymn, tmp_path)
    there = tmp_path / "there"; there.mkdir(); monkeypatch.chdir(there)
    (there / "hymn.lit").write_bytes(b"mine")
    code, text = run(str(wav))
    assert code == 0 and (there / "hymn.lit").read_bytes() == b"mine" and (there / "hymn-2.lit").read_bytes() == SRC
    first, second = os.path.join(os.curdir, "hymn.lit"), os.path.join(os.curdir, "hymn-2.lit")
    assert f"   {first} exists; written as {second}" in text.splitlines()

def test_out_that_exists_is_refused_before_hearing(hymn, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    wav = spoken_wav(hymn, tmp_path)
    assert run(str(wav), str(hymn)) == (1, f"++ CANNOT HEAR BINHARIC: {hymn} already exists ++\n")

def test_a_short_recording_names_what_is_missing(hymn, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    wav = spoken_wav(hymn, tmp_path)
    pcm = pcm_of(wav); b.write_wav(str(tmp_path / "half.wav"), pcm[: len(pcm) // 2])
    code, text = run(str(tmp_path / "half.wav"))
    assert code == 1 and "++ THE CHANT IS INCOMPLETE: burst " in text and " was never heard ++" in text

def test_a_damaged_or_mixed_chant_is_corrupt_and_a_clean_copy_still_completes(tmp_path, monkeypatch):
    good = b.bursts("hymn.lit", SRC)
    bad = good[1][:3] + bytes(x ^ 0xFF for x in good[1][3:])  # right header, foreign chunk
    pieces = [good[0], bad, *good[2:], *good]
    pcm = b.silence(b.LEAD) + b"".join(b.render(x, "spoken") + b.silence(b.GAP) for x in pieces)
    b.write_wav(str(tmp_path / "mixed.wav"), pcm)
    there = tmp_path / "there"; there.mkdir(); monkeypatch.chdir(there)
    code, text = run(str(tmp_path / "mixed.wav"))
    assert code == 0 and "++ THE CHANT IS CORRUPTED ++" in text.splitlines()
    assert sorted(p.name for p in there.iterdir()) == ["hymn.lit"] and (there / "hymn.lit").read_bytes() == SRC

def test_listening_live_and_the_file_appearing_meanwhile(hymn, tmp_path, monkeypatch):
    pcm = pcm_of(spoken_wav(hymn, tmp_path))
    there = tmp_path / "there"; there.mkdir(); monkeypatch.chdir(there)
    def blocks():
        half = len(pcm) // 2 // 2048 * 2048
        yield pcm[:half]
        (there / "hymn.lit").write_bytes(b"made meanwhile")
        yield pcm[half:] + b.silence(1)
    dev = FakeDevice(); dev.listen = blocks
    code, text = run(None, device=dev)
    assert code == 0 and text.splitlines()[0] == "++ HEARKENING ON Fake Microphone ++"
    assert (there / "hymn.lit").read_bytes() == b"made meanwhile"
    assert (there / "hymn-2.lit").read_bytes() == SRC

def test_silence_warns_once_and_ctrl_c_reports_nothing_heard(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "platform", "darwin")
    def blocks():
        for _ in range(5):
            yield b.silence(1)
        raise KeyboardInterrupt
    dev = FakeDevice(); dev.listen = blocks
    code, text = run(None, device=dev)
    assert code == 1 and text.count("the microphone hears perfect silence") == 1
    assert "(System Settings, Privacy & Security, Microphone)" in text
    assert text.splitlines()[-1] == "++ THE CHANT IS INCOMPLETE: nothing was heard ++"

@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_a_voice_memo_at_64_kbps_is_heard(hymn, tmp_path, monkeypatch):
    wav = spoken_wav(hymn, tmp_path)
    memo = tmp_path / "memo.m4a"
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "64k", str(memo)], check=True)
    there = tmp_path / "there"; there.mkdir(); monkeypatch.chdir(there)
    assert run(str(memo))[0] == 0 and (there / "hymn.lit").read_bytes() == SRC


@pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                    reason="needs POSIX permissions and a non-root user")
def test_hearing_into_an_unwritable_directory_is_refused_before_anything(hymn, tmp_path):
    wav = spoken_wav(hymn, tmp_path)
    ro = tmp_path / "ro"; ro.mkdir(); ro.chmod(0o500)
    try:
        assert run(str(wav), str(ro / "x.lit")) == (1, f"++ CANNOT HEAR BINHARIC: {ro} cannot be written ++\n")
    finally:
        ro.chmod(0o700)

def test_a_heard_litany_that_cannot_be_written_is_refused(hymn, tmp_path, monkeypatch):
    wav = spoken_wav(hymn, tmp_path)
    there = tmp_path / "there"; there.mkdir(); monkeypatch.chdir(there)
    def boom(path, source): raise OSError(28, "No space left on device")
    monkeypatch.setattr(b, "write_new", boom)
    code, text = run(str(wav))
    target = os.path.join(os.curdir, "hymn.lit")
    assert code == 1 and text.splitlines()[-1] == f"++ CANNOT HEAR BINHARIC: {target} cannot be written: No space left on device ++"


def _failing_sounddevice(monkeypatch, *, out=None, read=None):
    import sys, types
    class PortAudioError(Exception): pass
    class Out:
        def __init__(self, **kw):
            if out: raise PortAudioError(out)
    class In:
        def __init__(self, **kw): pass
        def __enter__(self): return self
        def __exit__(self, *e): pass
        def read(self, n): raise PortAudioError(read)
    fake = types.SimpleNamespace(PortAudioError=PortAudioError, RawOutputStream=Out, RawInputStream=In,
                                 query_devices=lambda kind: {"name": "fake"})
    monkeypatch.setitem(sys.modules, "sounddevice", fake)
    monkeypatch.setattr(b, "available", lambda m: True)

def test_a_stream_that_will_not_open_is_refused_when_speaking(monkeypatch, tmp_path):
    _failing_sounddevice(monkeypatch, out="Invalid sample rate")
    (tmp_path / "hymn.lit").write_bytes(SRC)
    code, text = run(str(tmp_path / "hymn.lit"))
    assert code == 1 and text.endswith("++ CANNOT SPEAK BINHARIC: the sound device failed: Invalid sample rate ++\n")

def test_a_read_that_fails_is_refused_when_hearing_live(monkeypatch):
    _failing_sounddevice(monkeypatch, read="Input overflowed")
    code, text = run(None)
    assert code == 1 and text.endswith("++ CANNOT HEAR BINHARIC: the sound device failed: Input overflowed ++\n")


def test_the_silence_hint_names_macos_settings_only_on_macos(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    def blocks():
        for _ in range(5):
            yield b.silence(1)
        raise KeyboardInterrupt
    dev = FakeDevice(); dev.listen = blocks
    _, text = run(None, device=dev)
    assert "is this program allowed to use it?\n" in text and "System Settings" not in text


def test_ctrl_c_while_speaking_breaks_the_chant_off(hymn):
    class Dev(FakeDevice):
        def play(self, pieces):
            next(iter(pieces))
            raise KeyboardInterrupt
    code, text = run(str(hymn), device=Dev())
    assert code == 1 and text.splitlines()[-1] == "++ THE CHANT WAS BROKEN OFF ++"

def test_ctrl_c_while_writing_a_wav_leaves_dest_untouched(hymn, tmp_path, monkeypatch):
    dest = tmp_path / "hymn.wav"
    dest.write_bytes(b"old")
    def boom(path, pcm, rate=b.RATE):
        open(path, "wb").write(b"half")
        raise KeyboardInterrupt
    monkeypatch.setattr(b, "write_wav", boom)
    code, text = run(str(hymn), str(dest))
    assert code == 1 and text.splitlines()[-1] == "++ THE CHANT WAS BROKEN OFF ++"
    assert [p.name for p in tmp_path.iterdir() if p.name != "hymn.lit"] == ["hymn.wav"] and dest.read_bytes() == b"old"


def _wav_at(path, rate):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate or 1); w.writeframes(b.silence(0.1, 48_000))
    if rate == 0:  # the wave module will not write rate 0; patch the header by hand
        raw = bytearray(path.read_bytes()); raw[24:28] = bytes(4)  # the sample-rate field
        path.write_bytes(bytes(raw))
        with wave.open(str(path)) as w:
            assert w.getframerate() == 0

@pytest.mark.parametrize("rate", [192_000, 0, 1_999, 96_001])
def test_a_wav_ggwave_cannot_take_is_refused_without_ffmpeg(tmp_path, monkeypatch, rate):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    _wav_at(tmp_path / "odd.wav", rate)
    with pytest.raises(b.BinharicFault, match="ffmpeg is not installed to read it"):
        b.read_recording(str(tmp_path / "odd.wav"))

@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_a_192k_wav_is_resampled_by_ffmpeg_and_does_not_crash(tmp_path):
    _wav_at(tmp_path / "hi.wav", 192_000)
    pcm, rate = b.read_recording(str(tmp_path / "hi.wav"))
    assert rate == 48_000 and pcm
    with b.Ear(rate) as ear:
        ear.hear(pcm)
