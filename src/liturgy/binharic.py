"""The burst format for `liturgy binharic`: a litany as numbered tone bursts.

A leaf. It imports nothing from Liturgy.
"""
import importlib.util
import os
import shutil
import subprocess
import unicodedata
import wave
import zlib
from array import array

MAGIC = 0xB1
CHUNK = 137
MAX_BURSTS = 255
RATE = 48_000
LEAD = 0.5
GAP = 0.3
VOLUME = 50
# register name -> (ggwave protocol id, speed)
REGISTERS: dict[str, tuple[int, int]] = {"spoken": (2, 2), "spoken slowly": (1, 1)}
FRAME = 1024  # ggwave's frame, in samples at its internal 48 kHz


class BinharicFault(Exception):
    """A refusal. str(fault) is the text after `CANNOT ... BINHARIC: `."""


class ChantCorrupted(Exception):
    pass


def bursts(name: str, source: bytes) -> list[bytes]:
    blob = zlib.compress(name.encode() + b"\0" + source, 9)
    parts = [blob[i:i + CHUNK] for i in range(0, len(blob), CHUNK)]
    n = len(parts)
    if n > MAX_BURSTS:
        raise BinharicFault(f"{name} needs {n} bursts; a chant holds at most {MAX_BURSTS}")
    return [bytes([MAGIC, i, n]) + p for i, p in enumerate(parts)]


def bits(burst: bytes) -> str:
    out = " ".join(f"{x:08b}" for x in burst[:5])
    return out + " ..." if len(burst) > 5 else out


class Gathering:
    def __init__(self) -> None:
        self.n: int | None = None
        self.parts: dict[int, bytes] = {}
        self.dropped = 0

    def add(self, payload: bytes) -> str:
        self.dropped = 0
        if payload[:1] != bytes([MAGIC]) or len(payload) < 4:
            return "stray"
        i, n = payload[1], payload[2]
        if not 0 <= i < n:
            return "stray"
        if n != self.n:
            self.dropped = len(self.parts)
            self.parts = {}
            self.n = n
        elif i in self.parts:
            return "again"
        self.parts[i] = payload[3:]
        return "kept"

    @property
    def complete(self) -> bool:
        return self.n is not None and not self.missing()

    def missing(self) -> list[int]:
        return [i for i in range(self.n or 0) if i not in self.parts]

    def blob(self) -> bytes:
        return b"".join(self.parts[i] for i in sorted(self.parts))


def unseal(blob: bytes) -> tuple[bytes, bytes]:
    try:
        raw = zlib.decompress(blob)
    except zlib.error as e:
        raise ChantCorrupted(str(e)) from None
    name, nul, source = raw.partition(b"\0")
    if not nul:
        raise ChantCorrupted("no name in the chant")
    return name, source


def plain_name(raw: bytes) -> str | None:
    if len(raw) > 255:
        return None
    try:
        name = raw.decode()
    except UnicodeDecodeError:
        return None
    if not name.endswith(".lit") or name.startswith("."):
        return None
    if any(c in "/\\:" or unicodedata.category(c) == "Cc" for c in name):
        return None
    return name


def write_new(path: str, source: bytes) -> str:
    stem, ext = os.path.splitext(path)
    target, k = path, 1
    while True:
        try:
            with open(target, "xb") as f:
                f.write(source)
            return target
        except FileExistsError:
            k += 1
            target = f"{stem}-{k}{ext}"


def available(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


def _ggwave():
    import ggwave
    if not getattr(_ggwave, "quiet", False):
        ggwave.disableLog()
        _ggwave.quiet = True
    return ggwave


def _params(rate_in: float, rate_out: float) -> dict:
    p = _ggwave().getDefaultParameters()
    p["sampleRateInp"], p["sampleRateOut"] = float(rate_in), float(rate_out)
    p["sampleFormatInp"] = p["sampleFormatOut"] = 4  # signed 16-bit
    return p


def _open(params: dict) -> int:
    instance = _ggwave().init(params)
    if instance < 0:
        raise RuntimeError("ggwave would not open another instance")
    return instance


def render(burst: bytes, register: str, rate: int = RATE) -> bytes:
    g = _ggwave()
    protocol, k = REGISTERS[register]
    tx = _open(_params(rate, rate / k))
    try:
        return bytes(g.encode(burst, protocolId=protocol, volume=VOLUME, instance=tx))
    finally:
        g.free(tx)


def silence(seconds: float, rate: int = RATE) -> bytes:
    return bytes(2 * round(seconds * rate))


class Ear:
    def __init__(self, rate: int) -> None:
        g = _ggwave()
        self.ears: list[list] = []  # [register, instance, block bytes, unread bytes]
        try:
            for name, (protocol, k) in REGISTERS.items():
                for pid in range(12):  # protocol toggles are global, read at init
                    g.rxToggleProtocol(pid, int(pid == protocol))
                # ggwave resamples to 48 kHz and wants whole frames: at 44.1 kHz a
                # block of 1,024 input samples is not one (measured), this is
                block = 2 * -(-FRAME * (rate // k) // RATE)
                self.ears.append([name, _open(_params(rate / k, rate)), block, b""])
        except BaseException:
            self.close()
            raise

    def hear(self, pcm: bytes) -> list[tuple[str, bytes]]:
        g, heard = _ggwave(), []
        for ear in self.ears:
            name, instance, step, rest = ear
            data = rest + pcm
            cut = len(data) - len(data) % step
            ear[3] = data[cut:]
            for i in range(0, cut, step):
                got = g.decode(instance, data[i:i + step])
                if got:
                    heard.append((name, bytes(got)))
        return heard

    def close(self) -> None:
        g = _ggwave()
        for _, instance, *_ in self.ears:
            g.free(instance)
        self.ears = []

    def __enter__(self) -> "Ear":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def read_recording(path: str) -> tuple[bytes, int]:
    try:
        with wave.open(path, "rb") as w:
            if w.getsampwidth() == 2:
                frames = array("h", w.readframes(w.getnframes()))
                # shortcut: assumes a little-endian host, which every supported platform is
                return frames[::w.getnchannels()].tobytes(), w.getframerate()
    except (wave.Error, EOFError):
        pass
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise BinharicFault(f"{path} is not a 16-bit WAV file, and ffmpeg is not installed to read it; a WAV would do")
    run = subprocess.run(
        [ffmpeg, "-nostdin", "-loglevel", "error", "-i", path,
         "-ac", "1", "-ar", "48000", "-f", "s16le", "-"],
        capture_output=True)
    if run.returncode:
        raise BinharicFault(f"ffmpeg could not read {path}")
    return run.stdout, 48_000


def write_wav(path: str, pcm: bytes, rate: int = RATE) -> None:
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
