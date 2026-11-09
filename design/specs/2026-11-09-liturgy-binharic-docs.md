# Liturgy Binharic: Documentation Draft

**Date:** 2026-11-09
**Status:** Draft. It waits for the build.
**Belongs to:** Spec VII, `2026-11-09-liturgy-binharic-design.md`.

This is the text for the five doc surfaces, written before the command exists.
The builder copies it into `docs/` and `README.md` when `binharic` is built.
It is kept here, not in `docs/`, for two reasons: `docs/` is the published
site, and CLAUDE.md requires every documented command and output to be run
before it ships.

## How to use this draft

- Every output block is a sketch made from the spec. Each one has a
  `<!-- builder: ... -->` comment above it. Replace each sketch with the real
  run, from real air (the spec's *Testing*, by hand), then remove the comment.
  None of these comments ships.
- Some sentences state a result that is not yet tested. These also carry a
  `<!-- builder: ... -->` comment. The most important is the 2x run from a
  phone speaker. If that run fails, stop and bring it back to the user, as the
  spec says. Do not ship the sentence.
- `docs/liber-liturgiae.html` renders the LIBER text below and has no text of
  its own. Render it per `docs/STYLE-COGITATOR.md`.
- Before you finish, grep the five surfaces for every count of verbs
  (`eight`, `EIGHT`, `Eight`) and for the README anchor that names the
  tooling verbs. Each changes.
- The spec's *Documentation* section listed Chapter II. Chapter II has no
  list of extras: each verb's own section carries its install line, as
  `anoint`'s does. So Chapter II does not change.

## The lore frame: a broken STC, adapted

The user's framing. In the lore, the cant is a Standard Template Construct
(STC) recovered from the pattern-archive, broken. The slow cant survived
whole. The quick cant was rebuilt by the Magi from what remained. A chant
fails, when it fails, at the mend. This gives a failure, such as the phone
speaker that could not carry the high tones, an explanation inside the lore.

It maps exactly onto the facts:

| In the lore | In fact |
|---|---|
| The STC | ggwave, by Georgi Gerganov, MIT licence |
| The slow cant, which survived whole | ggwave's `fast` protocol, used as it ships (spoken slowly) |
| The quick cant, rebuilt from what remained | ggwave's fastest protocol played at twice its speed, by sample rate (spoken) |
| A chant fails at the mend | The doubled tones are high and short. Small speakers lose high tones and echo smears short ones. |

Three rules keep the frame honest:

1. **The lore never blames ggwave.** ggwave is credited by name, link and
   licence wherever the verb is introduced, and the docs say plainly that the
   break is a story.
2. **Every failure the lore explains is also named plainly,** with its
   measured cause and its remedy (usually `--slowly`).
3. **The lore lives where the LIBER already keeps it:** the italic
   epigraphs, and a sentence here and there. The plain text does the work.

---

## 1. `docs/LIBER-LITURGIAE.md`

### 1a. Chapter XI, the epigraph and the list of verbs

Replace the epigraph's first two sentences and the paragraph under it.

Before (as on the `anoint` branch):

```
*Two verbs chant. Seven do not. An eighth chants only what you wrote to be
chanted. ...*

`augur`, `transcribe`, `forge`, `consecrate`, `sanctify`, `prove`, `purge`
and `anoint` are the built tooling verbs. ...
```

After:

```markdown
*Two verbs chant. Eight do not. A ninth chants only what you wrote to be
chanted. An adept who only ever chants learns of his errors from the
machine, at the hour the machine chooses. These are the rites of asking
first.*

`augur`, `transcribe`, `forge`, `consecrate`, `sanctify`, `prove`, `purge`,
`anoint` and `binharic` are the built tooling verbs. `augur` reads a litany,
`transcribe` writes one, `forge` compiles one without chanting it,
`consecrate` checks the seals across all of them, `sanctify` sets one's form
in order, `purge` clears what chanting left behind, `anoint` renders one as
a native executable, and `binharic` speaks one aloud and hears it back.
`prove` is the exception that does run a litany, but only the trials you
wrote to be run.
```

### 1b. Chapter XI, the new section, after `anoint`'s

````markdown
### binharic: the litany spoken in the machine cant

*In the lowest stacks of the pattern-archive lay a Standard Template
Construct that no adept had woken in living memory: the pattern by which the
machines of the Age of Technology spoke to one another across a room, in tone
and not in wire. It was broken. The slow cant had survived whole. The quick
cant had not, and the Magi rebuilt it from what remained, which is as near to
innovation as the Mechanicus permits itself. The cant is sung again. Where it
fails, it fails at the mend.*

`binharic` sends a litany through the air. One machine speaks it as bursts
of tones. A second machine in the same room hears them and writes the litany
back out, byte for byte. Two laptops will do, or a laptop and a phone. It is
a gimmick, offered as one, and it is slow, as the lore says Binharic is.

The pattern is real, and it is not broken: it is
[ggwave](https://github.com/ggerganov/ggwave), by Georgi Gerganov, under the
MIT licence, which turns short messages into tones and back. The break is a
story. The mend is real, and it is ours. The slow cant is ggwave as it
ships. The quick cant is ggwave's fastest mode played at twice its own speed,
a trick of sample rates that ggwave does not offer itself, and it is where a
chant most often fails. *When the chant is not heard*, below, names each
cause plainly.

One verb does both jobs, and its argument decides which: a `.lit` file is
spoken, any other file is a recording to hear, and no file at all means
listen on the microphone.

<!-- builder: sketch; replace with the real run -->
```
$ liturgy binharic hymn.lit
++ SPEAKING hymn.lit IN BINHARIC ++
   397 bytes in 3 bursts, about 8 s, through MacBook Pro Speakers
   burst 1 of 3  10110001 00000000 00000011 01111000 11011010 ...
   burst 2 of 3  10110001 00000001 00000011 ...
   burst 3 of 3  10110001 00000010 00000011 ...
++ hymn.lit IS SPOKEN ++
```

The bits scroll as each burst is sung. They are the holy 0 and 1 of the
burst itself. Each tone carries several of them at once, so they are not
heard one by one, and they are shown instead.

The chant carries one file: its contents, compressed, and its name
(`hymn.lit`, never its path). A litany that imports other litanies arrives
alone. Nothing is compiled or checked first, so a broken litany arrives
exactly as broken as it left.

The device that speaks is named on the second line, every time. In testing,
a chant went silently into a pair of earphones while the room heard nothing.
There is no option to choose a device: change the system's default output.

`-o hymn.wav` (`--out`) writes the chant to a WAV file instead of playing it,
so that a phone, or anything else that plays sound, can speak it later. Only
`.wav` is written.

### The two registers

*A tech-priest may speak, or speak slowly. The cant is the same; only the
patience differs.*

| Register | Asked for with | Tones | Each tone lasts | `hymn.lit` takes |
|---|---|---|---|---|
| spoken | (the default) | 3,750 to 12,750 Hz | 32 ms | about 8 s |
| spoken slowly | `--slowly` | 1,875 to 6,375 Hz | 128 ms | about 27 s |

The listener hears both registers at once and does not need to be told
which one is being spoken.

Spoken slowly is ggwave's `fast` mode, untouched. Spoken is ggwave's fastest
mode, generated at half the sample rate and played at the full one, so that
every pitch doubles and every tone lasts half as long; the listener reverses
it. Nothing faster is possible. A recording made at 48,000 samples a second
holds nothing above 24 kHz, and three times the speed already needs tones up
to 19 kHz.

### Hearing

<!-- builder: sketch; replace with the real run -->
```
$ liturgy binharic
++ HEARKENING ON MacBook Pro Microphone ++
   burst 1 of 3 heard (spoken)
   burst 3 of 3 heard (spoken)
   burst 2 of 3 heard (spoken slowly)
++ hymn.lit IS HEARD: ./hymn.lit (715 bytes) ++
```

It listens until a whole litany has arrived, or until Ctrl-C. There is no
timeout. A burst heard in either register counts, so a chant spoken quickly
and then spoken again slowly completes from the pieces of both, as the run
above did. Interrupted with bursts still missing, it names them and exits 1:

```
++ THE CHANT IS INCOMPLETE: burst 2 of 3 was never heard ++
```

A recording is heard the same way, from a file:

```
$ liturgy binharic memo.m4a
```

A WAV file needs nothing more. Any other format, a phone's voice memo among
them, is converted with `ffmpeg`, which must be on the path; without it the
command refuses and says that a WAV would do. A recording that ends before
the litany is complete names the missing bursts and exits 1.

A phone takes part through its own recorder and player: it records a voice
memo that a laptop then hears, or it plays a WAV that `-o` wrote. A page
that lets a phone speak and hear the cant by itself is not written yet.

### What is heard is written, never chanted

*What comes through the air comes from whoever stood in the room.*

Anyone in the room can speak to the microphone, so the name and the contents
of a heard litany are both treated as strangers.

- **It is written, and nothing more.** `binharic` does not chant what it
  hears, and does not anoint it. That is yours to do, with
  `liturgy chant hymn.lit`, once you have read it.
- **The name is used only if it is a plain file name** ending in `.lit`: no
  directory separator of either kind, no `:`, no control character, not
  beginning with a dot, and no longer than 255 bytes. Any other name is
  replaced with `heard.lit`, and the output says so.
- **It is written in the current directory,** or wherever `-o PATH` says.
- **Nothing is overwritten.** With `-o`, an existing file is refused before
  listening begins, while nothing has been heard yet. Without `-o`, the name
  is known only at the end, and refusing then would throw away a chant you
  sat through; the litany goes to the first free name in the series
  `hymn-2.lit`, `hymn-3.lit`, and the output says so.
- **A damaged litany is never written.** Every burst carries its own error
  correction, and the whole litany carries a checksum. If the checksum fails,
  the bursts are dropped with `++ THE CHANT IS CORRUPTED ++`, and listening
  goes on, since another speaking may follow. It is the exact litany or
  nothing.

### When the chant is not heard

*The Magi mended the quick cant with what they had, and a mended cant asks
more of the vox-caster that sings it. A lesser vox-caster cannot give it.
The machine spirit hears half a burst, and half a burst is nothing.*

Plainly, these are the causes found in testing, and what to do about each:

- **A small speaker.** Small speakers lose high tones. One phone's speaker,
  measured, fell away above about 13.5 kHz: 18 dB down at 15 kHz, 48 dB down
  at 18 kHz. The spoken register
  reaches 12.75 kHz, close to that edge; a version spoken three times faster
  needed 19 kHz, and failed from that phone for exactly this reason. That is
  why the spoken register is twice the speed and no more. If a phone, or any
  small speaker, speaks and nothing is heard, speak slowly: the slow
  register's tones stop at 6,375 Hz.
  <!-- builder: the 2x run from a phone speaker is not yet done. State its result here. If it failed, stop: the spec says to bring it back to the user. -->
- **Echo.** In a hard, bare room, each tone rings on into the next. In
  simulated rooms with heavy echo, the spoken register's 32 ms tones failed
  more often than not, and the slow register's 128 ms tones never failed. In an echoing room, speak
  slowly.
- **The wrong speaker.** If the second line names earphones, the room heard
  nothing. Change the system's default output and speak again.
- **A microphone that may not listen.** A program denied the microphone on
  macOS is handed perfect silence, which looks exactly like a quiet room. A
  few seconds of it produce a warning that points at the microphone
  permission, in System Settings, under Privacy & Security.
  <!-- builder: replace with the real warning text -->
- **A voice memo squeezed too hard.** A recording compressed to 64 kbit/s
  keeps both registers; one compressed to 32 kbit/s keeps neither. (Measured
  with `ffmpeg`'s AAC encoder, not with a phone's own.)
- **A burst lost to a cough or a door.** Speak again, in either register. The
  listener keeps what it already has and waits only for what is missing.

### The extra binharic needs

ggwave and `sounddevice` are an optional extra. The core install still has
no dependencies.

```
$ pip install 'liturgy[binharic]'
```

ggwave ships as source only, so installing it needs a C++ compiler. It was
built on Python 3.12 and 3.14. `sounddevice` brings PortAudio with it on
macOS and Windows; on Linux the system's own is needed (`libportaudio2` on
Debian and Ubuntu). Writing a WAV with `-o`, and hearing a WAV file, need
only ggwave. `sounddevice` is needed only to play aloud or to listen live.

Without the extra, the verb refuses before doing any work:

<!-- builder: sketch; replace with the real refusal -->
```
++ CANNOT SPEAK BINHARIC: ggwave is not installed ++
   binharic needs it:  pip install 'liturgy[binharic]'
```

Each other refusal is one `++ CANNOT ... ++` line, before any work is done:
a file that does not exist; `--slowly` with nothing to speak; a litany too
long for 255 bursts, about 35 KB once compressed, or ten minutes of chanting
(the message says how many it would need); a `-o` that is not a `.wav` when
speaking, or an existing file or a missing directory when hearing; a
recording that is not WAV with no `ffmpeg` on the path; and no sound device
at all, as on a server.

The exit status is 0 when a litany was spoken, or heard and written, and 1
when anything was refused or the chant was left incomplete.

Only macOS has been run by hand. Linux and Windows should work wherever
ggwave builds and PortAudio finds a device, and that is all that is claimed
for them.

### Why the cant is not two tones

The lore's Binharic is a cant of 0 and 1, and the plainest way to sing that
is two pitches, one for each. It was considered and set aside. The hard part
of any such cant is the hearing, not the singing, and two pitches would need
a decoder written and tested twice: once in Python, and once more for the
phone page still to come. ggwave already hears in both. So the 0s and 1s are
kept where they can still be seen, scrolling on the screen as they are sung.
````

### 1c. Chapter IX, *How each reserved verb name was spent*

Add a paragraph after the paragraph that ends "No reserved verb name
remains.":

```markdown
`binharic` was never on the list. It came after the last reserved name was
spent, and it was named on the day its feature was designed, which is the
reverse of the order this list was kept in.
```

---

## 2. `docs/liber-liturgiae.html`

It renders sections 1a, 1b and 1c and has no text of its own. Render the
epigraphs in secondary olive italic, the refusals and the `CORRUPTED` and
`INCOMPLETE` lines in binary red, and inline code in cyber-amber, per
`docs/STYLE-COGITATOR.md`.

---

## 3. `README.md`

### 3a. The extras, after the install

```markdown
That installs the `liturgy` console script. Five optional extras exist and the
core needs none of them: `.[archetypes]` (mypy, for `augur --archetypes`),
`.[trials]` (pytest, for `prove`), `.[anoint]` (Nuitka, for `anoint`),
`.[binharic]` (ggwave and sounddevice, for `binharic`) and `.[highlight]` (the
Pygments lexer).
```

### 3b. The count of verbs, under `chant` and `commune`

The link text becomes `nine tooling verbs`, and its anchor becomes
`#augur-transcribe-forge-consecrate-sanctify-prove-purge-anoint-and-binharic`.

### 3c. The heading and the opening of the tooling section

```markdown
## `augur`, `transcribe`, `forge`, `consecrate`, `sanctify`, `prove`, `purge`, `anoint` and `binharic`

Nine tooling verbs are built. They do not chant your litany; they read it,
translate into it, compile it, render it as an executable, speak it aloud or
clean up after it. (`prove` runs only the trials you wrote to be run.)
```

### 3d. The new subsection, after `anoint`'s

````markdown
### `binharic`: speak a litany aloud, and hear one

`binharic` sends a litany through the air as bursts of machine tones. One
machine speaks; a second in the same room listens and writes the litany back
out, byte for byte. In the lore the cant is a broken STC, recovered from the
pattern-archive and mended by the Magi. In fact it is
[ggwave](https://github.com/ggerganov/ggwave) (Georgi Gerganov, MIT), which is
not broken: the mend is ggwave's fastest mode played at twice its own speed.
It is a gimmick, and slow, as the lore says Binharic is.

```
$ pip install 'liturgy[binharic]'
```

A `.lit` file is spoken, any other file is a recording to hear, and no file
means listen on the microphone:

<!-- builder: sketch; replace with the real run -->
```
$ liturgy binharic hymn.lit
++ SPEAKING hymn.lit IN BINHARIC ++
   397 bytes in 3 bursts, about 8 s, through MacBook Pro Speakers
   burst 1 of 3  10110001 00000000 00000011 01111000 11011010 ...
   burst 2 of 3  10110001 00000001 00000011 ...
   burst 3 of 3  10110001 00000010 00000011 ...
++ hymn.lit IS SPOKEN ++
```

<!-- builder: sketch; replace with the real run -->
```
$ liturgy binharic
++ HEARKENING ON MacBook Pro Microphone ++
   burst 1 of 3 heard (spoken)
   burst 3 of 3 heard (spoken)
   burst 2 of 3 heard (spoken slowly)
++ hymn.lit IS HEARD: ./hymn.lit (715 bytes) ++
```

| Register | Asked for with | Tones | Each tone lasts | `hymn.lit` takes |
|---|---|---|---|---|
| spoken | (the default) | 3,750 to 12,750 Hz | 32 ms | about 8 s |
| spoken slowly | `--slowly` | 1,875 to 6,375 Hz | 128 ms | about 27 s |

The listener hears both registers at once, and a burst heard in either one
counts, so a chant spoken quickly and then slowly completes from the pieces of
both. `-o hymn.wav` writes the chant to a WAV instead of playing it, for a
phone to play later; `liturgy binharic memo.m4a` hears a recording (anything
but WAV needs `ffmpeg`).

What is heard is treated as a stranger, because anyone in the room can speak:

- It is written, never chanted or anointed. That is yours to do.
- The name is used only if it is a plain `.lit` file name, with no path in it;
  otherwise the litany is written as `heard.lit`.
- Nothing is overwritten: an existing `-o` target is refused before listening,
  and otherwise the litany goes to `hymn-2.lit`, `hymn-3.lit`, and so on.
- A damaged litany is never written. The bursts are dropped with
  `++ THE CHANT IS CORRUPTED ++`, and listening goes on.

When nothing is heard, the cause is usually one of these, and the remedy for
the first two is `--slowly`:

- **A small speaker.** One phone's speaker fell away above about 13.5 kHz
  (48 dB down at 18 kHz). The spoken register reaches 12.75 kHz; the slow one stops at
  6,375 Hz. <!-- builder: state the result of the 2x run from a phone speaker -->
- **Echo.** In a bare, hard room the spoken register's 32 ms tones smear;
  the slow register's 128 ms tones survived every simulated room.
- **The wrong output.** The command names the device it speaks through; if
  that is a pair of earphones, change the system default.
- **No microphone permission.** macOS hands a refused program perfect
  silence, and the command warns when it hears nothing at all.

Exit status is 0 when a litany was spoken, or heard and written, and 1
otherwise. Only macOS has been run by hand.
````

### 3e. *What's not built yet*

Add a paragraph after the paragraph that begins "No reserved verb name
remains.":

```markdown
Spec VII adds a ninth verb outside Spec III's list, `binharic`, named when
it was designed rather than reserved. What it designs and does not build is
the phone page that would let a phone speak and hear the cant by itself;
until then a phone takes part through its own recorder and player.
```

---

## 4. `docs/index.html`

It mirrors the README's claims. Three edits:

- **`:status:`**, a new line after Spec V's:
  `SPEC VII (BINHARIC): A BROKEN STC, ADAPTED; THE LITANY SPOKEN ALOUD`.
- **The extras paragraph:** `THREE MORE EXTRAS` becomes `FOUR MORE EXTRAS`,
  and the list ends `... .[anoint] THE NUITKA THAT anoint USES TO RENDER A
  LITANY AS A NATIVE EXECUTABLE, AND .[binharic] THE GGWAVE AND SOUNDDEVICE
  THAT binharic USES TO SPEAK A LITANY ALOUD.` (move the `AND`).
- **The Chapter XI link:** `THE EIGHT TOOLING VERBS` becomes
  `THE NINE TOOLING VERBS`, and the list ends `... anoint RENDERS A LITANY AS
  A NATIVE EXECUTABLE, binharic SPEAKS ONE ALOUD AND HEARS IT BACK.`

---

## 5. `docs/liturgy-data-slate.html`

### 5a. The verbs paragraph of section [VII]

```html
<p class="desc">NINE TOOLING VERBS ARE BUILT.
<span class="lower amber">augur</span> READS A LITANY, <span class="lower amber">transcribe</span> WRITES
ONE, <span class="lower amber">forge</span> COMPILES ONE WITHOUT CHANTING IT,
<span class="lower amber">consecrate</span> CHECKS THE SEALS ACROSS ALL OF THEM,
<span class="lower amber">sanctify</span> SETS ONE'S FORM IN ORDER,
<span class="lower amber">prove</span> RUNS THE TRIALS,
<span class="lower amber">purge</span> CLEARS WHAT CHANTING LEFT BEHIND,
<span class="lower amber">anoint</span> RENDERS A LITANY AS A NATIVE EXECUTABLE, AND
<span class="lower amber">binharic</span> SPEAKS ONE ALOUD AS MACHINE TONES AND HEARS IT BACK.
NO RESERVED VERB NAME REMAINS.</p>
```

### 5b. A new section, after `anoint`'s

```html
<section>
<pre class="rule">--------------------------------------------------------------------------------</pre>

<div class="directive">
<pre><span class="dim">.. function::</span> <span class="sig">liturgy binharic [FILE] [--slowly] [-o PATH]</span>

   <span class="ok">SPEAKS A LITANY AS BURSTS OF MACHINE TONES, OR HEARS ONE AND WRITES IT
   BACK OUT, BYTE FOR BYTE. A BROKEN STC, ADAPTED: GGWAVE (GEORGI GERGANOV,
   MIT), WHICH IS NOT BROKEN, WITH ITS FASTEST MODE SUNG AT TWICE ITS SPEED.</span>

   <span class="field">:argument <b>FILE</b>:</span> A .LIT IS SPOKEN. ANY OTHER FILE IS A RECORDING TO HEAR.
                   NO FILE: LISTEN ON THE MICROPHONE.
   <span class="field">:option <b>--slowly</b>:</span> THE SLOW REGISTER. LOWER TONES, FOUR TIMES LONGER EACH,
                     ABOUT 27 S WHERE THE SPOKEN REGISTER TAKES 8. IT SURVIVES
                     ECHO AND SMALL SPEAKERS. THE LISTENER HEARS BOTH AT ONCE.
   <span class="field">:option <b>-o, --out PATH</b>:</span> SPEAKING: A .WAV TO WRITE INSTEAD OF PLAYING.
                           HEARING: WHERE THE LITANY GOES.
   <span class="field">:requires:</span> GGWAVE AND SOUNDDEVICE, AN OPTIONAL EXTRA: pip install 'liturgy[binharic]'.
              GGWAVE NEEDS A C++ COMPILER TO INSTALL. A RECORDING THAT IS
              NOT WAV NEEDS FFMPEG.
   <span class="alert">:never:</span> CHANTS WHAT IT HEARS, WRITES A DAMAGED LITANY, OR OVERWRITES A
          FILE. A NAME THAT IS NOT A PLAIN .LIT FILE NAME BECOMES heard.lit.
   <span class="alert">:fails:</span> MOST OFTEN AT THE MEND: SMALL SPEAKERS LOSE THE SPOKEN REGISTER'S
          HIGH TONES, AND ECHO SMEARS ITS SHORT ONES. SPEAK SLOWLY.
   <span class="field">:returns:</span> 0 IF SPOKEN, OR HEARD AND WRITTEN. 1 IF REFUSED OR INCOMPLETE.</pre>
</div>

<!-- builder: sketch; replace with the real run -->
<pre>
<span class="dim">$</span> liturgy binharic hymn.lit
++ SPEAKING hymn.lit IN BINHARIC ++
   397 bytes in 3 bursts, about 8 s, through MacBook Pro Speakers
   burst 1 of 3  10110001 00000000 00000011 01111000 11011010 ...
   ...
++ hymn.lit IS SPOKEN ++
<span class="dim">$</span> liturgy binharic
++ HEARKENING ON MacBook Pro Microphone ++
   burst 1 of 3 heard (spoken)
   burst 3 of 3 heard (spoken)
   burst 2 of 3 heard (spoken slowly)
++ hymn.lit IS HEARD: ./hymn.lit (715 bytes) ++
</pre>

<p class="desc">CHAPTER XI OF THE LIBER SETS DOWN THE REGISTERS, THE RULES FOR WHAT IS HEARD, AND EACH CAUSE OF A
CHANT THAT IS NOT HEARD.</p>
</section>
```
