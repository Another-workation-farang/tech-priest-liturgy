import os, pathlib, random, zlib
import pytest
from liturgy import binharic as b

SRC = (pathlib.Path(__file__).parents[1] / "examples" / "constructs.lit").read_bytes()  # 3 bursts

def test_bursts_carry_magic_index_and_count():
    out = b.bursts("hymn.lit", SRC)
    assert len(out) == 3
    assert [x[:3] for x in out] == [bytes([0xB1, i, len(out)]) for i in range(len(out))]
    assert all(len(x) <= 140 for x in out)
    assert zlib.decompress(b"".join(x[3:] for x in out)) == b"hymn.lit\0" + SRC

def test_too_long_for_255_bursts_says_how_many():
    noise = random.Random(0).randbytes(255 * 137 + 50)  # incompressible
    with pytest.raises(b.BinharicFault, match=r"^big\.lit needs 256 bursts; a chant holds at most 255$"):
        b.bursts("big.lit", noise)

def test_bits_shows_five_bytes():
    assert b.bits(bytes([0xB1, 0, 3, 0x78, 0xDA, 1])) == "10110001 00000000 00000011 01111000 11011010 ..."
    assert b.bits(bytes([1, 2])) == "00000001 00000010"

def test_gathering_completes_out_of_order_and_unseals():
    out = b.bursts("hymn.lit", SRC)
    g = b.Gathering()
    for x in reversed(out):
        assert g.add(x) == "kept"
    assert g.add(out[0]) == "again" and g.complete
    assert b.unseal(g.blob()) == (b"hymn.lit", SRC)

@pytest.mark.parametrize("payload", [b"\x00\x00\x01xx", b"\xb1\x00", b"\xb1\x03\x03xx", b"hello from another app"])
def test_strays_change_nothing(payload):
    g = b.Gathering()
    assert g.add(payload) == "stray" and g.n is None and g.parts == {}

def test_a_different_count_drops_what_was_gathered():
    g = b.Gathering()
    g.add(bytes([0xB1, 0, 3]) + b"a"); g.add(bytes([0xB1, 1, 3]) + b"b")
    assert g.add(bytes([0xB1, 0, 2]) + b"c") == "kept"
    assert (g.dropped, g.n, g.parts, g.missing()) == (2, 2, {0: b"c"}, [1])

def test_corruption_is_refused():
    with pytest.raises(b.ChantCorrupted):
        b.unseal(b"not zlib")
    with pytest.raises(b.ChantCorrupted):
        b.unseal(zlib.compress(b"no nul here"))

@pytest.mark.parametrize("raw", [b"../x.lit", b"a/b.lit", b"a\\b.lit", b"/etc/x.lit", b".hidden.lit",
                                 b"x.py", b"c:x.lit", b"\x1b[2Jx.lit", b"", b"\xff.lit", b"x" * 252 + b".lit",
                                 "\u009bx.lit".encode()])
def test_names_that_are_not_plain(raw):
    assert b.plain_name(raw) is None

def test_a_plain_name():
    assert b.plain_name("hymne-für-alle.lit".encode()) == "hymne-für-alle.lit"

def test_write_new_never_overwrites(tmp_path):
    p = str(tmp_path / "hymn.lit")
    assert b.write_new(p, b"one") == p
    assert b.write_new(p, b"two") == str(tmp_path / "hymn-2.lit")
    assert b.write_new(p, b"three") == str(tmp_path / "hymn-3.lit")
    assert (tmp_path / "hymn.lit").read_bytes() == b"one"


import io

def run(*args, **kw):
    buf = io.StringIO()
    return b.binharic(*args, out=buf, **kw), buf.getvalue()

def test_slowly_without_a_litany_is_refused():
    assert run(None, slowly=True) == (1, "++ CANNOT HEAR BINHARIC: --slowly means nothing without a litany to speak ++\n")

def test_without_ggwave_the_verb_refuses(monkeypatch, tmp_path):
    monkeypatch.setattr(b, "available", lambda m: m != "ggwave")
    (tmp_path / "hymn.lit").write_bytes(SRC)
    assert run(str(tmp_path / "hymn.lit")) == (1, "++ CANNOT SPEAK BINHARIC: ggwave is not installed ++\n"
                                                  "   binharic needs it:  pip install 'liturgy[binharic]'\n")

def test_a_missing_litany_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "available", lambda m: True)
    code, text = run(str(tmp_path / "gone.lit"))
    assert code == 1 and text == f"++ CANNOT SPEAK BINHARIC: {tmp_path / 'gone.lit'} does not exist ++\n"

@pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                    reason="needs POSIX permissions and a non-root user")
def test_an_unreadable_litany_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "available", lambda m: True)
    p = tmp_path / "hymn.lit"
    p.write_bytes(SRC)
    p.chmod(0)
    code, text = run(str(p))
    assert code == 1 and text == f"++ CANNOT SPEAK BINHARIC: {p} cannot be read: Permission denied ++\n"


def test_write_new_removes_the_file_it_created_when_the_write_fails(tmp_path, monkeypatch):
    class Failing:
        def __init__(self, f): self.f = f
        def __enter__(self): return self
        def __exit__(self, *e): self.f.close()
        def write(self, data): raise OSError(28, "No space left on device")
    real = open
    monkeypatch.setattr("builtins.open", lambda p, m="r", *a, **k: Failing(real(p, m, *a, **k)) if m == "xb" else real(p, m, *a, **k))
    (tmp_path / "a.lit").write_bytes(b"mine")
    with pytest.raises(OSError):
        b.write_new(str(tmp_path / "a.lit"), b"x")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.lit"] and (tmp_path / "a.lit").read_bytes() == b"mine"


def test_a_missing_sound_device_is_refused_in_one_line(monkeypatch, tmp_path):
    import sys, types
    class PortAudioError(Exception): pass
    def query_devices(kind): raise PortAudioError("Error querying device -1")
    fake = types.SimpleNamespace(PortAudioError=PortAudioError, query_devices=query_devices)
    monkeypatch.setitem(sys.modules, "sounddevice", fake)
    monkeypatch.setattr(b, "available", lambda m: True)
    assert run(None) == (1, "++ CANNOT HEAR BINHARIC: no sound device: Error querying device -1 ++\n")
    (tmp_path / "hymn.lit").write_bytes(SRC)
    assert run(str(tmp_path / "hymn.lit")) == (1, "++ CANNOT SPEAK BINHARIC: no sound device: Error querying device -1 ++\n")

def test_the_real_device_streams_raw_pcm(monkeypatch):
    import sys, types
    log = []
    class Stream:
        def __init__(self, **kw): log.append(kw)
        def __enter__(self): return self
        def __exit__(self, *e): log.append("closed")
        def write(self, data): log.append(("write", data))
        def read(self, n): return memoryview(b"\1\0" * n), False
    fake = types.SimpleNamespace(PortAudioError=Exception, RawOutputStream=Stream, RawInputStream=Stream,
                                 query_devices=lambda kind: {"name": f"the {kind}"})
    monkeypatch.setitem(sys.modules, "sounddevice", fake)
    monkeypatch.setattr(b, "available", lambda m: True)
    dev = b._device()
    assert (dev.speaker(), dev.microphone()) == ("the output", "the input")
    dev.play([b"ab", b"cd"])
    assert log == [dict(samplerate=b.RATE, channels=1, dtype="int16"), ("write", b"ab"), ("write", b"cd"), "closed"]
    log.clear()
    it = dev.listen()
    assert next(it) == b"\1\0" * 1024
    assert log[0] == dict(samplerate=b.RATE, channels=1, dtype="int16", blocksize=1024)


def test_without_portaudio_the_refusal_names_the_package(monkeypatch, tmp_path):
    import builtins
    real = builtins.__import__
    def fake(name, *a, **k):
        if name == "sounddevice":
            raise OSError("PortAudio library not found")
        return real(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", fake)
    monkeypatch.setattr(b, "available", lambda m: True)
    code, text = run(None)
    assert code == 1 and text == ("++ CANNOT HEAR BINHARIC: sounddevice cannot find the PortAudio library; "
                                  "on Debian and Ubuntu: apt install libportaudio2 ++\n")

def test_without_sounddevice_listening_is_refused(monkeypatch):
    monkeypatch.setattr(b, "available", lambda m: m != "sounddevice")
    assert run(None) == (1, "++ CANNOT HEAR BINHARIC: sounddevice is not installed ++\n"
                            "   binharic needs it:  pip install 'liturgy[binharic]'\n")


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
