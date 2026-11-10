"""The burst format for `liturgy binharic`: a litany as numbered tone bursts.

A leaf. It imports nothing from Liturgy.
"""
import os
import unicodedata
import zlib

MAGIC = 0xB1
CHUNK = 137
MAX_BURSTS = 255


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
