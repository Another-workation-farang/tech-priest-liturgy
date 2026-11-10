# Liturgy Binharic Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `liturgy binharic hymn.lit` speaks a litany as bursts of ggwave tones, and `liturgy binharic` (or `liturgy binharic memo.m4a`) hears one and writes it back out, byte for byte, never running it.

**Architecture:** One new leaf module, `src/liturgy/binharic.py`, in three layers. The burst format is pure Python and needs no extra. The sound layer wraps ggwave (16-bit samples, no numpy) and makes speed from sample rates. The verb reads its argument, refuses early, and talks to a small device object, so tests use a fake device and never touch a real speaker or microphone. `cli.py` gains a lazily imported subparser.

**Tech Stack:** Python 3.12+, stdlib `zlib`/`wave`/`array`, ggwave 0.4.3 (optional extra), sounddevice/PortAudio (optional extra), ffmpeg (only to read non-WAV recordings), pytest.

**Spec:** `design/specs/2026-11-09-liturgy-binharic-design.md`. Documentation text: `design/specs/2026-11-09-liturgy-binharic-docs.md`.

## Global Constraints

- `binharic.py` imports nothing from Liturgy. `ggwave` and `sounddevice` are imported only inside functions. `cli.py` imports `binharic` only inside its dispatch branch.
- Core `dependencies = []` stays. New extra: `binharic = ["ggwave>=0.4.3,<0.5", "sounddevice"]`. No numpy anywhere.
- Burst format, exact: blob `zlib.compress(name.encode() + b"\0" + source, 9)`; chunks of 137 bytes; burst i of n is `bytes([0xB1, i, n]) + chunk`; n at most 255.
- Registers, exact: `spoken` is ggwave protocol 2 at speed 2 (the default); `spoken slowly` is protocol 1 at speed 1 (`--slowly`). Speed k: generate with `sampleRateOut = rate / k`, hear with `sampleRateInp = rate / k`.
- Sound: 16-bit samples (`sampleFormatInp = sampleFormatOut = 4`), mono, 48,000 Hz for every WAV written and every live stream, ggwave `volume=50`, 0.5 s of silence before the first burst, 0.3 s after every burst.
- ggwave allows four instances at once. Every `ggwave.init` result is checked for -1, and every instance is freed with `ggwave.free`. `rxToggleProtocol` is global and read at `init`: set it before each receiver's `init`.
- Sound is captured with `sounddevice`, never with ffmpeg. ffmpeg only reads recording files.
- A heard litany is written, never run. Nothing is ever overwritten by something heard. A damaged litany is never written.
- Every refusal is one `++ CANNOT SPEAK BINHARIC: ... ++` line (speaking: the argument ends in `.lit`) or `++ CANNOT HEAR BINHARIC: ... ++` line (anything else, or no argument), printed before any work, exit 1. A missing extra adds a second line: `   binharic needs it:  pip install 'liturgy[binharic]'`.
- Exit 0 when a litany was spoken, or heard and written; 1 otherwise.
- Docs: no em dashes, no arrow glyphs.
- Suite green on Python 3.12 and 3.14. Test runner: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest`.

**Setup (once, before Task 1):**
1. This branch holds only design files and starts before `anoint`. Rebase it: `git fetch origin && git rebase origin/main`.
2. The worktree has no venv: `uv venv -p 3.12 .venv && uv pip install -p .venv -e '.[trials,archetypes,highlight,anoint]' pytest`, and the same into `.venv314` with `-p 3.14`. Task 2 adds `binharic` to both. ggwave ships as source only, so its install compiles C++ (Xcode command-line tools on macOS).

## Review Focus

1. **A recording that stops right after the last burst** (a voice memo stopped at once): it is still heard, because the file is followed by 1 s of silence before the listener gives up. Test in Task 4.
2. **A phone's export: a stereo, 44.1 kHz WAV:** it is heard, from its first channel at its own rate. Test in Task 2.
3. **The target file appears while the chant is still being heard:** it is not overwritten; the litany goes to the next free name. Tests in Task 1 and Task 4.
4. **Linux with `sounddevice` installed but no PortAudio library:** `import sounddevice` raises `OSError`; the verb refuses with the `libportaudio2` hint, not a traceback. Test in Task 5.
5. **A stray ggwave message, or a second litany with the same burst count:** a stray is ignored; mixed bursts fail the checksum, print `++ THE CHANT IS CORRUPTED ++`, and listening goes on to a clean copy. Never a crash, never a mixed file. Tests in Task 1 and Task 4.

---

## File Structure

| File | Responsibility |
|---|---|
| `src/liturgy/binharic.py` (new) | The burst format (pure), the sound layer (ggwave), the device (sounddevice), and the `binharic` verb with its messages. A leaf. |
| `src/liturgy/cli.py` | `binharic` subparser and lazy dispatch. |
| `pyproject.toml` | The `binharic` extra. |
| `tests/test_binharic.py` (new) | Format and refusals. Runs without the extra. |
| `tests/test_binharic_sound.py` (new) | Everything that needs ggwave; `pytest.importorskip("ggwave")` at the top. |
| `tests/test_cli.py` | `binharic` is a verb. |
| `CLAUDE.md` | Module map: `binharic` is a leaf. |
| Five doc surfaces | Task 6, from the documentation draft. |

---

### Task 1: The burst format

**Files:**
- Create: `src/liturgy/binharic.py`
- Modify: `CLAUDE.md` (module map)
- Test: `tests/test_binharic.py`

**Interfaces:**
- Produces, in `binharic`:
  - Constants `MAGIC = 0xB1`, `CHUNK = 137`, `MAX_BURSTS = 255`.
  - `class BinharicFault(Exception)`: a refusal. `str(fault)` is the text after `CANNOT ... BINHARIC: `.
  - `class ChantCorrupted(Exception)`.
  - `bursts(name: str, source: bytes) -> list[bytes]`. More than 255 bursts raises `BinharicFault(f"{name} needs {n} bursts; a chant holds at most 255")`.
  - `bits(burst: bytes) -> str`: the first five bytes as 8-digit binary groups joined by one space, then `" ..."` if the burst is longer than five bytes.
  - `class Gathering`, with `n: int | None`, `parts: dict[int, bytes]`, `dropped: int`:
    - `add(payload: bytes) -> str` returns `"stray"` (not `MAGIC`, shorter than 4 bytes, or not `0 <= i < n`; nothing changes), `"again"` (index already held), or `"kept"`. A kept burst whose n differs from the held n first drops every held part and sets `dropped` to their count; otherwise `dropped` is 0 after each `add`.
    - `complete: bool` (property), `missing() -> list[int]` (0-based, ascending), `blob() -> bytes` (parts joined in index order).
  - `unseal(blob: bytes) -> tuple[bytes, bytes]`: decompress and split at the first NUL into (raw name, source). `zlib.error` or no NUL raises `ChantCorrupted`.
  - `plain_name(raw: bytes) -> str | None`: the name if it is valid UTF-8, at most 255 bytes, ends in `.lit`, does not start with `.`, and holds no `/`, `\`, `:`, and no character below U+0020 or equal to U+007F; else `None`.
  - `write_new(path: str, source: bytes) -> str`: create `path` with mode `"xb"`; on `FileExistsError` try `{stem}-2{ext}`, `{stem}-3{ext}`, ... (`os.path.splitext`, same directory) until one is created. Returns the path written, spelled as built (so `./hymn.lit` stays `./hymn.lit`).
- `CLAUDE.md`: after the `highlight` sentence in *Where things go*, add: "`binharic` is a leaf that imports nothing from Liturgy: it is the one module allowed to touch ggwave and sounddevice (the optional `[binharic]` extra), and imports them only inside its functions."

- [ ] **Step 1: Write the failing tests** in `tests/test_binharic.py`

```python
import pathlib, random, zlib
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
                                 b"x.py", b"c:x.lit", b"\x1b[2Jx.lit", b"", b"\xff.lit", b"x" * 252 + b".lit"])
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
```

- [ ] **Step 2: Run; expect failure (`binharic` missing)**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest tests/test_binharic.py -v`

- [ ] **Step 3: Implement the constants, the two exceptions and the six format functions and class in `src/liturgy/binharic.py`; add the `CLAUDE.md` sentence**

- [ ] **Step 4: Run; expect PASS**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest tests/test_binharic.py -v`

- [ ] **Step 5: Commit**

```bash
git add src/liturgy/binharic.py tests/test_binharic.py CLAUDE.md
git commit -m "feat(binharic): the burst format"
```

---

### Task 2: The sound

**Files:**
- Modify: `src/liturgy/binharic.py`, `pyproject.toml`
- Test: `tests/test_binharic_sound.py`

**Interfaces:**
- Consumes: `bursts`, `Gathering`, `unseal`, `BinharicFault` (Task 1).
- Produces, in `binharic`:
  - `RATE = 48_000`, `LEAD = 0.5`, `GAP = 0.3`, `VOLUME = 50`, `REGISTERS: dict[str, tuple[int, int]] = {"spoken": (2, 2), "spoken slowly": (1, 1)}` (name to (ggwave protocol id, speed)).
  - `available(module: str) -> bool`: `importlib.util.find_spec(module) is not None`, never importing it.
  - `render(burst: bytes, register: str, rate: int = RATE) -> bytes`: 16-bit mono PCM of one burst, no silence. One transmit instance, freed before returning.
  - `silence(seconds: float, rate: int = RATE) -> bytes`: `bytes(2 * round(seconds * rate))`.
  - `class Ear`: `Ear(rate: int)` opens one receiver per register (only that register's protocol enabled; `sampleRateInp = rate / k`, `sampleRateOut = rate`). `hear(pcm: bytes) -> list[tuple[str, bytes]]` decodes in blocks of 1,024 samples, keeps any remainder for the next call, and returns (register name, payload) for each message decoded. `close()` frees both receivers. Usable as a context manager.
  - `read_recording(path: str) -> tuple[bytes, int]`: (16-bit mono PCM, its rate). A WAV with 2-byte samples is read with `wave`, keeping the first channel (`array("h", frames)[::channels]`; shortcut: assumes a little-endian host, which every supported platform is). Anything else goes through `ffmpeg -nostdin -loglevel error -i PATH -ac 1 -ar 48000 -f s16le -` and returns rate 48,000. No ffmpeg on the path: `BinharicFault(f"{path} is not a 16-bit WAV file, and ffmpeg is not installed to read it; a WAV would do")`. ffmpeg exits non-zero: `BinharicFault(f"ffmpeg could not read {path}")`.
  - `write_wav(path: str, pcm: bytes, rate: int = RATE) -> None`: mono, 2-byte samples.
- A private `_ggwave()` imports ggwave, calls `ggwave.disableLog()` once, and returns the module. A private `_params(rate_in: float, rate_out: float) -> dict` takes `getDefaultParameters()` and sets the two rates (as floats) and both sample formats to 4. An `init` result below 0 raises `RuntimeError("ggwave would not open another instance")`.
- `pyproject.toml`: `binharic = ["ggwave>=0.4.3,<0.5", "sounddevice"]`, in alphabetical order among the extras.

- [ ] **Step 1: Install the extra into both venvs**

Run: `uv pip install -p .venv -e '.[binharic]' && uv pip install -p .venv314 -e '.[binharic]'`
Expected: ggwave builds from source on both.

- [ ] **Step 2: Write the failing tests** in `tests/test_binharic_sound.py`

```python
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
```

- [ ] **Step 3: Run; expect failure**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest tests/test_binharic_sound.py -v`

- [ ] **Step 4: Implement the constants, `available`, `render`, `silence`, `Ear`, `read_recording`, `write_wav` and the extra**

- [ ] **Step 5: Run on both versions; expect PASS, nothing skipped**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest tests/test_binharic*.py -v -rs && env -u PYTHONDONTWRITEBYTECODE .venv314/bin/pytest tests/test_binharic*.py -q -rs`

- [ ] **Step 6: Commit**

```bash
git add src/liturgy/binharic.py pyproject.toml tests/test_binharic_sound.py
git commit -m "feat(binharic): speak and hear bursts with ggwave, speed by sample rate"
```

---

### Task 3: Speaking

**Files:**
- Modify: `src/liturgy/binharic.py`, `src/liturgy/cli.py`, `tests/test_cli.py`
- Test: `tests/test_binharic.py` (refusals), `tests/test_binharic_sound.py`

**Interfaces:**
- Consumes: Task 1 and Task 2.
- Produces, in `binharic`:
  - `binharic(path: str | None, dest: str | None = None, *, slowly: bool = False, out=None, device=None) -> int`. `out` defaults to `sys.stdout`. `device` is any object with `speaker() -> str`, `play(pieces: Iterable[bytes]) -> None`, `microphone() -> str` and `listen() -> Iterator[bytes]` (16-bit mono PCM at `RATE`). `None` means the real device (Task 5), built only when it is needed.
  - This task builds the speaking half and the refusals that come before either half. Task 4 builds hearing.
- `cli`: a `binharic` subparser with the global flags, help `"speak a litany in Binharic, or hear one"`, positional `file` with `nargs="?"`, `--slowly` (`store_true`, help `"speak in the slow register"`), and `-o/--out dest="dest"`. Dispatch: `from .binharic import binharic` then `binharic(args.file, args.dest, slowly=args.slowly)`.

Order of work. `refuse(msg)` prints `++ CANNOT SPEAK BINHARIC: {msg} ++` when `path` ends in `.lit`, else `++ CANNOT HEAR BINHARIC: {msg} ++`, and returns 1:
1. `slowly` and `path` not ending in `.lit`: `--slowly means nothing without a litany to speak`.
2. `not available("ggwave")`: `ggwave is not installed`, then the install line.
3. `path` given and not a file: `{path} does not exist`.
4. Speaking with `dest`: suffix, lower-cased, not `.wav`: `-o must name a .wav file`. Missing parent directory: `{parent} does not exist`. An existing WAV at `dest` is replaced.
5. `bursts(os.path.basename(path), source)`; a `BinharicFault` is refused with its text.
6. Without `dest`: the device (Task 5 refusals apply), and its `speaker()` name.
7. Render every burst first. Print `++ SPEAKING {name} IN BINHARIC ++` (with `--slowly`: `++ SPEAKING {name} SLOWLY IN BINHARIC ++`), then `   {len(blob)} bytes in {n} burst{"s" if n != 1 else ""}, about {round(seconds)} s, through {speaker}`, or `, into {dest}` when writing a WAV. `seconds` counts the lead, the bursts and the gaps.
8. Each burst's line, `   burst {i + 1} of {n}  {bits(burst)}`, flushed, is printed as that burst is handed over: a generator yields the lead, then per burst prints the line and yields the burst's PCM and its gap as one piece. `device.play(generator)`, or join it and `write_wav(dest, ...)`.
9. `++ {name} IS SPOKEN ++`, or `++ {name} IS SPOKEN INTO {dest} ++`.

- [ ] **Step 1: Write the failing tests**

In `tests/test_binharic.py` (no ggwave needed):

```python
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
```

In `tests/test_binharic_sound.py`:

```python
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
```

In `tests/test_cli.py`: `test_binharic_is_a_verb` (`run_cli(["binharic", "--help"]).returncode == 0`), and `test_binharic_slowly_alone_is_refused` (`run_cli(["binharic", "--slowly"])` exits 1 with `--slowly means nothing` in stdout).

- [ ] **Step 2: Run; expect failures**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest tests/test_binharic*.py tests/test_cli.py -v`

- [ ] **Step 3: Implement the speaking half of `binharic`, the subparser and its dispatch**

- [ ] **Step 4: Run; expect PASS**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest tests/test_binharic*.py tests/test_cli.py -v -rs`

- [ ] **Step 5: Commit**

```bash
git add src/liturgy/binharic.py src/liturgy/cli.py tests/test_binharic.py tests/test_binharic_sound.py tests/test_cli.py
git commit -m "feat(binharic): speak a litany, aloud or into a WAV"
```

---

### Task 4: Hearing

**Files:**
- Modify: `src/liturgy/binharic.py`
- Test: `tests/test_binharic_sound.py`

**Interfaces:**
- Consumes: Tasks 1 to 3; the `FakeDevice`, `hymn` and `run` helpers in `tests/test_binharic_sound.py`.
- Produces: the hearing half of `binharic(path, dest)`, taken when `path` is `None` or does not end in `.lit`.

Order of work:
1. With `dest`: an existing `dest` is refused, `{dest} already exists`; a missing parent, `{parent} does not exist`. Both before anything is heard.
2. A recording: `read_recording(path)` (its `BinharicFault` is refused), print `++ HEARKENING TO {path} ++`, and feed the PCM and then `silence(1, rate)` to `Ear(rate)`. Live: the device (Task 5 refusals apply), print `++ HEARKENING ON {microphone} ++`, and feed each block from `device.listen()` to `Ear(RATE)`.
3. Each payload goes to a `Gathering`. If `dropped`: `   a different chant began; {dropped} burst{"s" if dropped != 1 else ""} gathered so far dropped`. A newly kept burst: `   burst {i + 1} of {n} heard ({register})`. `"again"` and `"stray"` print nothing.
4. When complete: `unseal`. On `ChantCorrupted`: `++ THE CHANT IS CORRUPTED ++`, a fresh `Gathering`, and go on hearing.
5. Otherwise: `display = plain_name(raw) or "heard.lit"`. Without `dest`, `target = os.path.join(os.curdir, display)`, and a name that was not plain prints `   the name it carried is not a plain .lit file name; written as heard.lit`. With `dest`, `target = dest`. `written = write_new(target, source)`; if `written != target`: `   {target} exists; written as {written}`. Then `++ {display} IS HEARD: {written} ({len(source)} bytes) ++`, exit 0. Nothing is run.
6. Live only: after 3 s of input in which every sample is exactly 0, print once: `   the microphone hears perfect silence: is this program allowed to use it? (System Settings, Privacy & Security, Microphone)`.
7. The recording ends, or `KeyboardInterrupt` arrives while listening, before a complete chant: for each missing burst, `++ THE CHANT IS INCOMPLETE: burst {i + 1} of {n} was never heard ++`; with nothing gathered, `++ THE CHANT IS INCOMPLETE: nothing was heard ++`. Exit 1.

- [ ] **Step 1: Write the failing tests** in `tests/test_binharic_sound.py`

```python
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

def test_out_that_exists_is_refused_before_hearing(hymn, tmp_path):
    wav = spoken_wav(hymn, tmp_path)
    assert run(str(wav), str(hymn)) == (1, f"++ CANNOT HEAR BINHARIC: {hymn} already exists ++\n")

def test_a_short_recording_names_what_is_missing(hymn, tmp_path):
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

def test_silence_warns_once_and_ctrl_c_reports_nothing_heard():
    def blocks():
        for _ in range(5):
            yield b.silence(1)
        raise KeyboardInterrupt
    dev = FakeDevice(); dev.listen = blocks
    code, text = run(None, device=dev)
    assert code == 1 and text.count("the microphone hears perfect silence") == 1
    assert text.splitlines()[-1] == "++ THE CHANT IS INCOMPLETE: nothing was heard ++"

@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_a_voice_memo_at_64_kbps_is_heard(hymn, tmp_path, monkeypatch):
    wav = spoken_wav(hymn, tmp_path)
    memo = tmp_path / "memo.m4a"
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "64k", str(memo)], check=True)
    there = tmp_path / "there"; there.mkdir(); monkeypatch.chdir(there)
    assert run(str(memo))[0] == 0 and (there / "hymn.lit").read_bytes() == SRC
```

- [ ] **Step 2: Run; expect failures**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest tests/test_binharic_sound.py -v`

- [ ] **Step 3: Implement the hearing half of `binharic`**

- [ ] **Step 4: Run on both versions; expect PASS, nothing skipped where ffmpeg is installed**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest tests/test_binharic*.py -v -rs && env -u PYTHONDONTWRITEBYTECODE .venv314/bin/pytest tests/test_binharic*.py -q -rs`

- [ ] **Step 5: Commit**

```bash
git add src/liturgy/binharic.py tests/test_binharic_sound.py
git commit -m "feat(binharic): hear a litany, written and never run"
```

---

### Task 5: The real device

**Files:**
- Modify: `src/liturgy/binharic.py`
- Test: `tests/test_binharic.py`

**Interfaces:**
- Consumes: the device contract from Task 3.
- Produces: a private `_Sounddevice` class and a private `_device() -> object` that `binharic` calls when `device is None` and a speaker or microphone is needed. Neither is used when writing or reading a WAV.
  - `_device()`: `not available("sounddevice")` refuses with `sounddevice is not installed` and the install line. `import sounddevice` raising `OSError` refuses with `sounddevice cannot find the PortAudio library; on Debian and Ubuntu: apt install libportaudio2`. `sounddevice.PortAudioError` from naming a device refuses with `no sound device: {err}`.
  - `speaker()` and `microphone()`: `query_devices(kind="output")["name"]` and `query_devices(kind="input")["name"]`.
  - `play(pieces)`: one `RawOutputStream(samplerate=RATE, channels=1, dtype="int16")` for the whole chant, writing each piece; leaving the `with` block stops the stream, which waits for it to finish playing.
  - `listen()`: one `RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=1024)`, yielding `bytes(stream.read(1024)[0])` forever.

- [ ] **Step 1: Write the failing tests** in `tests/test_binharic.py`

```python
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
```

- [ ] **Step 2: Run; expect failures**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest tests/test_binharic.py -v`

- [ ] **Step 3: Implement `_device` and `_Sounddevice`**

- [ ] **Step 4: Run the full suite on both versions; expect green**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest -q && env -u PYTHONDONTWRITEBYTECODE .venv314/bin/pytest -q`

- [ ] **Step 5: One machine, speaker to its own microphone, both registers**

The Mac's built-in speakers must be the default output (not earphones). In one terminal `.venv/bin/liturgy binharic -o /tmp/heard.lit`; in a second, `.venv/bin/liturgy binharic examples/constructs.lit`, then again with `--slowly` into a fresh `-o`. Expected: both heard, and `cmp examples/constructs.lit /tmp/heard.lit` prints nothing. This proves the device code. It is not a documented run: those are Task 6, with a second device.

- [ ] **Step 6: Commit**

```bash
git add src/liturgy/binharic.py tests/test_binharic.py
git commit -m "feat(binharic): the speaker and the microphone"
```

---

### Task 6: Documentation, and the runs over the air

**Files:**
- Modify: `docs/LIBER-LITURGIAE.md`, `docs/liber-liturgiae.html`, `README.md`, `docs/index.html`, `docs/liturgy-data-slate.html`

**Interfaces:**
- Consumes: the finished verb; `design/specs/2026-11-09-liturgy-binharic-docs.md`, sections 1 to 5, and its *How to use this draft*.

This task needs the user, with a second device, for Step 1.

- [ ] **Step 1: Make the documented runs, with the user**

From the spec's *Testing*, by hand: (1) the laptop speaks `examples/constructs.lit` in each register, and a second device hears it, either a second laptop running `liturgy binharic` or a phone voice memo then heard with `liturgy binharic memo.m4a`; (2) a chant spoken with one burst masked (a hand over the speaker), then spoken slowly, completes. Keep each run's exact output. Working speakers are assumed; a phone speaker is not a gate.

- [ ] **Step 2: Copy the draft text into the five surfaces**

Each section of the draft to its place. Replace every sketched output with the real output from Step 1, and every `<!-- builder: ... -->` comment with the confirmed fact, then delete the comment. Render the two HTML pages per `docs/STYLE-COGITATOR.md`.

- [ ] **Step 3: Check the surfaces**

Run: `grep -rn "builder:" docs README.md` (expect nothing), `grep -rn -i "eight tooling\|EIGHT TOOLING\|eight verbs" docs README.md` (expect nothing), and `grep -rn "—\|→" docs/LIBER-LITURGIAE.md README.md` (expect no new matches). Run every documented command that does not need a second device (the refusals, `--help`, `pip install 'liturgy[binharic]'` into a fresh venv) and compare its output with the docs.

- [ ] **Step 4: Run the full suite on both versions; expect green**

Run: `env -u PYTHONDONTWRITEBYTECODE .venv/bin/pytest -q && env -u PYTHONDONTWRITEBYTECODE .venv314/bin/pytest -q`

- [ ] **Step 5: Commit**

```bash
git add docs README.md
git commit -m "docs: binharic, the broken STC, adapted"
```
