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
