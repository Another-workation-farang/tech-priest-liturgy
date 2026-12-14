# Liturgy

Liturgy is a superset of Python whose surface syntax is the ritual language
Warhammer 40,000 tech-priests use to address machine spirits. `if` becomes
`should`, `def` becomes `rite`, `except` becomes `curse`, and so on for every
keyword Python has, but underneath, it is still Python. A `.lit` file
tokenizes, has its keywords aliased back to their Python spellings, and
compiles exactly the way a `.py` file would, so everything you already know
about control flow, closures, exceptions, and the rest of the language
carries over unchanged.

**[Read the Liber Liturgiae](https://another-workation-farang.github.io/tech-priest-liturgy/)**:
the full language reference, plus a one-page data-slate of every verb and
alias.

The joke is the reason to start, but it is not really the point. Doing it
honestly (matching line numbers in tracebacks, correct column carets under a
syntax error, an import hook that behaves like a real one, a REPL that can
tell "unfinished" apart from "wrong") turns into a fairly thorough tour of
how CPython actually loads and runs source. That tour is the part worth the
time.

> ## Do not use this in production
>
> Liturgy is a toy, built for fun and for the excuse it gave to go rummaging
> around in CPython's import machinery. It is not a serious language and it is
> not maintained as one.
>
> It is **incomplete**: Spec V's reading of whether an archetype is *true*
> does not follow imports, so it judges one litany at a time.
>
> It is **breakable**. Some of it is documented: naming a variable `span` or
> `measure` (or `discern`, or any of the eleven quiet words) silently shadows
> the name it aliases and fails somewhere else entirely,
> `consecrated` cannot stop `setattr` or `globals()`, and any word Liturgy
> reserves is a word your program may not use as an identifier. Every rite
> must now declare an archetype for each parameter and for its return, and
> every `consecrated` binding must declare one too, so a litany written
> before that rule no longer compiles until it is annotated or marked
> `unsanctioned`. `augur` will
> now find that first class of sharp edge for you, which is not the same as
> the sharp edge not being there. The rest is the ordinary risk of a project
> written in a few days by one person and reviewed by nobody who has to live
> with it.
>
> Run it on prayers you would not mind losing.

## Ave Omnissiah

Save this as `hello.lit`:

```
intone("Ave Omnissiah")
```

then:

```
$ liturgy chant hello.lit
Ave Omnissiah
```

`intone` is Liturgy for `print`. `chant` is Liturgy for "run this file."

## Installation

Liturgy needs Python 3.12 or later (see [why](#why-python-312) below) and
has no runtime dependencies of its own.

```
$ git clone git@github.com:Another-workation-farang/tech-priest-liturgy.git
$ cd tech-priest-liturgy
$ python3.12 -m venv .venv
$ source .venv/bin/activate
$ pip install -e .
```

That installs the `liturgy` console script. Five optional extras exist and the
core needs none of them: `.[archetypes]` (mypy, for `augur --archetypes`),
`.[trials]` (pytest, for `prove`), `.[anoint]` (Nuitka, for `anoint`),
`.[binharic]` (ggwave and sounddevice, for `binharic`) and `.[highlight]` (the
Pygments lexer).

## `chant` and `commune`

These two run litanies; the [nine tooling verbs](#augur-transcribe-forge-consecrate-sanctify-prove-purge-anoint-and-binharic)
further down read, translate and tidy them. `chant <file.lit> [args...]`
executes a Liturgy file the way
`python file.py` executes a Python one: the file becomes `__main__`,
`sys.argv` is set up the same way, and a plain `introit:` block at the bottom
Liturgy's own spelling of `if __name__ == "__main__":`: works exactly as
expected (see `examples/fibonacci.lit`).

`commune` opens an interactive session, Liturgy's REPL:

```
$ liturgy commune
++ COMMUNION ESTABLISHED ++
++ cogitator 3.14.7 attends your litanies ++
>>> intone("Ave Omnissiah")
Ave Omnissiah
>>>
++ communion ended. the Omnissiah is served. ++
```

(exit with Ctrl-D.) It handles multi-line input the same way the standard
REPL does: an open `should` block or an unclosed bracket just waits for the
rest, rather than complaining.

## Importing a litany from plain Python

Everything above goes through the `liturgy` command, and that is the only
place the import hook gets installed: `chant`, `commune` and `prove` each
install it on the way in. Any other Python entry point cannot see a `.lit`
file at all:

```
$ python -c "import mymod"        # mymod.lit is right there
ModuleNotFoundError: No module named 'mymod'
```

If you want `.lit` importable from an ordinary `python`, a web server, a
notebook, or anything else that is not our CLI, install the hook into the
environment with a `.pth` file. Python executes any line in a `.pth` that
starts with `import`, at interpreter start:

```bash
echo 'import liturgy.loader; liturgy.loader.install()' > "$(python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')/liturgy-hook.pth"
```

After that, litanies import like anything else:

```
$ python -c "import mymod; print(mymod.greet())"
ave, Omnissiah
```

Delete the file to undo it; there is no other state, and the previous
behaviour comes straight back.

Three things to know before you do this:

- **It costs every interpreter start in that environment**, whether or not
  litanies are involved: about 10-20ms here, mostly `importlib.metadata`.
  A bare `python -c "pass"` went from ~0.02s to ~0.03s.
- **It is per-environment**, and it writes into site-packages. Do it in a
  virtualenv, not a system Python.
- **It gets you imports, not test collection.** Plain `pytest` still reports
  `no tests ran` for a `test_*.lit`, because collection is a separate hook
  from importing. Use [`prove`](#prove-run-a-litanys-trials), or the
  `conftest.py` it replaces.

There is no verb for this. `anoint` was the obvious name, and it was spent
elsewhere: it anoints a *litany*, rendering it as a native executable (see
[`anoint`](#anoint-render-a-litany-as-a-native-executable)).

## Codices: a package of litanies

A single `.lit` file is a litany. A directory of them with an `__init__.lit`
inside is an ordinary Python package, and the bound collection has a name of
its own: a **codex**.

```
reliquary/            sanctum/
    __init__.lit          __init__.py
    conf.lit              orison.lit
    relics.lit
    tally.py
```

`__init__.lit` is the codex's own litany: it runs when the codex is first
imported, and the names it binds are the codex's names:

```
within .relics invoke waken


rite bless(name: str) -> str:
    render f"Ave Omnissiah, {name}"
```

All three import forms work, and each is just the Python one spelled in the
ritual tongue:

```
within reliquary invoke bless               # from the codex's own litany
within reliquary.relics invoke waken        # a submodule, through the dot
within .relics invoke waken                 # relative, written inside the codex
```

The relative form is the first line of `__init__.lit` above, which is why
`waken` is reachable as `reliquary.waken` as well as `reliquary.relics.waken`.

**Both file kinds mix, in both directions.** A `.py` submodule can sit inside
a `.lit` codex, and a `.lit` submodule inside a `.py` package, and `tally.py` and
`orison.lit` above are each of those:

```
within reliquary.tally invoke tally
within sanctum.orison invoke orison
```

That falls out of a decision the loader already made. The path hook Liturgy
registers carries the standard loader details (`ExtensionFileLoader`,
`SourceFileLoader` and `SourcelessFileLoader`) alongside its own, because a
hook carrying only the `.lit` details would still match every directory,
shadow the stdlib `FileFinder`, and break every `.py` import in the program.
The same tuple that keeps ordinary Python working is what lets one directory
hold both kinds of file, so mixing them cost nothing and was never a separate
feature.

```
$ liturgy chant prayer.lit
Ave Omnissiah, Magos
relic 1 wakened
relic 2 wakened
3
spoken in the sanctum
```

The tooling verbs all take directories already, so a codex needs nothing
special from any of them. `forge` writes ordinary `.pyc` files under
`reliquary/__pycache__/`, exactly where the import machinery looks:

```
$ liturgy forge reliquary/
   forged reliquary/__init__.lit
   forged reliquary/conf.lit
   forged reliquary/relics.lit
++ 3 litanies forged ++
```

`augur reliquary/` reads every litany beneath it, and every `.py` file too.
And `consecrate`, which walks the whole tree rather than one compilation unit,
traces a seal set inside a codex to a breach written outside it:

```
$ liturgy consecrate --plain .
override.lit:3:6: PORT is consecrated in reliquary/conf.lit line 1 and assigned here
```

There is no `codex` keyword and there will not be one. Every Liturgy word
aliases a Python spelling, and Python has no keyword for a package to alias:
a package is a directory, declared by a file being present rather than by any
statement. `__init__.lit` is fixed for the same reason: it is the name the
import machinery looks for, and renaming it to something more fitting would
just mean the machinery stops finding it. `codex` is prose, and prose only.

## The superset promise

> **All valid Python is valid Liturgy, except programs that use a Liturgy word
> as an identifier.** Liturgy reserves more words than Python does.

That second sentence is the entire mechanism. Aliasing runs one direction
only, Liturgy word to Python word, so `print` and `def` still work fine
inside a `.lit` file; nothing stops you from writing plain Python if you
want to. The only way to break is to use one of Liturgy's own words (`rite`,
`should`, `intone`, and the rest of the table below) as a variable,
function, or class name, the same way ordinary Python won't let you name
something `def`.

Three exceptions keep this from breaking on real code you do not control:

- A word immediately after a `.` is never substituted, so `template.render()`
  stays `template.render()` instead of becoming `template.return()`.
- A word in keyword-argument position (`name=`) inside a call is never
  substituted, so `func(intone=True)` does not turn into `func(print=True)`.
- Inside `import` / `from` statements, only the statement's own keywords are
  substituted: `from jinja2 import render` is left alone, not mangled into
  `... import return`.

Those three rules exist because you control your own identifiers, but you do
not control a library's.

One family of names is reserved beyond the tables below: `__consecrated__`,
`__litany__`, `__augur__` and anything beginning `__liturgy_`, the private
names and bookkeeping the construct compiler claims for itself.
A litany that spelled one would be indistinguishable from the machinery, so
using one anywhere but after a dot is a loud compile error rather than a
silent rewrite.

## The lexicon

### Keywords

Every one of Python's 35 keywords, plus its 3 soft keywords (`match`, `case`,
`type`), has a Liturgy name. This table is exhaustive: there is no Python
keyword left in its original spelling.

| Liturgy | Python | | Liturgy | Python |
|---|---|---|---|---|
| `Heretical` | `False` | | `should` | `if` |
| `Void` | `None` | | `invoke` | `import` |
| `Sanctioned` | `True` | | `among` | `in` |
| `likewise` | `and` | | `be` | `is` |
| `styled` | `as` | | `versicle` | `lambda` |
| `attest` | `assert` | | `adjacent` | `nonlocal` |
| `remote` | `async` | | `nay` | `not` |
| `attend` | `await` | | `elsewise` | `or` |
| `cease` | `break` | | `abide` | `pass` |
| `pattern` | `class` | | `proclaim` | `raise` |
| `persist` | `continue` | | `render` | `return` |
| `rite` | `def` | | `attempt` | `try` |
| `purge` | `del` | | `whilst` | `while` |
| `lest` | `elif` | | `anointed` | `with` |
| `otherwise` | `else` | | `emanate` | `yield` |
| `curse` | `except` | | `discern` | `match` |
| `regardless` | `finally` | | `wherein` | `case` |
| `foreach` | `for` | | `archetype` | `type` |
| `within` | `from` | | | |
| `universal` | `global` | | | |

### Builtins

A deliberately short list of aliased builtins. Each addition here widens the
set of words a Liturgy program cannot use as an identifier, so growth is
treated as a considered act rather than a reflex:

| Liturgy | Python |
|---|---|
| `intone` | `print` |
| `measure` | `len` |
| `span` | `range` |
| `unseal` | `open` |
| `hearken` | `input` |

### Numerals

Two spelled-out numbers, useful chiefly as a `litany`'s attempt count:

| Liturgy | Python |
|---|---|
| `twice` | `2` |
| `thrice` | `3` |

### Exceptions

Built-in exception types get names too, both for `curse ... styled` (Python's
`except ... as`) clauses and for how a machine curse prints an unhandled
exception's type:

| Liturgy | Python |
|---|---|
| `MachineCurse` | `Exception` |
| `PrimalCurse` | `BaseException` |
| `ImpureOffering` | `ValueError` |
| `PatternMismatch` | `TypeError` |
| `LostPattern` | `KeyError` |
| `BeyondTheManifest` | `IndexError` |
| `AbsentAugmetic` | `AttributeError` |
| `DivisionByTheVoid` | `ZeroDivisionError` |
| `ForbiddenLore` | `ImportError` |
| `RelicNotFound` | `FileNotFoundError` |
| `SpiralOfMadness` | `RecursionError` |
| `TheRiteIsEnded` | `StopIteration` |
| `UnknownInvocation` | `NameError` |
| `MotiveFailure` | `RuntimeError` |
| `RiteUnwritten` | `NotImplementedError` |

## The constructs

Spec II adds three things Python has no name for, and `introit:` (described
at the end of this section) later added a fourth of a different kind. Save
this as `constructs.lit`:

```
consecrated MAX_ATTEMPTS: int = 3


rite divide(a: float, b: float) -> float:
    augur:
        b be nay Void
        b != 0
    render a / b


rite flaky(attempts: list) -> Void:
    attempts.append(1)
    proclaim MotiveFailure("the spirit is silent")


rite main() -> Void:
    intone(f"++ 6 / 2 is {divide(6, 2)} ++")

    attempt:
        divide(1, 0)
    curse ImpureOffering styled omen:
        intone(f"++ {omen} ++")

    seen = []
    attempt:
        litany(MAX_ATTEMPTS, resting=0, curse=MotiveFailure):
            flaky(seen)
    curse MotiveFailure:
        intone(f"++ attempts: {measure(seen)} ++")


introit:
    main()
```

```
$ liturgy chant constructs.lit
++ 6 / 2 is 3.0 ++
++ the omens forbid it -- b != 0 ++
++ attempts: 3 ++
```

`consecrated NAME: archetype = value` is a binding the compiler will not let
you rebind: a second assignment, a second `consecrated` of the same name, and a
`consecrated` inside a loop body are all rejected at compile time. The
limitation is real and worth stating plainly: what the compiler cannot see,
it cannot stop. `setattr`, `globals()`, assignment through the module
object, and `exec` all get through. This is enforcement, not a guarantee.

`litany(thrice, resting=2, curse=TimeoutError):` re-chants its body when it
raises. The first argument is the *total* number of attempts, not the number
of retries. `curse=` names what to catch and is required and keyword-only
(spelled out, not passed through `**`), so nothing is caught by accident;
`resting=` is optional and, left out,
pauses for nothing between attempts. Count and resting are each evaluated
once and guarded up front: a count below one or a negative resting is
rejected at compile time as a literal, before the first attempt otherwise.
`cease`/`persist` written at the
litany's own level are rejected at compile time (they would bind to the
retry loop the construct generates, not anything you wrote), but the same
words inside a real loop in the body are fine.

`augur:` is a set of bare conditions, one per line, allowed only at the
opening of a rite (a docstring may come first). A statement, a constant, or
a walrus in the block is rejected at compile time; a call is a condition,
judged by the truth of what it renders. It is a contract, not an
assertion (it survives `-O`), and a failing condition raises
`ImpureOffering` with a message that quotes the *Liturgy* source of the
condition that failed, not the compiled Python. It is not a
Liturgy-specific exception class because the no-runtime rule holds here too:
generated code imports nothing from Liturgy.

A fourth construct, `noospheric`, a process-wide registry, was designed
alongside these three but cut rather than built: it is a service locator,
and with no runtime, it had nowhere clean to live.

`introit:` is the file's entrance: an introit is the opening chant of a Mass
and it desugars to exactly `if __name__ == "__main__":`. It is the one
Liturgy word that is a **macro rather than a spelling**: every other word
stands for one Python word, and this one stands for a comparison against a
particular string. That is also why it cannot be parameterised. It takes
nothing at all, and an author who wants a different comparison writes the
Python, which is always still Liturgy. `transcribe` writes it in the other
direction, turning a main guard back into `introit:` when the Python spells
that guard exactly.

`imperialtime` is not a construct but an import the compiler provides: it
adds no reserved word. `within datetime invoke imperialtime` generates a
`datetime.datetime` subclass whose `str()` gives the Imperial date,
`C FFF YYY.MN`, and leaves everything else about the datetime alone. Save
this as `imperialtime.lit`:

```
within datetime invoke datetime, imperialtime

introit:
    a = imperialtime(2026, 12, 14, 19, 30)
    intone(a)
    intone(f"{a}")
    intone(a.isoformat())
    intone(imperialtime(2005, 7, 18, 16, 0))
    intone(imperialtime(2000, 12, 31, 23, 59))
    intone(imperialtime(2001, 1, 1))
    intone(isinstance(a, datetime))
```

```
$ liturgy chant imperialtime.lit
0 952 026.M3
0 952 026.M3
2026-12-14T19:30:00
0 543 005.M3
0 999 000.M2
0 000 001.M3
True
```

The year fraction counts real elapsed hours, capped at 999, and follows its
formula to `000` at New Year; the lore's own worked example runs about two
days ahead, so the fourth line differs from it (543, not 549). Only the
from-import is rewritten, and only in `.lit` files. Chapter X of the
[Liber Liturgiae](docs/LIBER-LITURGIAE.md) has the format, the source and the
limits.

## Declaring archetypes

Python invites type hints and enforces nothing. Liturgy enforces them. Every
rite must declare an archetype for each of its parameters and for what it
renders, and every `consecrated` binding must declare one:

```
rite greet(name):
    intone(f"Ave {name}")
```

```
$ liturgy chant prayer.lit
++ MACHINE CURSE ++
   the rite was ill-written at prayer.lit, line 1
       rite greet(name):
                  ^^^^
   TechHeresy: name is unsanctioned; every parameter must declare its archetype
++ the machine spirit is displeased ++
```

Annotate the parameter and the next complaint is about the return, reported
against the rite's own name; `-> Void` is how a rite says it renders nothing:

```
rite greet(name: str) -> Void:
    intone(f"Ave {name}")
```

`consecrated PORT: int = 8080` is required in the same way, and is **newly
legal**: before this it was a syntax error, because the construct reached
the compiler through the annotation slot and so occupied it.

**This rule is presence, not correctness.** The compiler checks that an
annotation is written. It cannot check that it is true: `rite count(n: str)
-> int:` is a lie in both halves and compiles cleanly. Verifying an archetype
against the value that actually arrives is a type checker's job, and that is
[`augur --archetypes`](#--archetypes-the-third-check-and-the-one-you-ask-for),
which delegates to mypy and translates what comes back. The division holds:
presence is enforced at compile time and `chant` will not run without it;
truth is read by a verb you ask, one litany at a time, and reported rather
than enforced.

Nothing else is required: plain assignments, loop targets, comprehension
variables, `anointed ... styled` targets and the name a `curse` binds are all
unannotated in idiomatic Python. Four things are exempt because they cannot
be annotated at all:

- **`self` and `cls`**, in the first parameter slot only: the same waiver
  every Python type checker makes.
- **`versicle`** (lambda), entirely. Python has no syntax for annotating a
  lambda's parameters, so requiring it would forbid the construct.
- **`commune`**, the REPL. Every entry is its own compilation unit, so there
  is nowhere to put an exemption that outlives the line.
- **`.py` files.** Liturgy compiles `.lit`; a Python file is Python's
  business.

Anything else you will not annotate, you say so about. `unsanctioned` is the
one word this rule adds, and it has no Python spelling; it is spliced out
before the source is compiled. As a modifier it exempts a single rite or
binding, and everything nested inside an exempted rite:

```
unsanctioned rite legacy(x):
    render x

unsanctioned consecrated PORT = 8080
```

Alone on a line at the left margin, it exempts the whole file:

```
unsanctioned

rite one(a):
    render a
```

Anywhere else it is a compile error rather than a silent no-op, because a
modifier that looks applied and is not is worse than none. There is no
per-line form.

The rule lives in the compile path rather than in a checker of its own, so
`chant`, `prove` and `augur` all report it and cannot disagree about it. Note
that `Sanctioned` (Liturgy for `True`) is a different word in a different
position, and not the opposite of `unsanctioned`.

## Heresy: calling the rite by its mundane name

`chant` and `commune` have plain-English aliases, `run` and `repl`, because
muscle memory is muscle memory. Using them works, but each invocation is
logged and rebuked, and the rebuke escalates:

```
$ liturgy run hello.lit
++ TECH-HERESY DETECTED ++
++ this rite is named CHANT. the omission is noted. ++
Ave Omnissiah
$ liturgy run hello.lit
++ TECH-HERESY DETECTED ++
++ this rite is named CHANT. the transgression is recorded in your permanent record. ++
Ave Omnissiah
$ liturgy run hello.lit
++ TECH-HERESY DETECTED ++
++ this rite is named CHANT. the Inquisition has been notified. ++
Ave Omnissiah
```

It saturates there: a fourth invocation gets the same "Inquisition" rebuke,
not a fourth escalation. The count lives in a small state file
(`$XDG_STATE_HOME/liturgy/heresies.json`, or `~/.local/state/liturgy/heresies.json`
if that variable is unset), so it persists across runs; losing an increment
to a concurrent write would only affect the joke, not correctness.

Pass `--absolved` (before or after the verb, as you like) to suppress the
rebuke for a single invocation:

```
$ liturgy --absolved run hello.lit
Ave Omnissiah
```

or set `LITURGY_PIOUS=0` in the environment to suppress it everywhere (it
must be exactly `"0"`; `false`, empty, or anything else still counts as
impious). Calling a rite by its proper name, `chant` or `commune`, never
triggers a rebuke in the first place.

## `augur`, `transcribe`, `forge`, `consecrate`, `sanctify`, `prove`, `purge`, `anoint` and `binharic`

Nine tooling verbs are built. They do not chant your litany; they read it,
translate into it, compile it, render it as an executable, speak it aloud or
clean up after it. (`prove` runs only the trials you wrote to be run.)

### `augur`: read a litany for faults without chanting it

`augur` exists for the failure mode the disclaimer at the top of this file
and the superset promise above both warn about: a Liturgy word used as your
own name. Most of those are loud, but `span = "text range"` compiles, runs,
and shadows `range` for the rest of the program. Nothing complains until
something else calls `span(10)` and gets a string back. This is the thing
that complains at the right moment:

```
$ liturgy augur quiet.lit
++ THE OMENS ARE TROUBLED ++
   quiet.lit, line 1
       span = "text range"
       ^^^^
   span is reserved; it becomes range -- silently
```

`--plain` emits one parseable line per finding, for an editor or a CI log:

```
$ liturgy augur --plain quiet.lit
quiet.lit:1:1: span is reserved; it becomes range -- silently
```

The trailing `-- silently` marks the dangerous half of the finding: the
substitution target is an ordinary name rather than a Python keyword, so the
file compiles and the damage is deferred. Without it, the collision is loud
somewhere, still worth reporting, but it will announce itself.

`augur` makes two checks whenever it runs, and a third when it is asked to.
The standing two: first, every binding whose name is one of
the sixty words that become another word, by either route: you wrote the
reserved word and it was substituted, or an exemption protected the word and
you are now bound to it unsubstituted. (A `.py` file binding one of the
machine-reserved dunders above is reported under this check too, since a litany
could never import it by that name.) Second, for a `.lit` file, that it
actually compiles, so `augur` and `chant` cannot disagree about whether a file
is well-formed.

The five construct words are outside the first check and belong outside it:
they are never substituted, so a binding of one cannot quietly come to mean
something else. `consecrated = 5` and `unsanctioned = 5` are caught anyway, by
the second check, as compile failures: as is an undeclared archetype.
`litany = 5`, `augur = 6` and `introit = 7` are reported by neither, because
none is a fault: the name is yours until the day you want the construct on
that line.

The standing checks stop there on purpose. There is no line-length rule, no
unused-import check, no naming convention; `augur` is not a general linter
and is not going to grow into one. It reports the class of fault that is
specific to Liturgy, which is the class no other tool in your setup can see.

Arguments may be files or directories; a directory is walked for `.lit` and
`.py` files, pruning the usual noise: dot-directories, `__pycache__`, and
anything holding a `pyvenv.cfg`, so a vendored virtual environment does not
drown real findings under third-party code. A directory you name directly is
always read, hidden or not, and overlapping arguments report each finding
once. Exit status is 0 when nothing was reported and 1 when anything
was. A directory reached through a symlink is named rather than skipped in
silence, because a linter that quietly does not read a file is worse than no
linter.

#### `--archetypes`: the third check, and the one you ask for

Declaring an archetype is enforced at compile time; whether the declaration is
*true* is a different question, and this is the flag that asks it. Every
archetype in this litany is declared, and two of them are lies:

```
consecrated PORT: int = 8080

rite greet(name: str) -> int:
    render name

intone(greet(PORT))
```

The standing checks have nothing to say about it: no reserved word is bound,
and it compiles:

```
$ liturgy augur prayer.lit
```

The third check does:

```
$ liturgy augur --archetypes prayer.lit
++ THE OMENS ARE TROUBLED ++
   prayer.lit, line 4
           render name
                  ^
   this rite renders a str where it declared an int  [return-value]
++ THE OMENS ARE TROUBLED ++
   prayer.lit, line 6
       intone(greet(PORT))
                    ^
   argument 1 to greet is an int where greet declares a str  [arg-type]
```

`--plain` works here too, as it does for the other two:

```
$ liturgy augur --archetypes --plain prayer.lit
prayer.lit:4:12: this rite renders a str where it declared an int  [return-value]
prayer.lit:6:14: argument 1 to greet is an int where greet declares a str  [arg-type]
```

Those are mypy's findings, said in Liturgy. **Liturgy does not need a type
checker; it needs a translator.** The transform never adds or removes a line,
so line N of the generated Python is line N of the litany and a diagnostic
already lands on the right row with no arithmetic at all; only the column
moves, back through the same source map that places a traceback's caret. The
bracketed code at the end of each line is mypy's own, kept because it is what
you grep for.

It is a flag rather than a default because `augur`'s contract is that it is
fast enough to run on every keystroke, and spawning mypy is not. The two
standing checks behave identically whether it is passed or not.

The second finding above is the previous release paying out. Before
`consecrated` stopped reaching the compiler through the annotation slot,
`consecrated PORT: int = 8080` generated `PORT: __consecrated__ = 8080` and a
checker could not know `PORT`'s archetype at all, never mind that it is the
wrong one to hand `greet`.

A diagnostic whose shape isn't recognised is passed through verbatim and
attributed, rather than half-translated; a half-translated one would be
worse. `rite each(n: int) -> Void:` iterating `n` earns this:

```
$ liturgy augur --archetypes iter.lit
++ THE OMENS ARE TROUBLED ++
   iter.lit, line 2
           foreach x among n:
                           ^
   mypy's own words: "int" has no attribute "__iter__"; maybe "__int__"? (not iterable)  [attr-defined]
```

Three limits, stated rather than implied:

- **Imports are not followed.** This version checks one litany at a time. A
  rite called from another file with an argument of the wrong archetype is not
  found. Whole-project checking needs a shadow tree of transformed litanies
  mirroring the project layout; it is designed and unscheduled.
- **The judgement is advisory.** `chant` still runs code mypy dislikes. This
  is a reading rite like the rest of `augur`, and it refuses nothing.
- **Only litanies are read.** A `.py` file still gets the two standing
  checks, but it has no substitutions and no source map, so anything reported
  would be mypy's own output wearing Liturgy's banner. Run mypy on it
  directly. Ask for archetypes and name no litany at all and the verb says
  so, rather than exiting clean on a check that never ran.

mypy is an optional extra, and without it the verb refuses before it walks a
single path rather than reporting litanies it never read:

```
++ CANNOT READ ARCHETYPES: mypy is not installed ++
   reading them needs it:  pip install 'liturgy[archetypes]'
```

That refusal is the shape of the whole check. An empty report means mypy ran,
was understood, and found nothing, never that the reading did not happen.
Every other outcome (crashed, timed out, said something unparseable) is
reported against the litany as `archetypes unread`, and exits 1.

### `transcribe`: render a Python file into Liturgy

```
$ liturgy transcribe greet.py
++ THE OUTPUT WILL NOT CHANT AS WRITTEN ++
  greet.py:1  name is unsanctioned; every parameter must declare its archetype
Python does not require archetypes and Liturgy does. declare one for every
parameter and return and every consecrated name, or write `unsanctioned`
before a rite to exempt it -- or alone at the margin to exempt the file.
rite greet(name):
    should nay name:
        render "Ave Omnissiah"
    render f"Ave {name}"


foreach i among span(2):
    intone(greet(""))
```

That warning is Spec IV's, and every unannotated Python file earns it:
Python does not require archetypes and Liturgy does, so a faithful
transcription of unannotated Python is a litany that will not chant until you
annotate it or mark it `unsanctioned`. Nothing is prepended for you, because an
`unsanctioned` line ahead of the litany would break `transcribe`'s own
round-trip self-check, which is the thing that makes the verb trustworthy.
Python that *was* annotated transcribes to a litany that chants, and is not
warned about.

With `-o`, it writes instead of printing:

```
$ liturgy transcribe greet.py -o greet.lit
++ 8 lines transcribed ++
++ THE OUTPUT WILL NOT CHANT AS WRITTEN ++
  greet.lit:1  name is unsanctioned; every parameter must declare its archetype
Python does not require archetypes and Liturgy does. declare one for every
parameter and return and every consecrated name, or write `unsanctioned`
before a rite to exempt it -- or alone at the margin to exempt the file.
```

`transcribe` refuses rather than producing something subtly wrong. It refuses
a source that does not parse, and it refuses a source that binds a name
Liturgy reserves, because there is no correct Liturgy spelling of a program
whose variable is called `span`:

```
$ liturgy transcribe shadow.py
++ CANNOT TRANSCRIBE: 1 COLLISION ++
  shadow.py:1  span         -> reserved (range)
rename these, then chant again
```

That is the same collision rule `augur` reports, from the same code, so the
two verbs cannot drift apart about what counts.

The rule is applied to the output as well, as a warning rather than a
refusal. Rendering Python into Liturgy can *introduce* a collision the source
never had: `def encode(self, input)` becomes `rite encode(self, hearken)`,
and `hearken` is reserved. The words are faithful and run the same, so the
file is written; `transcribe` just says what `augur` will say about it,
instead of leaving you to find out:

```
$ liturgy transcribe codec.py -o codec.lit
++ 2 lines transcribed ++
++ THE OUTPUT CARRIES 1 COLLISION ++
  codec.lit:1  hearken      -> reserved (input)
augur will flag these; the words are faithful and run the same
++ THE OUTPUT WILL NOT CHANT AS WRITTEN ++
  codec.lit:1  input is unsanctioned; every parameter must declare its archetype
Python does not require archetypes and Liturgy does. declare one for every
parameter and return and every consecrated name, or write `unsanctioned`
before a rite to exempt it -- or alone at the margin to exempt the file.
```

Writing to stdout instead, the warning goes to stderr, so a redirected file
gets the litany and nothing else.

Before anything reaches disk it round-trips its own output: the generated
Liturgy is transformed back to Python and compared against the source, and if
the two differ, nothing is written and the failure is reported as a fault in
Liturgy rather than in your file. The output is also compiled, so a Python
program no litany can express (one binding a bare `consecrated`, or using a
machine-reserved dunder) is refused as "the output would not chant" instead
of written broken. That backstop asks whether the output is a *program*, not
whether it meets the archetype policy: it compiles with the archetype rule
suppressed, which is why an unannotated transcription is warned about rather
than refused. A destination file gets a second, byte-level
round-trip in the source's own declared encoding. Line endings and a PEP 263
`coding:` cookie are preserved, so the output differs from the input in its
words and in nothing else.

### `forge`: compile litanies to bytecode

`forge` compiles `.lit` files to bytecode ahead of the import that would
otherwise do it. With no paths it walks the working directory; with paths it
takes those.

```
$ liturgy forge
   forged mod.lit
   forged sub/two.lit
++ 2 litanies forged ++
```

Only `.lit` files are forged; `.py` to `.pyc` is `compileall`'s job, and
Liturgy adds nothing to it.

**It does not execute what it compiles.** That is the difference between
forging a litany and importing one, and it means a litany whose top level
prints or writes files can be forged safely. The compile runs through the
import system's own `get_code`, so the bytecode is byte-for-byte what an
import would have produced and CPython decides whether an existing cache is
still valid.

A second run reports rather than repeats:

```
$ liturgy forge
++ 0 litanies forged, 2 already current ++
```

That distinction is measured, not guessed: the cache file's mtime is read
either side of the compile, and only a change counts as a forging. `--anew`
forges regardless.

Bytecode is written as ordinary `.pyc` under `__pycache__`. A themed `.litc`
extension was considered and rejected: `SourceLoader.get_code` calls
`cache_from_source` as a module-level function rather than a method, so a
subclass cannot redirect it, and changing the extension would mean
reimplementing ~84 lines of private `importlib._bootstrap_external` machinery
and maintaining that fork across every supported Python. The extension is
cosmetic; the loader it would destabilise is what makes tracebacks quote
Liturgy. Standard `.pyc` also means `purge` and `.gitignore` keep working
untouched.

Under `-B` or `PYTHONDONTWRITEBYTECODE` every cache write is discarded, so
forging would report success and produce nothing. It refuses instead:

```
++ CANNOT FORGE: this interpreter will not write bytecode ++
   -B or PYTHONDONTWRITEBYTECODE is in force
```

A litany that will not compile is named with its line, and the walk
continues:

```
++ CANNOT FORGE: broken.lit line 1 SyntaxError: 'return' outside function (render is Liturgy for return) ++
++ 0 litanies forged, 2 already current ++
```

Exit status is 0 when everything was forged or already current, 1 if the
interpreter refused the run or any single litany failed.

### `consecrate`: check consecrated names across the tree

`consecrated` is enforced per compilation unit, so the compiler cannot see a
rebinding that arrives from another file. `consecrate` walks the tree twice,
once to learn what is sealed and once to find what reaches a seal, and reports
the pair.

```
$ liturgy consecrate
++ THE SEAL IS BROKEN ++
   config.lit, line 1
       consecrated PORT = 8080
                   ^^^^
   PORT is consecrated here, and reached in:
     assigned  server.lit:4

++ 1 seal broken, 1 held ++
```

Three shapes are read: assignment through the module object
(`config.PORT = 9`), `setattr` with a literal name, and deletion. A `.py`
file counts as much as a litany, since it imports through the same hook and can
reach the same attribute.

**It is a report, not an enforcement.** Nothing here stops a rebinding at run
time. Two of the escapes named in the disclaimer stay invisible and are not
guessed at: `globals()["PORT"] = 9` names nothing a walk can match, and
neither does `setattr(config, name, 9)` with a computed attribute. The
literal form is read; the computed form is not.

Only module-level seals are checked: a `consecrated` inside a rite is not
reachable as `module.NAME`, so nothing outside the file could breach it.
Modules are matched by basename, and two litanies sharing one are called out
rather than reported on confidently:

```
++ config is the name of 2 litanies; seals for it are matched by basename ++
```

`--plain` emits `file:line:col:` lines for editors and CI, and nothing else:

```
$ liturgy consecrate --plain
server.lit:4:12: PORT is consecrated in config.lit line 1 and assigned here
```

Exit status is 0 when every seal held, 1 when any was reached or any litany
could not be read.

### `sanctify`: set a litany's form in order

`sanctify` reshapes the whitespace between tokens and nothing else:
indentation to four spaces per level, trailing whitespace gone, blank-line
runs capped at two, exactly one final newline.

```
$ liturgy sanctify --check
   unclean prayer.lit
++ 1 unclean, 0 already in order ++

$ liturgy sanctify
   sanctified prayer.lit
++ 1 sanctified, 0 already in order ++
```

`--check` writes nothing and exits 1 if anything is unclean, the shape CI
wants. Only `.lit` files are touched; formatting Python is ruff's or black's
job, and neither can read a litany, which is why this exists.

**It does not use `ast.unparse`.** That would reformat everything in three
lines and drop every comment and blank line on the way. Nothing here
re-flows an expression, re-quotes a string, or moves a token.

Three shapes are deliberately left alone, each one a thing a careless
formatter gets wrong:

- **A multi-line string's interior**: its trailing spaces and indentation
  are its value.
- **A bracket continuation**: `tokenize` emits no `INDENT` for one, and the
  author's alignment is a choice.
- **A standalone comment before a block's first statement**: `tokenize`
  reports it *before* the `INDENT`, so a running depth counter indents it to
  the enclosing level and silently walks it out of the block it introduces.

**The guarantee is checked, not claimed.** Before returning, `sanctify`
re-reads its own output and compares the significant token stream (comments
included) and the compiled AST against the original. If either differs it
refuses and leaves the file untouched:

```
++ CANNOT SANCTIFY: prayer.lit the meaning would have changed ++
```

That check caught a real defect during development rather than writing a
damaged file. Swept over the stdlib corpus, 574 files sanctified with zero
non-idempotent results; the 50 refusals were all files that do not parse as
Liturgy.

Encoding, line endings and BOM are preserved as `transcribe` preserves them.

### `prove`: run a litany's trials

`prove` runs pytest with the import hook installed and `test_*.lit`
collected. That is the whole verb.

```
$ liturgy prove
test_rites.lit .F                                                        [100%]

=================================== FAILURES ===================================
__________________________ test_the_omnissiah_is_not ___________________________

    rite test_the_omnissiah_is_not() -> Void:
>       attest measure("cog") == 99
               ^^^^^^^^^^^^^^^^
E       AssertionError

test_rites.lit:5: AssertionError
========================= 1 failed, 1 passed in 0.01s ==========================
```

Failures quote Liturgy at the litany's own line number, because the loader
does not override `get_source` and pytest reads it the same way a traceback
does.

Every argument passes straight through to pytest, whether paths, `-k`, `-x`, or `-v`:

```
$ liturgy prove -q -k pleased
.                                                                        [100%]
1 passed, 1 deselected in 0.00s
```

Exit status is pytest's own, unflattened: 0 all passed, 1 failures, 5 nothing
collected.

**This is convenience, not capability, and the README will not pretend
otherwise.** Everything `prove` does was already reachable with a
`conftest.py` that calls `install()` and adds a `pytest_collect_file` for
`test_*.lit`. `prove` supplies that as a plugin so no project needs the
boilerplate, and so the answer is in `--help` rather than in the docs.

pytest is an optional extra; without it the verb refuses rather than
tracebacking:

```
++ CANNOT PROVE: pytest is not installed ++
   the trials need it:  pip install 'liturgy[trials]'
```

One limitation worth knowing: pytest rewrites assertions in `.py` files to
show the operands of a failed comparison, and does not do so for a litany.
`attest measure("cog") == 99` reports `AssertionError` and the source line,
not `3 == 99`; the rewriting works on Python source pytest imports itself,
and a litany arrives already compiled by our loader.

### `purge`: clear generated caches

`purge` removes every `__pycache__` directory beneath the working directory,
and with `--heresies`, the heresy state file as well.

It is the only verb that deletes anything, so it is guarded: it refuses
outright unless the tree holds at least one `.lit` file, on the grounds that a
recursive delete launched from the wrong directory is a bad afternoon.

```
   no .lit file found; refusing to delete anything
```

Symlinked directories are never entered. Each removal is reported on its own
line, naming the directory, and that line is printed only after the delete has
actually succeeded, so the report never claims a deletion that did not happen. A
directory that cannot be removed is reported and skipped rather than aborting
the run, so one unreadable cache does not strand the rest; the run still ends
with a count of what went:

```
++ 0 relics purged ++
```

Exit status is 0 when everything asked for went, and 1 if the guard refused or
any single removal failed.

### `anoint`: render a litany as a native executable

`anoint` renders a litany, and every litany beside it, as one executable that
runs on a machine with no Python and no Liturgy installed. It is built with
[Nuitka](https://nuitka.net), which compiles Python to C. Speed is not the
point and none is promised.

```
$ pip install 'liturgy[anoint]'
$ liturgy anoint hymn.lit
```

The executable is named after the litany (`hymn`) and written beside it;
`-o PATH` names another file. The output directory must already exist and be
writable, and an existing file at the output path is replaced, except that a
directory, or one of the litany's own `.lit` or `.py` files, is refused; the
check compares files, so a differently cased name or a symlink to a source is
refused too. Exit status is 0 when
the executable was made and 1 otherwise. Without the extra the verb refuses
before doing anything:

```
++ CANNOT ANOINT: nuitka is not installed ++
   anointing needs it:  pip install 'liturgy[anoint]'
```

A real run, on macOS, of a two-litany program (`hymn.lit` imports `bless` from
`cog.lit`, then divides by zero on purpose). Nuitka's own output streams
through, so its questions and its warnings reach you; it is shown here
abridged, with `...` where lines were cut, the temporary build directory
shortened, and the output's absolute path replaced by an example one:

```
$ liturgy anoint hymn.lit
++ ANOINTING hymn.lit ++
   2 litanies rendered; the machine tongue is being forged
Nuitka-Options: Used command line options:
Nuitka-Options:   --mode=onefile --output-dir=... --output-filename=hymn .../hymn.py
Nuitka: Starting Python compilation with:
Nuitka:   Version '4.3.4' on Python 3.12 (flavor 'CPython Official') commercial grade 'not installed'.
...
Nuitka-Scons: Backend C compiler: clang (clang 21.0.0).
...
Nuitka-Onefile: Creating single file from dist folder, this may take a while.
...
Nuitka: Created binary that runs on macOS 11.0 (arm64) or higher.
Nuitka: Successfully created '.../hymn'.
++ hymn.lit IS ANOINTED: /home/adept/hymn/hymn ++
$ ./hymn
Blessed be the machine
++ MACHINE CURSE ++
   the rite was broken at the threshold of hymn.lit, line 8
       main()
   the rite was broken at hymn.lit, line 5, in rite main
       intone(1 / 0)
   DivisionByTheVoid: division by zero
++ the machine spirit is displeased ++
```

The executable curses as a litany does, and imports nothing from Liturgy to do
it: the renderer is generated Python copied into the program at build time.
Compared with `chant`:

| In a curse | Under `chant` | In an anointed executable |
|---|---|---|
| ritual curse name | yes | yes |
| `.lit` file | yes, absolute path | yes, relative to the entry litany's directory |
| `.lit` line | yes | yes; for a statement spanning several lines, its first line |
| litany source line | yes | yes, from tables baked into the program |
| chained and grouped curses | yes | yes |
| curses raised in threads | yes | yes |
| caret under the failing columns | yes | **no** |
| frames from non-litany code | yes | yes, as plain `File "...", line N` |

Nuitka's frames carry no column positions, so there is nothing to draw a caret
from, and a fault inside a multi-line statement is reported at its first line.
Paths are relative (`hymn.lit`, `pkg/cog.lit`) so the build machine's home
directory is not baked into a file meant to be handed on. The executable
always renders machine curses; `LITURGY_PROFANE` does not reach it.

What to know before handing one on:

- **One operating system per build.** Nuitka does not cross-compile: a macOS
  executable runs on macOS, and an executable runs only on machines of its own
  operating system and architecture.
- **Gatekeeper (macOS).** macOS may refuse to open a downloaded executable until
  the quarantine mark is removed: `xattr -d com.apple.quarantine ./hymn`. This was checked on a
  built executable. Signing and notarization are not offered.
- **`patchelf` (Linux).** Nuitka's single-file mode needs it; the extra installs
  it where a wheel exists, and Nuitka's own message says so if it is still
  missing. The wheel suffices on `ubuntu-latest`, where CI builds and runs an
  executable on every push.
- **`.exe` (Windows).** The default is `hymn.exe`. Nuitka is always handed an
  output name ending in `.exe`, and the file is then moved to the `-o` path
  exactly as spelled. Nuitka uses MSVC if it finds it, and otherwise asks
  whether to download a MinGW or Zig compiler; the question reaches you
  because the output streams. Nuitka's single-file launcher on Windows drops
  empty arguments: `hymn.exe ""` reaches the litany with no argument at all.
<!-- MinGW/Zig question unobserved: CI runners have MSVC -->
- **Dependency Walker (Windows).** On its first single-file build Nuitka asks
  to download it, and cannot build one on Windows without it. Answer yes once
  and it is cached. Where nothing can answer (a CI job, a piped shell) the
  answer defaults to no and `anoint` refuses with `nuitka failed (exit 1)`;
  building any small script once with
  `python -m nuitka --mode=onefile --assume-yes-for-downloads` fills the
  cache without the question.
- **Litanies outside the entry directory are not carried.** Every `.lit` file
  under the entry litany's directory is rendered (and every `.py` copied, except
  one beside a `.lit` of the same stem, which `chant` would not load either), so
  all of them must compile. Dot-directories, `__pycache__` and any directory
  holding a `pyvenv.cfg` are skipped; a symlinked directory or a hidden source
  file is refused, not skipped. A litany reached through `PYTHONPATH`, an
  installed package or a computed `importlib.import_module` name is not
  gathered; the build still succeeds, Nuitka warns in its output, and the
  program fails at run time with `ForbiddenLore`.
- **Data files are not bundled.** A single-file executable unpacks itself into
  a temporary directory, so a litany reading files relative to `__file__`
  looks in there, not beside the executable.
- **The source is not private.** The tables that let a curse quote the failing
  line hold every litany's source lines in the executable, in plain text.

Chapter XI of the [Liber Liturgiae](docs/LIBER-LITURGIAE.md) sets all of this
down in full.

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

```
$ liturgy binharic hymn.lit
++ SPEAKING hymn.lit IN BINHARIC ++
   386 bytes in 3 bursts, about 8 s, through MacBook Pro Speakers
   burst 1 of 3  10110001 00000000 00000011 01111000 11011010 ...
   burst 2 of 3  10110001 00000001 00000011 01111111 11101010 ...
   burst 3 of 3  10110001 00000010 00000011 10000110 11110001 ...
++ hymn.lit IS SPOKEN ++
```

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
| spoken slowly | `--slowly` | 1,875 to 6,375 Hz | 128 ms | about 28 s |

The listener hears both registers at once, and a burst heard in either one
counts, so a chant spoken quickly and then slowly completes from the pieces of
both, as above, where the quick speaking lost burst 2 on purpose. `-o
hymn.wav` writes the chant to a WAV instead of playing it, for a phone to play
later; `liturgy binharic memo.m4a` hears a recording (anything but a 16-bit
WAV needs `ffmpeg`).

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
  (48 dB down at 18 kHz). The spoken register reaches 12.75 kHz; the slow one
  stops at 6,375 Hz.
- **Echo.** In a bare, hard room the spoken register's 32 ms tones smear;
  the slow register's 128 ms tones survived every simulated room.
- **The wrong output.** The command names the device it speaks through; if
  that is a pair of earphones, change the system default.
- **No microphone permission.** macOS hands a refused program perfect
  silence, and the command warns when it hears nothing at all.

Exit status is 0 when a litany was spoken, or heard and written, and 1
otherwise. Only macOS has been run by hand, and only one Mac hearing its own
speakers; a second laptop or a phone has not yet been tried. Linux and Windows
pass `binharic`'s tests in GitHub Actions, under Python 3.12 and 3.14, with a
litany spoken into a WAV and heard back from it; no speaker or microphone is
there, so the air itself is unobserved on both.

## Syntax highlighting

Two highlighters ship with the repository, one exact and one approximate.

**Pygments** (exact). The package carries an optional lexer, registered under
the names `liturgy` and `lit` and claiming `*.lit`:

```
$ pip install -e ".[highlight]"
$ pygmentize examples/fibonacci.lit
```

It is driven by the compiler's own token passes rather than a keyword regex,
so the three prohibitions hold in the colours exactly as they hold in the
transform: `template.render()` paints `render` as a plain attribute,
`func(intone=True)` a plain keyword argument, an invocation's targets stay
the module's own, and `litany = 5` is your name while `litany(...):` is a
construct header. The machine's own names paint as errors. Highlighting is
not a linter, though: `span = 1` still paints `span` as the builtin it
becomes; `augur` is the verb that judges bindings.

**VS Code** (approximate). A TextMate grammar lives in
[`editors/vscode-liturgy`](editors/vscode-liturgy/); its README covers
installation (a `vsce package` or a symlink, since it is not on the marketplace)
and lists the places where a line-based grammar can only approximate the
transform's context rules. `tests/test_grammar.py` holds its word lists to
the lexicon, so a new reserved word cannot ship without joining the grammar.

## When a rite breaks

An unhandled exception in a `.lit` file does not print a Python traceback by
default; it prints a machine curse, using Liturgy's names for both the
exception type and the frame:

```
$ liturgy chant examples/bad.lit
++ MACHINE CURSE ++
   the rite was broken at the threshold of /Users/messagematrix/workspace/laboratory/tech-priest-liturgy/examples/bad.lit, line 1
       intone(1 / 0)
              ^^^^^
   DivisionByTheVoid: division by zero
++ the machine spirit is displeased ++
```

(`liturgy` always resolves the file to an absolute path before running it,
which is why the path above is not simply `bad.lit`; on your machine it will
be wherever you put the file.) The line and the caret position are exact:
Liturgy keeps a column-level source map from the token-substitution pass
specifically so this works, even though, say, `render` and `return` are
different lengths.

Frames from Liturgy's own launcher machinery (the loader, the console-script
entry point) are dropped, so the curse starts at your code. Anything further
down the stack that isn't a `.lit` frame, stdlib or third-party, prints as an
ordinary Python frame, untouched; only `.lit` frames get the treatment.

Sometimes you want the plain traceback back, to paste into a bug report, or
to grep for a real exception class name. `--profane`, or `LITURGY_PROFANE=1`
in the environment, gives you an ordinary Python traceback instead:

```
$ liturgy --profane chant examples/bad.lit
Traceback (most recent call last):
  File "/Users/messagematrix/workspace/laboratory/tech-priest-liturgy/.venv/bin/liturgy", line 6, in <module>
    sys.exit(main())
             ~~~~^^
  File "/Users/messagematrix/workspace/laboratory/tech-priest-liturgy/src/liturgy/cli.py", line 113, in main
    return _chant(args.file, args.args)
  File "/Users/messagematrix/workspace/laboratory/tech-priest-liturgy/src/liturgy/loader.py", line 128, in chant
    exec(compile_litany(src, path), module.__dict__)
    ~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/Users/messagematrix/workspace/laboratory/tech-priest-liturgy/examples/bad.lit", line 1, in <module>
    intone(1 / 0)
          ^^^^^
ZeroDivisionError: division by zero
```

## Why Python 3.12

This is not an arbitrary floor. Liturgy substitutes keywords at the token
level, and starting with Python 3.12 (PEP 701) the tokenizer emits real
`NAME` tokens for the interpolated parts of an f-string, so
`f"{measure(x)}"` substitutes correctly: `measure` genuinely is code there,
and the surrounding literal text is a separate, untouched token. (The closing
line of `examples/fibonacci.lit` does exactly this, with `measure` counting
the numbers recited.) Before 3.12,
the tokenizer treats an entire f-string as one opaque `STRING` token, so the
same substitution silently does nothing. Supporting both Python versions
would mean the same piece of source means two different things depending on
which interpreter ran it, and that is not a trade-off worth making. Liturgy
requires Python >= 3.12.

## What's not built yet

Spec I gets you alias-only Liturgy: writing, running, and debugging `.lit`
files with an honest import hook and honest tracebacks. Spec II adds the three
constructs above. Spec III is the CLI verb surface, and all eight of its
verbs (`augur`, `transcribe`, `forge`, `consecrate`, `sanctify`, `prove`,
`purge`, and `anoint`, spent by Spec VI) are built and documented above.
Spec IV requires archetypes to be declared, and Spec V reads whether they are
true.

No reserved verb name remains. `anoint` was held longest, as a good word with
no feature behind it, and was spent when one arrived. `forge` and `consecrate`
were reserved the same way until features turned up for them, and `prove` and
`sanctify` were each declined on their merits before being built on better
terms.

Spec VII adds a ninth verb outside Spec III's list, `binharic`, named when
it was designed rather than reserved. What it designs and does not build is
the phone page that would let a phone speak and hear the cant by itself;
until then a phone takes part through its own recorder and player.

Spec V reads whether a written archetype is *true*, by delegating to mypy and
translating the diagnostics back: `augur --archetypes`, the third check and
the only one you have to ask for. What that spec designs and does not build is
the shadow tree that would let it follow imports: this version reads one
litany at a time, and that limitation is documented above rather than papered
over.

Two names are reused deliberately across the two namespaces, and it is worth
saying so plainly rather than letting it confuse anyone later: `augur` is both
a Spec II source construct (preconditions) and the Spec III CLI verb (lint),
and `purge` is both a Spec I keyword alias for `del` and the Spec III CLI verb
(clearing caches). A source keyword and a CLI verb cannot actually collide
with each other, since they live in entirely different namespaces, but the same
word meaning two different things in the same project is exactly the kind of
thing worth spelling out instead of leaving implicit. `Sanctioned` and
`unsanctioned` are the third pair and the closest one, since both are source
words: `Sanctioned` is Spec I's alias for `True`, and `unsanctioned` is Spec
IV's modifier waiving the archetype rule. One is not the negation of the
other, and nothing but case and position tells them apart.

The full design is in
[`design/specs/2026-08-30-liturgy-core-design.md`](design/specs/2026-08-30-liturgy-core-design.md);
the task-by-task implementation plan for Core is in
[`design/plans/2026-08-30-liturgy-core.md`](design/plans/2026-08-30-liturgy-core.md).

## Licence

MIT; see [`LICENSE`](LICENSE). Use it, fork it, sell it if you can find a
buyer; keep the copyright notice, and expect no warranty.

That covers the code. It does not cover the setting the code is dressed in:
*Warhammer 40,000*, the Adeptus Mechanicus, the Omnissiah and the rest are
Games Workshop's intellectual property, and this project is an unaffiliated
work of fan homage with no claim to any of it. The vocabulary is used here
the way a fan uses it, and a licence on the source cannot and does not grant
anyone rights to the trademarks.
