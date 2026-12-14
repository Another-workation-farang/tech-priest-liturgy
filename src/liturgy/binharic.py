"""`liturgy binharic`: speak a litany as tone bursts, or hear one back, through ggwave. A leaf; imports nothing from Liturgy."""
import importlib.util
import os
import shutil
import subprocess
import sys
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
    """A refusal. str(fault) is the text after `CANNOT ... BINHARIC: `.

    `install` asks the verb to add the pip install line."""

    def __init__(self, msg, install=False):
        super().__init__(msg)
        self.install = install


class ChantCorrupted(Exception):
    pass


def bursts(name: str, source: bytes) -> list[bytes]:
    blob = zlib.compress(os.fsencode(name) + b"\0" + source, 9)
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
    if any(c in "/\\:" or not c.isprintable() for c in name):
        return None
    return name


def write_new(path: str, source: bytes) -> str:
    stem, ext = os.path.splitext(path)
    target, k = path, 1
    while True:
        try:
            f = open(target, "xb")
        except FileExistsError:
            k += 1
            target = f"{stem}-{k}{ext}"
            continue
        try:
            with f:
                f.write(source)
        except BaseException:
            os.remove(target)  # only a file this call created; never leave half a litany
            raise
        return target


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
            # ggwave takes input rates of 1,000 to 96,000 Hz (and half the rate when spoken slowly)
            if w.getsampwidth() == 2 and 2_000 <= w.getframerate() <= 96_000:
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


class _Sounddevice:
    def __init__(self, sd):
        self.sd = sd

    def _name(self, kind):
        try:
            return self.sd.query_devices(kind=kind)["name"]
        except self.sd.PortAudioError as err:
            raise BinharicFault(f"no sound device: {err}")

    def speaker(self) -> str:
        return self._name("output")

    def microphone(self) -> str:
        return self._name("input")

    def play(self, pieces) -> None:
        # leaving the with block stops the stream, which waits for it to finish playing
        try:
            with self.sd.RawOutputStream(samplerate=RATE, channels=1, dtype="int16") as stream:
                for piece in pieces:
                    stream.write(piece)
        except self.sd.PortAudioError as err:
            raise BinharicFault(f"the sound device failed: {err}") from err

    def listen(self):
        try:
            with self.sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=1024) as stream:
                while True:
                    yield bytes(stream.read(1024)[0])
        except self.sd.PortAudioError as err:
            raise BinharicFault(f"the sound device failed: {err}") from err


def _device():
    if not available("sounddevice"):
        raise BinharicFault("sounddevice is not installed", install=True)
    try:
        import sounddevice
    except OSError:
        raise BinharicFault("sounddevice cannot find the PortAudio library; "
                            "on Debian and Ubuntu: apt install libportaudio2")
    except Exception as err:
        # PortAudio found but unable to start (a server with no audio host) raises
        # sounddevice's own PortAudioError mid-import; the class is not reachable to name.
        if type(err).__name__ != "PortAudioError":
            raise
        raise BinharicFault(f"no sound device: {err}") from err
    return _Sounddevice(sounddevice)


def _refuse_device(fault, say, refuse) -> int:
    refuse(str(fault))
    if fault.install:
        say("   binharic needs it:  pip install 'liturgy[binharic]'")
    return 1


def _hear(path, dest, device, say, refuse) -> int:
    if dest:
        if os.path.exists(dest):
            return refuse(f"{dest} already exists")
        parent = os.path.dirname(dest) or "."
        if not os.path.isdir(parent):
            return refuse(f"{parent} does not exist")
    else:
        parent = os.curdir
    if not os.access(parent, os.W_OK):
        return refuse(f"{parent} cannot be written")
    step = 2048  # feed small slices: one hear() call returns results grouped by register, not by time
    if path:
        try:
            pcm, rate = read_recording(path)
        except BinharicFault as fault:
            return refuse(str(fault))
        except OSError as err:
            return refuse(f"{path} cannot be read: {err.strerror or err}")
        say(f"++ HEARKENING TO {path} ++")
        pcm += silence(1, rate)
        blocks = (pcm[i:i + step] for i in range(0, len(pcm), step))
    else:
        try:
            device = device or _device()
            mic = device.microphone()
        except BinharicFault as fault:
            return _refuse_device(fault, say, refuse)
        rate = RATE
        say(f"++ HEARKENING ON {mic} ++")
        blocks = device.listen()
    gathering, quiet, warned = Gathering(), 0, False
    try:
        with Ear(rate) as ear:
            for block in blocks:
                if not path:
                    quiet = quiet + len(block) // 2 if not any(block) else 0
                    if quiet >= 3 * rate and not warned:
                        warned = True
                        hint = " (System Settings, Privacy & Security, Microphone)" if sys.platform == "darwin" else ""
                        say(f"   the microphone hears perfect silence: is this program allowed to use it?{hint}")
                for register, payload in ear.hear(block):
                    state = gathering.add(payload)
                    if gathering.dropped:
                        d = gathering.dropped
                        say(f"   a different chant began; {d} burst{'s' if d != 1 else ''} gathered so far dropped")
                    if state == "kept":
                        say(f"   burst {payload[1] + 1} of {gathering.n} heard ({register})")
                    if not gathering.complete:
                        continue
                    try:
                        raw, source = unseal(gathering.blob())
                    except ChantCorrupted:
                        say("++ THE CHANT IS CORRUPTED ++")
                        gathering = Gathering()
                        continue
                    display = plain_name(raw) or "heard.lit"
                    if dest:
                        target = dest
                    else:
                        target = os.path.join(os.curdir, display)
                        if display != plain_name(raw):
                            say("   the name it carried is not a plain .lit file name; written as heard.lit")
                    try:
                        written = write_new(target, source)
                    except OSError as err:
                        return refuse(f"{target} cannot be written: {err.strerror or err}")
                    if written != target:
                        say(f"   {target} exists; written as {written}")
                    say(f"++ {display} IS HEARD: {written} ({len(source)} bytes) ++")
                    return 0
    except KeyboardInterrupt:
        pass
    except BinharicFault as fault:
        return refuse(str(fault))
    if not gathering.parts:
        say("++ THE CHANT IS INCOMPLETE: nothing was heard ++")
    for i in gathering.missing():
        say(f"++ THE CHANT IS INCOMPLETE: burst {i + 1} of {gathering.n} was never heard ++")
    return 1


def binharic(path, dest=None, *, slowly=False, out=None, device=None) -> int:
    out = out or sys.stdout
    speaking = bool(path) and path.endswith(".lit")

    def say(line):
        print(line, file=out, flush=True)

    def refuse(msg):
        say(f"++ CANNOT {'SPEAK' if speaking else 'HEAR'} BINHARIC: {msg} ++")
        return 1

    if slowly and not speaking:
        return refuse("--slowly means nothing without a litany to speak")
    if not available("ggwave"):
        return _refuse_device(BinharicFault("ggwave is not installed", install=True), say, refuse)
    if path and not os.path.isfile(path):
        return refuse(f"{path} does not exist")
    if not speaking:
        return _hear(path, dest, device, say, refuse)
    if dest:
        if os.path.splitext(dest)[1].lower() != ".wav":
            return refuse("-o must name a .wav file")
        parent = os.path.dirname(dest) or "."
        if not os.path.isdir(parent):
            return refuse(f"{parent} does not exist")
        if os.path.isdir(dest):
            return refuse(f"{dest} is a directory")
        if not os.access(parent, os.W_OK):
            return refuse(f"{parent} cannot be written")
    name = os.path.basename(path)
    try:
        with open(path, "rb") as f:
            source = f.read()
    except OSError as err:
        return refuse(f"{path} cannot be read: {err.strerror or err}")
    try:
        chunks = bursts(name, source)
    except BinharicFault as fault:
        return refuse(str(fault))
    if not dest:
        try:
            device = device or _device()
            speaker = device.speaker()
        except BinharicFault as fault:
            return _refuse_device(fault, say, refuse)
    register = "spoken slowly" if slowly else "spoken"
    lead, gap = silence(LEAD), silence(GAP)
    pieces = [render(x, register) + gap for x in chunks]
    seconds = (len(lead) + sum(map(len, pieces))) / 2 / RATE
    n = len(chunks)
    say(f"++ SPEAKING {name}{' SLOWLY' if slowly else ''} IN BINHARIC ++")
    blob = sum(len(x) - 3 for x in chunks)
    say(f"   {blob} bytes in {n} burst{'s' if n != 1 else ''}, about {round(seconds)} s, "
        + (f"into {dest}" if dest else f"through {speaker}"))

    def chant():
        yield lead
        for i, (x, piece) in enumerate(zip(chunks, pieces)):
            say(f"   burst {i + 1} of {n}  {bits(x)}")
            yield piece

    if dest:
        pcm = b"".join(chant())
        tmp = f"{dest}.{os.getpid()}.tmp"
        try:
            write_wav(tmp, pcm)
            os.replace(tmp, dest)
        except (OSError, KeyboardInterrupt) as err:
            try:
                os.remove(tmp)
            except OSError:
                pass
            if isinstance(err, KeyboardInterrupt):
                say("++ THE CHANT WAS BROKEN OFF ++")
                return 1
            return refuse(f"{dest} cannot be written: {err.strerror or err}")
        say(f"++ {name} IS SPOKEN INTO {dest} ++")
    else:
        try:
            device.play(chant())
        except BinharicFault as fault:
            return refuse(str(fault))
        except KeyboardInterrupt:
            say("++ THE CHANT WAS BROKEN OFF ++")
            return 1
        say(f"++ {name} IS SPOKEN ++")
    return 0
