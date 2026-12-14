# Liturgy imperialtime Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `within datetime invoke imperialtime` gives a `datetime` subclass whose `str()` is the Imperial date, e.g. `0 951 026.M3`.

**Architecture:** `rewrite.ConstructPass` gains `visit_ImportFrom`: an import of `imperialtime` from `datetime` is replaced, on the import's own line, by the import minus that name plus a one-line generated class. `archetypes` drops mypy's one complaint about the import. Docs fan out to the five surfaces.

**Tech Stack:** Python 3.12+, `ast`, pytest.

**Spec:** `design/specs/2026-12-14-liturgy-imperialtime-design.md`

## Global Constraints

- No runtime: generated code imports nothing from Liturgy.
- The transform never adds or removes a line; every generated node carries the import's `lineno`.
- No `ast.walk` in `rewrite.py`.
- Check number `0`; fraction `min(999, floor(hours_since_jan1_00:00 * 0.11407955))`, three digits; year `year % 1000`, three digits; millennium `(year - 1) // 1000 + 1`; layout `"0 FFF YYY.MN"`.
- Tests run from the worktree against the main checkout's venv, which otherwise imports the main checkout's `src`:
  `env -u PYTHONDONTWRITEBYTECODE PYTHONPATH=src /Users/messagematrix/workspace/laboratory/tech-priest-liturgy/.venv/bin/pytest`
- Known failure on main, not ours: `tests/test_archetypes.py::test_a_coding_cookie_does_not_move_the_caret`.

## Review Focus

- An `imperialtime` import inside a rite (function scope) must be rewritten too. Test: `test_import_inside_a_rite`.
- `within datetime invoke *` must be left alone (no `imperialtime` appears). Test: `test_star_import_untouched`.
- A relative import `within .datetime invoke imperialtime` is the author's own module and must be left alone. Test: `test_relative_import_untouched`.
- An error raised while formatting must point at the import's `.lit` line. Test: `test_generated_class_sits_on_the_import_line`.
- `commune` compiles with `mode="single"`; the rewrite must work there. Test: `test_works_at_the_commune_prompt`.

---

### Task 1: The import rewrite

**Files:**
- Modify: `src/liturgy/rewrite.py` (new `visit_ImportFrom` on `ConstructPass`, beside `visit_With`; new module constant `_IMPERIALTIME`)
- Test: `tests/test_imperialtime.py` (create)

**Interfaces:**
- Produces: compiled `.lit` code in which `imperialtime` (or its alias) is a `datetime.datetime` subclass. Nothing importable.

- [ ] **Step 1: Write the failing tests** in `tests/test_imperialtime.py`. Helper: `run(src) -> dict` does `ns = {}; exec(compile_litany(src, "t.lit"), ns); return ns`.

```python
HEAD = "within datetime invoke imperialtime\n"

@pytest.mark.parametrize("args, expected", [
    ((2026, 12, 14, 19, 30), "0 952 026.M3"),
    ((2005, 7, 18, 16), "0 543 005.M3"),   # spec: real elapsed hours, not the lore's 549
    ((2026, 1, 1), "0 000 026.M3"),
    ((2000, 6, 1), "0 416 000.M2"),        # no year zero: 2000 closes M2
    ((2001, 1, 1), "0 000 001.M3"),
    ((2024, 12, 31, 23, 59), "0 999 024.M3"),  # leap-year overflow capped
    ((9999, 1, 1), "0 000 999.M10"),     # datetime.MAXYEAR
])
def test_format(args, expected):
    ns = run(HEAD + f"t = imperialtime{args}\n")
    assert str(ns["t"]) == expected
    assert f"{ns['t']}" == expected

def test_is_a_datetime_and_keeps_the_rest():
    ns = run(HEAD + "invoke datetime\nt = imperialtime(2026, 12, 14)\n")
    t = ns["t"]
    assert isinstance(t, ns["datetime"].datetime)
    assert t.isoformat() == "2026-12-14T00:00:00"
    assert f"{t:%Y}" == "2026"
    assert repr(t).startswith("imperialtime(2026, 12, 14")

def test_subclass_survives_construction_and_arithmetic():
    ns = run(HEAD + "within datetime invoke timedelta\nt = imperialtime.now()\n"
             "xs = [t + timedelta(1), t.replace(year=2000), t.astimezone(), imperialtime.fromtimestamp(0)]\n")
    assert all(type(x).__name__ == "imperialtime" for x in ns["xs"])

def test_alias():               # `invoke imperialtime styled it` -> ns["it"] formats; "imperialtime" not in ns
def test_mixed_import():        # `within datetime invoke datetime, imperialtime` -> both names bound, ns["datetime"] is datetime.datetime
def test_aware_uses_own_wall_clock():  # 2026-01-01 00:30+05:00 -> "0 000 026.M3" (UTC would be 2025)
def test_import_inside_a_rite(): # rite f(): within datetime invoke imperialtime; render str(imperialtime(2026,1,1)) -> "0 000 026.M3"
def test_star_import_untouched():      # `within datetime invoke *` compiles; "imperialtime" not in ns
def test_relative_import_untouched():  # ast of compiled tree (compiler._rewritten_tree) still has the ImportFrom with level 1
def test_works_at_the_commune_prompt(): # compile_litany(HEAD, "<commune>", mode="single") then eval str(imperialtime(2026,1,1)) in that ns
def test_generated_class_sits_on_the_import_line():
    # Line 3 import; every node of the generated ClassDef in compiler._rewritten_tree has lineno == 3,
    # and str() on a monkeypatched-broken instance (year attr raising) gives a traceback frame at t.lit line 3.
```

Use a `unsanctioned` first line in any test source that defines a `rite` without archetypes, or pass `sanction=False`; see `tests/test_sanction.py` for the house pattern.

- [ ] **Step 2: Run to verify they fail**

Run: `… pytest tests/test_imperialtime.py -v`
Expected: FAIL, `ImportError: cannot import name 'imperialtime' from 'datetime'`.

- [ ] **Step 3: Implement `ConstructPass.visit_ImportFrom(self, node) -> ast.stmt | list[ast.stmt]`**

Act only when `node.module == "datetime"`, `node.level == 0` and some alias has `name == "imperialtime"`. Return the `ImportFrom` with the remaining aliases (omitted when none remain) followed by one `ClassDef` per `imperialtime` alias, named `alias.asname or "imperialtime"`.

Build each class by parsing the template on the import's own line, so every node gets the right `lineno` with no traversal (no `ast.walk`):

```python
_IMPERIALTIME = (
    'class {name}(__import__("datetime").datetime): '
    "__str__ = lambda s: '0 %03d %03d.M%d' % ("
    "min(999, int((s - s.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0))"
    ".total_seconds() / 3600 * 0.11407955)), "
    "s.year % 1000, (s.year - 1) // 1000 + 1)"
)
# ast.parse("\n" * (node.lineno - 1) + _IMPERIALTIME.format(name=...)).body[0]
```

`int()` is floor here because the product is never negative. Subtracting two datetimes with the same `tzinfo` is wall-clock subtraction, which is what the spec asks of aware datetimes. `datetime.__format__` with an empty spec calls `str()`, so f-strings follow.

- [ ] **Step 4: Run to verify they pass**

Run: `… pytest tests/test_imperialtime.py -v`
Expected: all PASS.

- [ ] **Step 5: Check `anoint` staging maps the class to the import line**

Add to `tests/test_unction.py`:
```python
def test_imperialtime_maps_to_its_import_line():
    text, lm = unction.render_litany("intone(1)\nwithin datetime invoke imperialtime\n", "m.lit")
    gen = [i for i, l in enumerate(text.splitlines(), 1) if "imperialtime" in l]
    assert gen and all(lm[i] == 2 for i in gen)
```
Run it; expected PASS with no code change (`line_map` already locksteps). If it fails, fix in `unction.line_map`, not by changing the template.

- [ ] **Step 6: Full suite, then commit**

Run: `… pytest -q` — expected green apart from the known failure.
```bash
git add src/liturgy/rewrite.py tests/test_imperialtime.py tests/test_unction.py
git commit -m "feat(rewrite): within datetime invoke imperialtime"
```

### Task 2: `augur` stays quiet about the import

**Files:**
- Modify: `src/liturgy/archetypes.py` (`_is_carrier_noise`)
- Test: `tests/test_archetypes.py` (beside `test_a_run_that_is_all_carrier_noise_is_an_honest_empty_list`)

**Interfaces:**
- Consumes: `Diagnostic(code, message, …)` as parsed today.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_imperialtime_import_is_noise():
    lines, smap = mapping_of("within datetime invoke imperialtime\n")
    stdout = 'p.py:1:1: error: Module "datetime" has no attribute "imperialtime"  [attr-defined]\n'
    assert interpret(OracleRun(stdout, "", 1), lines, smap) == []

def test_another_missing_datetime_name_is_kept():
    lines, smap = mapping_of("within datetime invoke nonesuch\n")
    stdout = 'p.py:1:1: error: Module "datetime" has no attribute "nonesuch"  [attr-defined]\n'
    assert len(interpret(OracleRun(stdout, "", 1), lines, smap)) == 1
```
(The message text was printed by mypy on this machine, 2026-12-14.)

- [ ] **Step 2: Run to verify the first fails**

- [ ] **Step 3: Extend `_is_carrier_noise`** to also return True for `code == "attr-defined"` with message exactly `Module "datetime" has no attribute "imperialtime"`. Update its docstring to name the import beside the carriers.

- [ ] **Step 4: Run `tests/test_archetypes.py`; expected PASS** (bar the known failure). If mypy is installed, also run `liturgy augur` on a litany that imports and uses `imperialtime` and confirm no finding.

- [ ] **Step 5: Commit**
```bash
git add src/liturgy/archetypes.py tests/test_archetypes.py
git commit -m "fix(archetypes): the imperialtime import is not a finding"
```

### Task 3: Docs

**Files:**
- Modify: `docs/LIBER-LITURGIAE.md` (new section in Chapter X, "imperialtime: the Imperium's reckoning", after the last construct section)
- Modify: `docs/liber-liturgiae.html` (same text, per `docs/STYLE-COGITATOR.md`)
- Modify: `README.md`, `docs/index.html` (mirror the README), `docs/liturgy-data-slate.html` (one directive)
- Create: `examples/imperialtime.lit` if the LIBER's example is runnable as a file; `tests/test_examples.py` picks examples up — check how before adding.

- [ ] **Step 1: Write the LIBER section.** Cover: the import line; `str`/`intone`/f-string give `C FFF YYY.MN`; everything else is the datetime's own; the format rules and the three deliberate departures from the lore (elapsed hours, cap at 999, `000` at New Year), with the 5th-edition source; the limits (from-import only, `.lit` only, one class per module, ~8¾-hour resolution, converting with `fromtimestamp`). Use fixed dates in the example, never `now()`, so the output is stable.

- [ ] **Step 2: Run every documented command and paste its real output.** Expected: matches the text exactly.

- [ ] **Step 3: Propagate to the other four surfaces** and grep all five for the claim.

- [ ] **Step 4: Full suite; commit**
```bash
git add docs README.md examples tests
git commit -m "docs: imperialtime"
```
