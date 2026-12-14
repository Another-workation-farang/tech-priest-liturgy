"""`within datetime invoke imperialtime`: a datetime subclass that prints the Imperial date."""

import ast

import pytest

from liturgy.compiler import _rewritten_tree, compile_litany

HEAD = "within datetime invoke imperialtime\n"


def run(src, **kw):
    ns = {}
    exec(compile_litany(src, "t.lit", **kw), ns)
    return ns


@pytest.mark.parametrize("args, expected", [
    ((2026, 12, 14, 19, 30), "0 952 026.M3"),
    ((2005, 7, 18, 16), "0 543 005.M3"),   # real elapsed hours, not the lore's 549
    ((2026, 1, 1), "0 000 026.M3"),
    ((2000, 6, 1), "0 416 000.M2"),        # no year zero: 2000 closes M2
    ((2001, 1, 1), "0 000 001.M3"),
    ((2024, 12, 31, 23, 59), "0 999 024.M3"),  # leap-year overflow capped
    ((9999, 1, 1), "0 000 999.M10"),       # datetime.MAXYEAR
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


def test_alias():
    ns = run("within datetime invoke imperialtime styled it\nt = it(2026, 1, 1)\n")
    assert str(ns["t"]) == "0 000 026.M3"
    assert "imperialtime" not in ns


def test_mixed_import():
    ns = run("within datetime invoke datetime, imperialtime\nt = imperialtime(2026, 1, 1)\n")
    import datetime
    assert ns["datetime"] is datetime.datetime
    assert str(ns["t"]) == "0 000 026.M3"


def test_aware_uses_own_wall_clock():
    ns = run(HEAD + "within datetime invoke timezone, timedelta\n"
             "t = imperialtime(2026, 1, 1, 0, 30, tzinfo=timezone(timedelta(hours=5)))\n")
    assert str(ns["t"]) == "0 000 026.M3"  # UTC would be 2025


def test_import_inside_a_rite():
    ns = run(HEAD.replace("within", "rite f() -> str:\n    within", 1)
             + "    render str(imperialtime(2026, 1, 1))\n"
             "out = f()\n")
    assert ns["out"] == "0 000 026.M3"


def test_star_import_untouched():
    ns = run("within datetime invoke *\n")
    assert "imperialtime" not in ns


def test_relative_import_untouched():
    tree = _rewritten_tree("within .datetime invoke imperialtime\n", "t.lit")
    imp = tree.body[0]
    assert isinstance(imp, ast.ImportFrom) and imp.level == 1
    assert [a.name for a in imp.names] == ["imperialtime"]


def test_works_at_the_commune_prompt():
    ns = {}
    exec(compile_litany(HEAD, "<commune>", mode="single"), ns)
    assert eval(compile_litany("str(imperialtime(2026, 1, 1))", "<commune>", mode="eval"), ns) == "0 000 026.M3"


def test_generated_class_sits_on_the_import_line():
    tree = _rewritten_tree("intone(1)\nintone(2)\n" + HEAD, "t.lit")
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
    assert all(n.lineno == 3 for n in ast.walk(cls) if hasattr(n, "lineno"))
