# Liturgy Binharic: Design

**Date:** 2026-11-09
**Status:** Draft, awaiting approval
**Scope:** Spec VII, step 2 of the Binharic roadmap. Step 1, `anoint`
(Spec VI), is built on branch `claude/nuitka-binary-output-040d00` (PR #6)
and merges to `main` before this is built. This spec covers the `liturgy binharic` command and fixes the sound
format. A phone page that speaks and hears the same format is a later spec of
its own.

## Purpose

In the lore, tech-priests talk to machines and to each other in Binharic, a
cant built on the holy 0 and 1. It is used for bursts of small data packets
and for chants, and it is robust but slow for anything large. (The sources are
fan and RPG material. Lexicanum blocks automated fetches, so nothing here
quotes it.)

`liturgy binharic` makes that literal. One device speaks a litany aloud as
bursts of machine tones. A second device in the same room listens and writes
the litany back out, byte for byte. It can be two laptops, a laptop and a
phone, or two phones once the phone page exists.

It is a gimmick, and it is meant as one. Success is a demo that works the
first time in front of someone. Speed is not the point: the lore says
Binharic is slow, and two registers, speaking and speaking slowly, are part
of its character.

What it is not:

- **Not text-to-speech.** The user rejected reading the litany aloud. The
  chant is binary bursts.
- **Not a way to send an executable.** An anointed program is megabytes
  (7.4 MB in the anoint spike), which would take days of tones. The chant
  carries a litany's source, compressed.

## What the user sees

One command does both jobs. It decides which from what it is given: a `.lit`
file is spoken, any other file is a recording to hear, and no file means
listen on the microphone. (One verb was the user's choice, over a
speak/listen pair, as easier to use.)

The output below is a sketch in the house style of the other verbs (`++ ...
++` banners). Exact wording is the builder's call.

### Speaking

```
$ liturgy binharic hymn.lit
++ SPEAKING hymn.lit IN BINHARIC ++
   397 bytes in 3 bursts, about 8 s, through MacBook Pro Speakers
   burst 1 of 3  10110001 00000000 00000011 01111000 11011010 ...
   burst 2 of 3  10110001 00000001 00000011 ...
   burst 3 of 3  10110001 00000010 00000011 ...
++ hymn.lit IS SPOKEN ++
```

- `--slowly` speaks in the slow register (about 27 s for the same litany).
- `-o hymn.wav` writes the sound to a WAV file instead of playing it, so a
  phone or any media player can play it later. Only `.wav` is written;
  any other suffix is refused. *(My call.)*
- **The bits scroll while they are sung.** Each burst's bits are printed as
  that burst plays, not all at once beforehand. This is where the holy 0 and
  1 are visible, since ggwave's tones each carry several bits and do not
  sound like single 0s and 1s. When writing to a file, the bits are printed
  as each burst is generated. Pacing and layout are the builder's call.
  *(My call; the user did not object.)*
- **It names the device it speaks through.** In testing, the Mac's default
  output was a pair of AirPods, and later a phone's chant went silently into
  them. Printing the device makes that mistake visible. There is no option to
  choose a device: switch the system default. *(My call.)*
- **One file per chant.** The chant carries the file's contents and its name
  (`hymn.lit`, never its path). A litany that imports other litanies arrives
  alone.
- **The litany is chanted as it is.** It is not compiled or checked first; a
  broken litany arrives exactly as broken. *(My call.)*

### Listening

```
$ liturgy binharic
++ HEARKENING ON MacBook Pro Microphone ++
   burst 1 of 3 heard (spoken)
   burst 3 of 3 heard (spoken)
   burst 2 of 3 heard (spoken slowly)
++ hymn.lit IS HEARD: ./hymn.lit (715 bytes) ++
```

- **Both registers are heard at once.** The listener does not need to be
  told how the litany is being spoken (the user chose this over announcing
  the speed in an opening burst).
- **It listens until a whole litany has arrived, or until Ctrl-C.** There is
  no timeout. *(My call.)*
- **Missed bursts are filled by speaking again.** A burst heard in either
  register counts, so a litany spoken fast and then slowly can complete from
  pieces of both. On Ctrl-C with bursts still missing, it names them and
  exits 1:
  `++ THE CHANT IS INCOMPLETE: burst 2 of 3 was never heard ++`.
- **It names the microphone, and warns when the microphone hears nothing at
  all.** macOS hands a program pure digital silence when microphone access is
  denied, which looks exactly like a quiet room. A few seconds of exact zeros
  produce a warning that points at the system's microphone permission.
  *(My call; detection details are the builder's.)*
- **One litany per run.** Once it has written one, it stops.

### Hearing a recording

```
$ liturgy binharic memo.m4a
```

Same output as listening, read from a file instead of the microphone. If the
recording ends before the litany is complete, it names the missing bursts and
exits 1. A WAV file needs nothing extra. Any other format (a phone's `.m4a`
voice memo, for example) is converted with `ffmpeg`, which must then be
installed; without it the command refuses and says that WAV would work.

### Where a heard litany goes

These rules exist because the name and the contents both arrive through the
air. Anyone in the room can speak to the microphone.

- **Written, never run.** The command writes the litany and stops. It does
  not run it and does not hand it to `anoint`; the user runs
  `liturgy chant hymn.lit` or `liturgy anoint hymn.lit` themselves. (This was
  an open question; settled with the user.)
- **The carried name is used only if it is a plain file name** ending in
  `.lit`: no directory separators of either kind, no `:` (on Windows it can
  name a drive or a stream), no control characters (they could put terminal
  escape codes into the output), not `.` or `..`, not starting with a dot,
  valid UTF-8, no longer than 255 bytes. Anything else is written as
  `heard.lit` instead, and the output says so. *(My call; a trust boundary.)*
- **Written in the current directory.** `-o PATH` writes somewhere else.
- **Nothing is ever overwritten.** With `-o`, an existing target is refused
  before listening starts, when nothing has yet been heard. Without `-o`, the
  name is only known at the end, so refusing then would throw away a chant
  the user just sat through. Instead the litany goes to the first free name in
  the series `hymn-2.lit`, `hymn-3.lit`, and the output says so. *(My call.)*

### Refusals

Each refusal prints one `++ CANNOT ... ++` line in the house style and exits
1 before doing any work:

- The `[binharic]` extra is not installed, with the install line underneath,
  as `anoint` does for Nuitka: `pip install 'liturgy[binharic]'`. Each part
  is required only where it is used: `ggwave` always, `sounddevice` only to
  play aloud or listen live. Writing a WAV with `-o` and hearing a WAV file
  need only `ggwave`. *(My call.)*
- The file does not exist. (Nothing is refused for its suffix: a `.lit` file
  is spoken and anything else is heard as a recording.)
- `--slowly` is given with a recording or with no file, where it means
  nothing.
- The litany needs more than 255 bursts (see *The bursts*). The message gives
  the number it would need.
- `-o` names something that is not a `.wav` when speaking, or an existing
  file or a missing directory when listening.
- A recording that is not WAV, with no `ffmpeg` on the path.
- No audio device is available, as on a server with no sound card.

## The sound

This section is the contract the phone page will be built against, so it is
exact.

### Why ggwave, and not two tones

Literal two-tone FSK, one pitch for 0 and one for 1, is the lore taken at its
word. But we know of no tested decoder for both Python and a phone browser,
so the decoder, the hardest part, would be written and tested twice. ggwave
(MIT, by Georgi Gerganov) already has both, decoded through 0 dB of simulated
noise in the spike, and the user chose it. The 0s and 1s are kept visible on
screen instead (see *Speaking*).

ggwave is pinned to `>=0.4.3,<0.5`. The format below depends on ggwave's
protocol table, and a future major version may change it.

### Speed by sample rate

ggwave has no speed setting, so speed comes from sample rates. To speak k
times faster, generate the tones with ggwave's `sampleRateOut` set to R/k and
play them at R. Every pitch rises by k and every tone gets k times shorter.
To hear them, give ggwave the recording at its true rate R with
`sampleRateInp` set to R/k, and ggwave's own resampler stretches it back.
Nothing else is needed. (This was the user's idea, and the spike proved it.)

R is whatever rate the device or file uses. WAV files are written at
48,000 Hz.

### Two registers

| Register | ggwave protocol | Speed (k) | Tone pitches | One tone group lasts | Example litany |
|---|---|---|---|---|---|
| **spoken** (default) | `GGWAVE_PROTOCOL_AUDIBLE_FASTEST` (id 2) | 2 | 3,750 to 12,750 Hz | 32 ms | about 8 s |
| **spoken slowly** (`--slowly`) | `GGWAVE_PROTOCOL_AUDIBLE_FAST` (id 1) | 1 | 1,875 to 6,375 Hz | 128 ms | about 27 s |

Why these two, from the tests (see *Evidence*):

- **The spoken register is 2x, not 3x.** The user first chose 3x. Then the
  phone test showed that a phone's speaker loses everything above about
  13.5 kHz (−18 dB at 15 kHz, −48 dB at 18 to 19 kHz). 3x needs tones up to
  19 kHz, and it failed from the phone. 2x stays under 12.75 kHz. A chant has
  to come out of the weakest speaker that might speak it. *(My call, made
  after the user ended testing; not yet tested from a phone speaker, see
  *Testing*.)*
- **Speaking slowly means longer tones, not the same tones played slower.**
  In simulated rooms, heavy echo broke every chant whose tones were 64 ms or
  shorter, whatever its speed. Only ggwave's 128 ms tones survived every room,
  so the slow register is the one to reach for in an echoey room. The user's
  framing: speaking, and speaking slowly.
- **Nothing faster exists anyway.** A 48 kHz recording holds nothing above
  24 kHz. Ordinary ggwave tops out at 3x, and its dual-tone mode, which
  reaches 7x, is still slower than ordinary 3x and failed the simulated rooms.
  10x is impossible in every ggwave mode.

The listener runs two ggwave receivers on the same audio: one with
`sampleRateInp` = R/2 and only protocol 2 enabled, the other with
`sampleRateInp` = R and only protocol 1 enabled. ggwave's
`rxToggleProtocol` is global and is read when an instance is created, so it
is set before each one. In the spike, a receiver tuned to the wrong speed
never produced a false burst.

### The bursts

1. **Blob:** `zlib.compress(name + b"\0" + source, 9)`, where `name` is the
   file's base name in UTF-8 and `source` is the file's bytes, unchanged.
   Compressing the name with the source puts both under zlib's own checksum.
2. **Chunks:** the blob is cut into chunks of 137 bytes; the last may be
   shorter.
3. **Bursts:** chunk i of n is sent as one ggwave variable-length message:
   `bytes([0xB1, i, n]) + chunk`. That makes at most 140 bytes, ggwave's
   variable-length maximum. `0xB1` marks a Binharic burst, format 1, so that
   a stray ggwave message from another program is ignored. n is at most 255,
   so a blob is at most 34,935 bytes (roughly 10 minutes spoken, 40 minutes
   spoken slowly). *(My call: the magic byte, and putting the name inside
   the compressed blob, which means the name is known only once every burst
   has arrived.)*
4. **Between bursts:** a short silence (0.3 s in the spike), and a short lead
   of silence before the first burst (0.5 s). Lengths and volume are the
   builder's call: loud, but not clipped.

**Hearing:** a message is kept if it starts with `0xB1`, is at least 4 bytes
long, and has 0 ≤ i < n. Bursts are gathered by index. When all n are
present, the chunks are joined, decompressed, and split at the first NUL into
name and source. Then:

- If decompression fails, or the result holds no NUL, the gathered bursts
  are discarded with a `++ THE CHANT IS CORRUPTED ++` line, and listening
  goes on (another speaking may follow). Nothing is written. ggwave's
  per-burst Reed-Solomon coding makes this rare; zlib's checksum is the
  backstop.
- An intact litany whose name fails the name rules (see *Where a heard
  litany goes*), invalid UTF-8 included, is written as `heard.lit`, not
  discarded. *(My call: this removes a contradiction between the two
  sections.)*
- A burst whose n differs from the bursts gathered so far means a different
  litany. The old pieces are dropped, with a line saying so.

**A damaged litany is never written.** That is the line this design will not
cross.

### For the phone page, later

Two expectations, neither verified, recorded so the next spec starts from
them. ggwave publishes a JavaScript and WebAssembly build (the `ggwave` npm
package) with the same protocols and sample-rate parameters, so the format
above should carry over unchanged. A browser's microphone capture applies
echo cancellation, noise suppression and automatic gain by default, and the
page must turn all three off, or they will treat the tones as noise.

## Dependency

A new optional extra, `liturgy[binharic]`, alongside `anoint`, `archetypes`,
`highlight` and `trials`. The core keeps `dependencies = []`.

- `ggwave>=0.4.3,<0.5`. It ships as source only, so installing it needs a C++
  compiler. It built on Python 3.14 and 3.12.7 (macOS arm64) in the spike;
  3.13 is unverified.
- **ggwave allows only four instances at once** (`GGWAVE_MAX_INSTANCES`). A
  fifth `init` returns -1, and passing -1 to ggwave crashes the process with
  no Python error. Every `init` is checked for -1, and every instance is
  freed with `ggwave.free` after use.
- `sounddevice` (PortAudio) for the speakers and the microphone. Its macOS and
  Windows wheels bundle PortAudio; on Linux the system library is needed
  (`libportaudio2` on Debian and Ubuntu).
- **No numpy.** ggwave takes and returns raw bytes, and `sounddevice`'s raw
  streams do too. ggwave can be asked for 16-bit samples
  (`sampleFormatOut` 4) to write WAV with the standard library's `wave`
  module. Verified in the spike: 16-bit samples, no numpy, and both
  registers round-trip to identical bytes. *(My call; drop it only if the
  builder finds a hard need.)*
- `ffmpeg` is not a Python dependency. It is used only to read non-WAV
  recordings, and only if it is on the path.

**Sound is captured with `sounddevice`, never with ffmpeg.** In the spike,
ffmpeg's macOS capture (`-f avfoundation`) silently dropped about 10% of the
samples, so each burst came out 10% short and every decode failed.
`sounddevice` captured the same sound cleanly.

The command adds nothing at run time to anything a litany becomes. The heard
file is ordinary Liturgy source, so CLAUDE.md's *No runtime* rule is
untouched.

## Where it lives

- **`src/liturgy/binharic.py`**: the whole feature. The burst format, the
  speaking, the listening, the reading of recordings, and the verb's
  messages. It imports nothing from Liturgy, because it never compiles
  anything. Like `highlight`, it is the only module allowed to import its
  extra (`ggwave`, `sounddevice`), and those imports happen inside functions,
  so the burst format and the reassembly can be tested without the extra
  installed.
- **`src/liturgy/cli.py`**: a `binharic` subparser (an optional file
  argument, `--slowly`, `-o/--out`) and a lazy import, as for the other
  verbs. `--slowly` with nothing to speak is refused by argparse or by the
  verb (builder's call).
- **CLAUDE.md**: the module map gains `binharic` as a leaf, in the same
  sentence that explains `highlight`.

`binharic` is a new name, not one of the reserved ones; `anoint` spent the
last of those.

## Platforms

macOS (arm64) is the only platform tested by hand, in the spike. Linux and
Windows are expected to work wherever ggwave builds and PortAudio has a
device. The docs say exactly that and nothing more. There is no CI workflow
for the test suite on `main`; the automated tests (below) run wherever
`ggwave` is installed and skip where it is not.

## Goals

- A litany spoken by one device is written out byte for byte by another in
  the same room, laptop to laptop, and laptop to phone recording.
- Phone to laptop works with a WAV made by `-o` and played from the phone's
  own speaker.
- The format is exact enough for a phone page to be built against it later
  without changing it.
- Speaking and speaking slowly, both heard without being told which.
- One command, `liturgy binharic`, in the house style.

## Non-goals

- The phone page (the next spec).
- Choosing the speaker or microphone. The system default is used and named.
- More than one file per chant, or a whole tree of litanies.
- Ultrasound, or speeds other than the two registers.
- Encryption or authentication. Anyone in the room can listen, and anyone
  can speak.
- Checking that a litany compiles before or after it is chanted.
- Running, anointing or otherwise acting on what is heard.

## Anti-goals

These would make it a failure even if the tones worked:

- **Writing a damaged or partial litany.** It is the exact litany or nothing.
- **Running anything that came through the air.**
- **Overwriting a file** with something heard.
- **A chant that only works from the machine that made it.** That is why the
  spoken register is 2x, and why the slow register exists.
- **Promising speed.** The docs describe the registers by character and give
  timings for the example, nothing more.

## Testing

**Automated, in `tests/test_binharic.py`.** No test touches a real speaker or
microphone.

- *Format, without ggwave:* burst splitting and reassembly, the 255-burst
  limit, out-of-order arrival, bursts from two different litanies, a missing
  magic byte, a corrupted chunk (written as nothing), and the name rules,
  including `../x.lit`, `a/b.lit`, `a\b.lit`, `/etc/x.lit`, `.hidden.lit`,
  `x.py`, `c:x.lit`, a name holding an escape character, the empty name and
  invalid UTF-8 (each written as `heard.lit`, not discarded).
- *Sound, with `pytest.importorskip("ggwave")`:* speak to a WAV with `-o` in
  each register and hear the WAV back to identical bytes and name. Each
  register's WAV is heard only by its own receiver. A WAV holding both
  registers, with a burst cut out of each, completes from the pieces.
- *Recordings:* an `.m4a` made from a spoken WAV with `ffmpeg` (AAC at
  64 kbps) is heard back, skipped where `ffmpeg` is absent.
- *Refusals:* each refusal above, including the missing extra (by hiding the
  import) and the file-name series when the target exists.

The suite stays green on Python 3.12 and 3.14 (CLAUDE.md). If ggwave will not
build on 3.12, its tests skip there, and the docs say which versions were
verified.

**By hand, before it ships.** CLAUDE.md requires every documented command
and output to be run, and here that means real air. The documented outputs
come from these runs:

1. Laptop speaks, a second device listens: either a second laptop running
   `liturgy binharic`, or a phone voice memo decoded with
   `liturgy binharic memo.m4a`. Both registers.
2. A phone plays a WAV made with `-o`, and the laptop listens. Both
   registers. **This is the untested case behind the 2x choice.** If the
   spoken register fails from a phone speaker, stop and bring it back to the
   user rather than changing the format.
3. A litany spoken fast with a burst masked (say, a hand over the speaker),
   then spoken slowly, completes.

## Documentation

The text is drafted in full in
**`design/specs/2026-11-09-liturgy-binharic-docs.md`**, for the five surfaces
(`docs/LIBER-LITURGIAE.md` first, then `docs/liber-liturgiae.html`,
`README.md`, `docs/index.html`, `docs/liturgy-data-slate.html`). The builder
copies it in, replaces each sketched output with the real run, and removes
each `<!-- builder: ... -->` comment as its claim is confirmed.

- **The lore frame is the user's:** the cant is a broken Standard Template
  Construct, recovered and adapted. The slow cant survived whole (ggwave as it
  ships); the quick cant was rebuilt (the 2x sample-rate trick); a chant fails
  at the mend. This gives a failure such as the phone speaker's an
  explanation inside the lore. Three rules keep it honest: the lore never
  blames ggwave, which is credited by name, link and licence; every failure
  the lore explains is also named plainly, with its cause and its remedy; and
  the lore stays in the epigraphs and an occasional sentence.
- **Chapter XI:** a new section, *binharic: the litany spoken in the machine
  cant*, and the chapter's count of verbs.
- **Chapter IX:** after `anoint` lands, a line in its history of how the
  reserved names were spent: `binharic` was never reserved.
- **Chapter II** does not change. It has no list of extras; each verb's own
  section carries its install line, as `anoint`'s does.
- **README**, with **`docs/index.html`** mirroring its claims: the extras,
  the verb counts, a condensed section, and the phone page under *What's not
  built yet*.
- **Data slate:** the verbs paragraph and a condensed entry.
- Every command and output shown is run for real, over the air (see
  *Testing*).

**Order:** these edits overlap `anoint`'s (the verb count, Chapter IX), so
`anoint` merges to `main` first, and this is built on `main` after it.
(Settled with the user.)

## Evidence

A throwaway spike (2026-11-07 and 2026-11-09, macOS arm64, Python 3.14,
ggwave 0.4.3, sounddevice). Payload: `examples/constructs.lit`, 715 bytes,
compressed to 382, in 3 bursts. Timings include the lead-in and gaps. Full
notes: `binharic-chant-spike-findings.md` in the session notes folder.

**From file:** ordinary ggwave decoded at 1x (15.3 s), 2x (8.4 s) and 3x
(6.1 s), but not at 4x and above. Dual-tone decoded up to 7x (6.8 s).
ggwave's `fast` mode decoded at 1x (27.1 s). Ten receivers ran at once, one
per speed; only the right one ever decoded.

**Simulated rooms** (4 randomised rooms per cell; "ordinary room" means
16 kHz speaker roll-off, RT60 0.4 s echo, 10 dB noise and 100 ppm clock
drift together):

| | Clean | Weak speaker | Mild echo | Harsh echo | 0 dB noise | Clock drift | Ordinary room | Bad room |
|---|---|---|---|---|---|---|---|---|
| ordinary 2x (spoken) | 4/4 | 4/4 | 4/4 | 2/4 | 4/4 | 4/4 | 4/4 | 0/4 |
| ordinary 3x | 4/4 | 4/4 | 4/4 | 1/4 | 4/4 | 4/4 | 4/4 | 0/4 |
| `fast` 1x (spoken slowly) | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| dual-tone 5x | 4/4 | 4/4 | 3/4 | 0/4 | 0/4 | 4/4 | 0/4 | 0/4 |

**Over the air:**

- MacBook speakers to the same MacBook's microphone, captured with
  `sounddevice`: ordinary 1x, 2x and 3x, dual-tone 4x to 7x, and `fast` 1x all
  decoded, down to 3% playback volume.
- iPhone speaker to the MacBook's microphone: ordinary 1x decoded perfectly,
  twice. Ordinary 3x failed twice: start and end markers and lengths were
  found, but only about half the tones were right, because of the phone
  speaker's roll-off measured above.
- Not tested: 2x and `fast` 1x from a phone speaker; a phone recording a
  laptop.

**Phone recordings** (ffmpeg's AAC encoder): ordinary 1x and 2x and `fast` 1x
survive 64 kbps; 3x needs 96 kbps; nothing survives 32 kbps.

## Calls made without the user

Each is marked *(My call)* above, for checking:

1. Spoken register at 2x, not the 3x the user chose, after the phone test.
2. The burst format: the `0xB1` magic byte, and the name inside the
   compressed blob.
3. Only a plain `.lit` file name is taken from the air (no separators, no
   `:`, no control characters); anything else becomes `heard.lit`, and an
   intact litany is never discarded for its name.
4. Nothing is overwritten; without `-o`, a free name in the `hymn-2.lit`
   series.
5. Listening has no timeout.
6. The device is named, and there is no device option.
7. A warning when the microphone hears exact silence.
8. Bits scroll as each burst is sung.
9. No numpy; ggwave pinned below 0.5.
10. `-o` writes WAV only.
11. A litany is chanted as it is, with no compile check.
12. *(Now settled with the user: `anoint` merges to `main` first.)*
13. `sounddevice` is required only to play aloud or listen live.
14. The documentation is drafted in `design/specs/`, not in `docs/`, until
    the command exists and its outputs can be run.

## Left to the builder

- Status-line wording, and how the scrolling bits are paced and laid out.
- Silence lengths, volume, and how exact-zero input is detected.
- How the verb is split into functions inside `binharic.py`.
- How a non-WAV recording is piped through `ffmpeg`, and how WAVs at other
  rates or with more channels are read (ggwave resamples any input rate it
  is given).
- Whether `--slowly` without a file is refused by argparse or by the verb.
