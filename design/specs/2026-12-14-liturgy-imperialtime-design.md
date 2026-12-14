# Liturgy imperialtime: Design

**Date:** 2026-12-14
**Status:** Approved
**Scope:** A small change. One import the compiler provides; no new reserved
word, no new CLI verb.

## Purpose

A tech-priest should be able to stamp the time the way the Imperium does:
`0 952 026.M3` rather than `2026-12-14 19:30:00`. The author asks for it by
name, and nothing else in the program changes its dates.

## What the author writes

```
within datetime invoke imperialtime

t = imperialtime.now()
intone(t)              # 0 952 026.M3
intone(f"{t}")         # 0 952 026.M3
intone(t.isoformat())  # 2026-12-14T19:30:00
```

- `imperialtime` is a subclass of `datetime.datetime`. `str()`, and so
  `intone`/`print` and an f-string with an empty format spec, give the
  Imperial date. Everything else is the datetime's own: `repr`,
  `isoformat`, `strftime`, `f"{t:%Y}"`, comparison, arithmetic.
  `isinstance(t, datetime)` holds.
- Constructors and arithmetic keep the subclass: `now()`, `fromtimestamp()`,
  `+ timedelta`, `replace()` and `astimezone()` all return an
  `imperialtime` (CPython 3.8+ behaviour, verified on 3.14).
- Aliases work: `within datetime invoke imperialtime styled it`. So do mixed
  imports: `within datetime invoke datetime, imperialtime` imports
  `datetime` for real and generates `imperialtime` beside it.

## The format

`C FFF YYY.MN`: check number, year fraction, year within the millennium,
millennium. Source: Warhammer 40,000 Rulebook (5th ed.) p.127, as given on
the Fandom wiki's Imperial Dating System entry (Lexicanum sits behind a bot
check and could not be read).

- **Check number:** always `0`. The lore uses it to say how reliable a date
  is (0 means Terra, 9 means approximated). A machine clock has no better
  claim, and `0` is the form every example shows.
- **Year fraction:** `floor(hours_since_1_January_00:00 * 0.11407955)`,
  capped at 999, zero-padded to three digits. The constant is the lore's
  "Makr constant", 1000 / (24 x 365.2422), a tropical year. Fractional hours count:
  a datetime's minutes and seconds are part of the elapsed hours.
  - **Deviations from the lore, deliberately:** the lore's worked example
    multiplies 200 days by 24 for 18 July, when only 198 whole days have
    elapsed (18 July is day 199), so its fractions run about 5.5 parts
    (two days) ahead: 549 for 18 July 2005 16:00, where this spec gives
    543. This spec counts real elapsed hours. The lore's formula
    exceeds 999 in the final hours of a leap year; this spec caps at 999.
    The lore numbers the parts 001-000 but its formula rounds down to 000 at
    New Year; this spec follows the formula.
- **Year:** `year % 1000`, three digits, running 001-000: there is no year
  zero, so the last year of a millennium is `000`.
- **Millennium:** `(year - 1) // 1000 + 1`. So 2026 is `026.M3`, 2000 is
  `000.M2`, 2001 is `001.M3`.
- A timezone-aware datetime is formatted in its own wall-clock time; nothing
  is converted.

## How it is built

`rewrite`'s AST pass replaces an `ImportFrom` whose module is `datetime`
(level 0) and which names `imperialtime` with:

1. the same import minus `imperialtime`, if any other names remain, and
2. a generated class definition bound to the requested name (or its
   `styled` alias): a `datetime.datetime` subclass whose `__str__` computes
   the format above.

Every generated node carries the import's own line, so the transform's
one-line-in, one-line-out invariant holds and tracebacks inside `__str__`
point at the import. The class body is self-contained generated Python:
nothing is imported from Liturgy at runtime. The rewrite applies in every
scope `_in_scope` visits (module, function, class bodies) and at the
`commune` prompt.

The base class is reached as `__import__("datetime").datetime`, without
depending on what the author has bound `datetime` to and without binding any
extra name, so `within datetime invoke imperialtime` works with or without a
separate `invoke datetime`.

mypy, which `augur` runs over the generated text before the AST pass, reports
the import as `Module "datetime" has no attribute "imperialtime"
[attr-defined]` and then treats the name as `Any`. `archetypes` drops that one
diagnostic as construct noise, the way it already drops `__litany__`.

## Non-goals

- No environment variable, no change to how plain datetimes or `logging`
  timestamps print. `str(datetime)` cannot be changed process-wide:
  `datetime.datetime` is an immutable built-in type.
- No `.imperial()` method on ordinary datetimes.
- `import datetime; datetime.imperialtime` is not supported. Only the
  `from`-import form is rewritten; the attribute form fails at runtime with
  the ordinary AttributeError.
- `.py` files cannot import it. It exists only in compiled Liturgy.
- No parser for Imperial date strings. Formatting only.

## Known limits, accepted

- Each module that imports `imperialtime` gets its own class. Two of them
  are both `datetime`s, but not the same type as each other.
  *(Correction, post-review: each import makes its own class, not each
  module. An import inside a rite makes a new class on every call, so its
  instances are not picklable and `type(stamp()) is type(stamp())` is
  False. Put the import at module level to share one class.)*
- Converting an existing plain datetime has no shortcut:
  `imperialtime.fromtimestamp(dt.timestamp(), dt.tzinfo)` or
  `imperialtime.combine(dt.date(), dt.time(), dt.tzinfo)`.
- Resolution is one year-fraction part, about 8 hours 46 minutes. The format
  has nothing finer.

## Approaches considered

1. **A `.imperial()` method**, by rewriting every no-argument `.imperial()`
   call into inline formatting with a runtime type check. Rejected: hidden
   rewriting of attribute calls, against the spirit of Chapter VI.
2. **A reserved word, `imperial(dt)`.** Rejected: widens the reserved-word
   surface for a formatting helper.
3. **`imperialtime` as an import the compiler provides** (chosen). Opt-in,
   named, works with `print` and f-strings, no reserved word.

An environment variable that changed every printed datetime was considered
first and dropped: Python does not allow it for plain datetimes.

## Left to the builder

- Where in `rewrite` the import rewrite lives and how the class body is
  generated (parsed from a template string or built as AST).
- How `transcribe`/`reverse` treat the line: the `.lit` text is unchanged
  Python import syntax, so it should round-trip as is. Confirm.
- Whether the archetype check (mypy) needs a stub or `Any` for the generated
  class.
- Docs: the five surfaces, with every documented output run before it ships.
