"""The construct AST pass.

Carriers arrive as annotated assignments and `with` blocks. This turns them
into real semantics, and rejects the misuses the compiler can see.
"""

from __future__ import annotations

import ast
import re

from .constructs import (
    AUGUR_CARRIER,
    LITANY_CARRIER,
    heresy,
)
from .sourcemap import char_offset
from .transform import Consecration, ConstructFacts, Exemption

# The two litany guards fire either at compile time (a literal) or at run
# time (a computed value); one spelling per fault, shared by both tiers, so
# the diagnostics cannot drift apart.
_AT_LEAST_ONCE = "a litany must be chanted at least once"
_NO_NEGATIVE_REST = "a litany cannot rest for a negative span"

# The generated Python a rite's header begins with, up to its name.
# `remote rite` becomes `async def`, so the `async` is optional.
_DEF_HEADER = re.compile(r"(?:async\s+)?def\s+")


# `within datetime invoke imperialtime` binds a datetime subclass whose str()
# is the Imperial date. One physical line, so every node it yields carries the
# import's lineno; the hours-into-year product is floored by int() (never
# negative). Subtracting same-tzinfo datetimes is wall-clock subtraction.
_IMPERIALTIME = (
    'class {name}(__import__("datetime").datetime): '
    "__str__ = lambda s: '0 %03d %03d.M%d' % ("
    "min(999, int((s - s.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0))"
    ".total_seconds() / 3600 * 0.11407955)), "
    "s.year % 1000, (s.year - 1) // 1000 + 1)"
)


class ConstructPass(ast.NodeTransformer):
    def __init__(
        self,
        filename: str,
        lines: list[str],
        smap,
        py_lines: list[str],
        facts: ConstructFacts,
        sanction: bool = True,
    ) -> None:
        self.filename = filename
        self.lines = lines
        self.smap = smap
        self.py_lines = py_lines
        self.facts = facts
        # Every `Consecration` matched to a statement. What is left over at
        # the end of a module is a header that generated valid Python of
        # the wrong shape -- see `_reject_unsealed`.
        self._sealed: set[Consecration] = set()
        self._litany_seq = 0
        # A bare `unsanctioned` at the margin exempts the whole litany, so
        # the rule is simply off for this compilation. `visit_Interactive`
        # turns it off the same way, and so does a caller passing
        # `sanction=False`: one switch, so the three cannot drift apart.
        #
        # `sanction=False` is for a caller compiling Liturgy that nobody
        # authored -- `transcribe`, checking its own machine-made output.
        # It suppresses the archetype rule and NOTHING else: every other
        # rejection here is a property of well-formed Liturgy, while this
        # one is a policy about litanies an author writes.
        self._sanctioning = sanction and not facts.unsanctioned_file
        # True while inside a rite the author marked `unsanctioned`. The
        # mark is inherited -- see `_scope`.
        self._exempt = False

    def _heresy(self, node: ast.AST, message: str):
        """A located TechHeresy, in the same coordinates `constructs.heresy`
        uses.

        `node.col_offset` is a UTF-8 *byte* offset into the generated Python
        line, an `ast` quirk. `TechHeresy.offset` is read by
        `curse._LiveSeer.place_syntax`, which runs it through
        `SourceMap.to_lit` -- and every column the SourceMap knows is a
        *character* offset, because its spans come from `tokenize`. The
        carrier pass in `constructs.py` builds its offsets from
        `tok.start[1]`, which is already character-based. One exception
        class, one renderer: the conversion has to happen here.
        """
        line = node.lineno
        text = self.lines[line - 1] if line - 1 < len(self.lines) else ""
        py_line = self.py_lines[line - 1] if line - 1 < len(self.py_lines) else ""
        col = char_offset(py_line, node.col_offset or 0)
        return heresy(message, self.filename, line, col + 1, text)

    def _lit_col(self, node) -> int:
        """A node's 0-based column in the Liturgy line it came from.

        The same two-step every column here makes: `col_offset` is a UTF-8
        *byte* offset into the **generated Python** line (an `ast` quirk),
        so `char_offset` converts it against that line before the SourceMap
        -- which speaks characters throughout -- carries it back to Liturgy.
        """
        line = node.lineno
        py_line = self.py_lines[line - 1] if line - 1 < len(self.py_lines) else ""
        return self.smap.to_lit(line, char_offset(py_line, node.col_offset or 0))

    def _consecrated_target(self, stmt) -> ast.Name | None:
        """The name this statement consecrates, or None if it consecrates none.

        Nothing in the generated Python says a binding is consecrated any
        more -- that is the point; the annotation slot is the author's. The
        carrier pass recorded each header's row, column and name in
        `ConstructFacts`, and this is where the record is matched back to
        the statement it came from.

        The column is what makes the match exact, and dropping it would be a
        silent defect twice over: `consecrated A = 1; consecrated B = 2`
        puts two declarations on one row, and
        `consecrated PORT = 8080; PORT = 9` puts a declaration and a
        rebinding of the same name there -- which must still be rejected as
        a rebinding, not mistaken for a second declaration.
        """
        if isinstance(stmt, ast.Assign):
            if len(stmt.targets) != 1:
                return None
            target = stmt.targets[0]
        elif isinstance(stmt, ast.AnnAssign):
            # An annotation with no value binds nothing, and `consecrated
            # NAME` with no value never reached here even as a carrier.
            if stmt.value is None:
                return None
            target = stmt.target
        else:
            return None
        if not isinstance(target, ast.Name):
            return None
        seal = Consecration(target.lineno, self._lit_col(target), target.id)
        if seal not in self.facts.consecrated:
            return None
        self._sealed.add(seal)
        return target

    def _reject_unsealed(self) -> None:
        """Every `consecrated` header must have become a binding.

        While the construct travelled through the annotation slot, the
        shapes it does not accept were rejected for free: `consecrated
        A, B = 1, 2` generated `A: __consecrated__, B = 1, 2` and
        `consecrated A += 1` generated an annotated augmented assignment,
        and neither parses. Now the generated Python is whatever the author
        wrote minus one word -- all of those are ordinary valid Python --
        and nothing but this stands between the author and a name they
        believe is sealed and is not.

        `consecrated A: int` with no value is the same fault, and is new:
        the freed annotation slot is what makes it expressible at all.
        """
        unsealed = sorted(
            self.facts.consecrated - self._sealed, key=lambda s: (s.row, s.col)
        )
        if not unsealed:
            return
        seal = unsealed[0]
        text = self.lines[seal.row - 1] if seal.row - 1 < len(self.lines) else ""
        # A `Consecration` is in Liturgy coordinates and every other heresy
        # raised here is in generated-Python ones, which is what the curse
        # renderer maps back through the SourceMap. Hand it the same, or the
        # caret is mapped a second time and lands off the end of the line.
        raise heresy(
            f"{seal.name} is consecrated but not bound to a single value",
            self.filename, seal.row, self.smap.to_py(seal.row, seal.col) + 1,
            text,
        )

    # -- the declaration of archetypes -----------------------------------
    def _located_heresy(self, lineno: int, py_col: int, length: int, message: str):
        """A TechHeresy pointing at a span of the *generated Python* line.

        `_heresy` covers the common case -- a node whose own `col_offset`
        names the fault -- and underlines a single column. Two of the three
        sanction faults need neither: a missing return annotation is
        reported against the rite's *name*, which no node carries a
        location for, and every one of them reads better with the whole
        name underlined.

        `py_col` is a 0-based **character** column in the generated Python,
        the same coordinate `_heresy` hands over, because
        `curse._LiveSeer.place_syntax` maps both `offset` and `end_offset`
        through `SourceMap.to_lit` before drawing the caret.
        """
        text = self.lines[lineno - 1] if lineno - 1 < len(self.lines) else ""
        exc = heresy(message, self.filename, lineno, py_col + 1, text)
        exc.end_lineno = lineno
        exc.end_offset = py_col + 1 + length
        return exc

    def _py_col(self, node) -> int:
        """A node's 0-based *character* column in the generated Python line.

        `col_offset` counts UTF-8 bytes; everything downstream counts
        characters. This is `_lit_col` without the final hop back through
        the SourceMap -- which is what a heresy wants, since the renderer
        makes that hop itself.
        """
        py_line = self._py_line(node.lineno)
        return char_offset(py_line, node.col_offset or 0)

    def _py_line(self, lineno: int) -> str:
        return self.py_lines[lineno - 1] if lineno - 1 < len(self.py_lines) else ""

    def _exempted(self, node, kind: str) -> bool:
        """Did an `unsanctioned` modifier mark this statement?

        `Exemption` is recorded in Liturgy coordinates against the first
        token of the marked statement that survives the splice -- `rite`
        (or `remote`) for a rite, the name for a consecrated binding --
        which is exactly what `_lit_col` returns for the node the statement
        parsed into. See `transform.Exemption`.
        """
        return (
            Exemption(node.lineno, self._lit_col(node), kind)
            in self.facts.unsanctioned
        )

    def _reject_undeclared_rite(self, node) -> None:
        """Every parameter, and the return, must declare an archetype.

        Presence, not correctness: Liturgy can see that an annotation is
        written and cannot see whether it is true.

        `self`/`cls` are exempt in the *first* positional slot only, which
        is where a method's receiver actually is; a later parameter of that
        name is an ordinary parameter wearing the name and gets no pass.
        `*args` and `**kwargs` are annotatable in Python and so are not
        exempt. A `versicle` never reaches here -- a lambda is not a
        `FunctionDef`, and Python has no syntax for annotating one's
        parameters, so a rule requiring it would forbid the construct.
        """
        args = node.args
        positional = [*args.posonlyargs, *args.args]
        receiver = (
            positional[0]
            if positional and positional[0].arg in ("self", "cls")
            else None
        )
        ordered = [*positional]
        if args.vararg is not None:
            ordered.append(args.vararg)
        ordered += args.kwonlyargs
        if args.kwarg is not None:
            ordered.append(args.kwarg)

        for arg in ordered:
            if arg is receiver or arg.annotation is not None:
                continue
            raise self._located_heresy(
                arg.lineno,
                self._py_col(arg),
                len(arg.arg),
                f"{arg.arg} is unsanctioned; "
                "every parameter must declare its archetype",
            )

        if node.returns is None:
            raise self._located_heresy(
                node.lineno,
                self._rite_name_col(node),
                len(node.name),
                f"{node.name} is unsanctioned; "
                "a rite must declare what it renders",
            )

    def _rite_name_col(self, node) -> int:
        """The generated-Python column of a rite's own name.

        The AST gives a function's name as a bare string with no location
        of its own, and the only column it carries is that of `def` (or of
        `async`, for a `remote rite`). Searching the line for the name is
        not good enough -- `rite f(f):` generates `def f(f):`, whose first
        `f` is the one in `def` -- so the header keyword is matched
        explicitly and the name taken to begin where it ends.
        """
        start = self._py_col(node)
        py_line = self._py_line(node.lineno)
        match = _DEF_HEADER.match(py_line, start)
        return match.end() if match else start

    def _reject_undeclared_seal(self, stmt) -> None:
        """A consecrated name must declare its archetype.

        `consecrated PORT: int = 8080` generates `PORT: int = 8080`, so the
        annotated form is an `AnnAssign` and the bare one an `Assign`. That
        distinction is the whole check -- and it exists at all only because
        the carrier moved out of the annotation slot.

        Only a statement `_consecrated_target` already matched reaches
        here, so the bare form is an `Assign` with exactly one `Name`
        target.
        """
        if not isinstance(stmt, ast.Assign):
            return
        target = stmt.targets[0]
        if self._exempted(target, "consecrated"):
            return
        raise self._located_heresy(
            target.lineno,
            self._py_col(target),
            len(target.id),
            f"{target.id} is unsanctioned; "
            "a consecrated name must declare its archetype",
        )

    def _liturgy_source(self, node: ast.expr) -> str:
        """The Liturgy text of an expression, for an augury's message.

        The node's columns are generated-Python columns, and two mismatches
        stand between them and the Liturgy text.

        First, `col_offset`/`end_col_offset` are UTF-8 *byte* offsets (an
        `ast` quirk), while the SourceMap's spans are *character*-indexed --
        they come from `tokenize`, which counts characters. Byte offsets are
        converted to character offsets against the **generated Python**
        line -- the offsets are into that text, not the Liturgy line -- via
        `char_offset`, before the SourceMap is consulted.

        Second, a condition can be a parenthesised expression spanning
        several physical lines. Lines are identical in *number* between
        Liturgy and generated Python (the transform's invariant), but a
        diagnostic message must not itself contain a newline, so each
        covered line is sliced separately and the pieces are collapsed with
        a single space.

        Falls back to unparsing the Python if anything is missing.
        """
        try:
            parts = []
            for lineno in range(node.lineno, node.end_lineno + 1):
                py_line = self.py_lines[lineno - 1]
                lit_line = self.lines[lineno - 1]
                byte_start = node.col_offset if lineno == node.lineno else 0
                byte_end = (
                    node.end_col_offset
                    if lineno == node.end_lineno
                    else len(py_line.encode("utf-8"))
                )
                start = self.smap.to_lit(
                    lineno, char_offset(py_line, byte_start)
                )
                end = self.smap.to_lit(
                    lineno, char_offset(py_line, byte_end)
                )
                parts.append(lit_line[start:end].strip())
            text = " ".join(p for p in parts if p)
            if text:
                return text
        except Exception:
            pass
        return ast.unparse(node)

    # -- scopes ------------------------------------------------------
    def visit_Module(self, node):
        node = self._scope(node)
        # The root's visit is the last one to finish -- `_scope` descends
        # into every nested scope before returning -- so this is where the
        # whole file's consecrations have all been accounted for.
        self._reject_unsealed()
        return node

    def visit_Interactive(self, node):
        # `commune` compiles with mode="single", which parses to Interactive,
        # not Module. Without this the prompt got no scope visit at all: no
        # rebinding check, and -- worse -- no consecrated carrier ever
        # desugared, so on 3.12/3.13 the eagerly-evaluated annotation made
        # every `consecrated` at the prompt a NameError.
        #
        # The archetype rule is the one check the prompt does NOT get. Every
        # entry is its own compilation unit, so there is nowhere to put an
        # `unsanctioned` that would still be in force on the next line, and
        # a prompt that rejects `rite f(x):` is not a REPL anyone will use.
        # Chapter VIII's note about per-unit enforcement is the precedent.
        self._sanctioning = False
        node = self._scope(node)
        self._reject_unsealed()
        return node

    def visit_FunctionDef(self, node):
        return self._scope(node)

    def visit_AsyncFunctionDef(self, node):
        return self._scope(node)

    def visit_ClassDef(self, node):
        return self._scope(node)

    def _scope(self, node):
        """Every rule that is asked once per scope, in one place.

        The archetype rule is the last of them, so a scope that is wrong in
        an older way is still reported that way: a `consecrated` in a loop
        is a loop fault whether or not it declares an archetype.

        **An `unsanctioned` rite exempts everything nested inside it.** A
        rite marked here sets `_exempt` for the whole of its subtree and
        clears it on the way out, so a closure or a `pattern` defined
        within an exempt rite is exempt too. The alternative -- exempting
        the header and then nagging about a two-line helper three lines
        below it -- would make the modifier useless on exactly the legacy
        code it exists for, and there is no second word to reach for. A
        nested rite that wants sanctioning again can be lifted out; a
        module that wants the reverse has the bare `unsanctioned` line.
        """
        outer = self._exempt
        if isinstance(node, _RITES) and self._exempted(node, "rite"):
            self._exempt = True

        _reject_misplaced_auguries(node, self._heresy)
        consecrated = _collect_consecrated(
            node, self._heresy, self._consecrated_target
        )
        if consecrated:
            _reject_rebindings(node, consecrated, self._heresy)

        if self._sanctioning and not self._exempt:
            if isinstance(node, _RITES):
                self._reject_undeclared_rite(node)
            for stmt in consecrated.values():
                self._reject_undeclared_seal(stmt)

        self.generic_visit(node)
        self._exempt = outer
        return node

    # -- imperialtime ----------------------------------------------------
    def visit_ImportFrom(self, node):
        if node.module != "datetime" or node.level != 0:
            return node
        mine = [a for a in node.names if a.name == "imperialtime"]
        if not mine:
            return node
        node.names = [a for a in node.names if a.name != "imperialtime"]
        pad = "\n" * (node.lineno - 1)  # parse on the import's own line
        classes = [
            ast.parse(pad + _IMPERIALTIME.format(name=a.asname or "imperialtime")).body[0]
            for a in mine
        ]
        return ([node] if node.names else []) + classes

    # -- litany / augur --------------------------------------------------
    def visit_With(self, node):
        self.generic_visit(node)
        call = _carrier_call(node, LITANY_CARRIER)
        if call is not None:
            return self._litany(node, call)
        call = _carrier_call(node, AUGUR_CARRIER)
        if call is not None:
            return self._augur(node, call)
        return node

    def _litany(self, node, call):
        if len(call.args) == 2 and not call.keywords:
            raise self._heresy(node, "curse must be passed by keyword")
        if len(call.args) != 1:
            raise self._heresy(node, "litany takes one attempt count")
        for kw in call.keywords:
            if kw.arg is None:
                # `**mapping` -- kw.arg is None, and formatting that into
                # the message below produced "litany has no None argument".
                raise self._heresy(
                    node,
                    "litany takes no ** expansion; "
                    "name resting= and curse= in the header",
                )
            if kw.arg not in ("resting", "curse"):
                raise self._heresy(node, f"litany has no {kw.arg} argument")
        by_name = {kw.arg: kw.value for kw in call.keywords}
        if "curse" not in by_name:
            raise self._heresy(
                node, "litany needs curse= naming what to re-attempt on"
            )
        count, rest = call.args[0], by_name.get("resting")

        count_value = _literal_number(count)
        if isinstance(count_value, int) and count_value < 1:
            raise self._heresy(node, _AT_LEAST_ONCE)

        # The same two-tier guard the count gets. Unguarded, a negative
        # resting reached time.sleep *inside* the except handler, and the
        # ValueError it raised there replaced the retry -- an outer curse
        # could catch it as if the body itself had failed again.
        rest_value = _literal_number(rest) if rest is not None else None
        if rest_value is not None and rest_value < 0:
            raise self._heresy(node, _NO_NEGATIVE_REST)

        _reject_loop_control(node.body, self._heresy)
        suffix = self._litany_seq
        self._litany_seq += 1
        return _build_retry(node, count, rest, by_name["curse"], suffix)

    def _augur(self, node, call):
        if call.args or call.keywords:
            raise self._heresy(node, "augur takes no arguments")
        checks = []
        for stmt in node.body:
            if not isinstance(stmt, ast.Expr):
                raise self._heresy(
                    stmt, "an augury holds conditions, not statements"
                )
            # A call is a condition -- its truth is the omen. Two shapes
            # are not: a constant is the same omen every time (a docstring
            # in the block was silently a truthy "condition"), and a bare
            # walrus is an assignment wearing a condition's clothes.
            if isinstance(stmt.value, ast.Constant):
                raise self._heresy(
                    stmt, "an augury holds conditions; a constant is not one"
                )
            if isinstance(stmt.value, ast.NamedExpr):
                raise self._heresy(
                    stmt, "an augury holds conditions, not assignments"
                )
            checks.append(self._omen(node, stmt.value))
        return checks

    def _omen(self, header, test):
        """`if not (test): raise ImpureOffering("the omens forbid it -- ...")`."""
        loc = lambda n: ast.copy_location(n, header)  # noqa: E731
        message = f"the omens forbid it -- {self._liturgy_source(test)}"
        return loc(ast.If(
            test=loc(ast.UnaryOp(op=ast.Not(), operand=test)),
            body=[loc(ast.Raise(
                exc=loc(ast.Call(
                    func=loc(ast.Name(id="ValueError", ctx=ast.Load())),
                    args=[loc(ast.Constant(value=message))],
                    keywords=[],
                )),
                cause=None,
            ))],
            orelse=[],
        ))


def _literal_number(node):
    """The value of a numeric literal, `-1` included, else None.

    A negative literal is not an `ast.Constant`: the parser wraps it as
    `UnaryOp(USub, Constant)`, which is exactly the spelling the two
    compile-time guards above most need to see. The sign is unwrapped
    first so both spellings pass one predicate. Booleans are excluded --
    `True` is an int to isinstance, and nobody writing `resting=True`
    meant a number.
    """
    sign = 1
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        sign, node = -1, node.operand
    if (
        isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    ):
        return sign * node.value
    return None


_LOOPS = (ast.For, ast.AsyncFor, ast.While)
_RITES = (ast.FunctionDef, ast.AsyncFunctionDef)
_SCOPES = _RITES + (ast.ClassDef,)
_MODULES = (ast.Module, ast.Interactive)

# A `versicle` is a scope too, and it is the one that hides. It holds no
# statements, so no rule here has anything to say about its interior -- but a
# walrus inside one binds the *versicle's* local, not ours:
#
#     consecrated PORT = 8080
#     f = versicle: (PORT := 1)      # binds inside f; module PORT untouched
#
# so the traversal must still stop at it, or that correct program is rejected.
# A comprehension is deliberately NOT here: PEP 572 assigns a walrus inside
# one to the *containing* scope, which is ours, and a comprehension's own
# target never reaches `_stored_names`.
_EXPR_SCOPES = (ast.Lambda,)

_BOUNDARIES = _SCOPES + _EXPR_SCOPES


def _in_scope(nodes, stop=()):
    """Yield `nodes` and every descendant of them in the same scope.

    Recursion is by `ast.iter_child_nodes`, and halts *below* any node that
    opens a nested scope (or is listed in `stop`): the boundary node itself
    is yielded, so a caller can inspect it, but its children are not.

    This is the one traversal in this module, and `ast.walk` is deliberately
    not used anywhere in it. `ast.walk` flattens the tree, and every rule
    here turns on exactly the distinction that flattening destroys -- which
    scope a binding, a `universal`, a `cease` or an augury belongs to. Six
    separate defects on this branch have been a walk that lost a scope
    boundary.
    """
    for node in nodes:
        yield node
        if not isinstance(node, _BOUNDARIES + stop):
            yield from _in_scope(ast.iter_child_nodes(node), stop)


def _repeats(node) -> bool:
    """Does this node run its body more than once?

    An unconsumed `__litany__` carrier counts. `visit_With` has not turned it
    into a `for` yet -- `_scope` runs its checks before `generic_visit`
    descends -- but it is one, and a `consecrated` inside it would rebind on
    every attempt while looking like a single declaration: precisely what the
    rule against `consecrated` in a `foreach` exists to forbid.
    """
    return isinstance(node, _LOOPS) or (
        isinstance(node, ast.With) and _carrier_call(node, LITANY_CARRIER) is not None
    )


def _collect_consecrated(scope, mkerr, target_of) -> dict[str, ast.AST]:
    """Every `consecrated` declaration belonging to this scope, by name.

    `target_of` answers "does this statement consecrate a name, and which" --
    `ConstructPass._consecrated_target`, which reads the carrier pass's
    `ConstructFacts`. Nothing is rewritten: the generated Python for a
    declaration is already the plain (or annotated) assignment it should be.
    The statement itself is recorded, because the rebinding check compares
    by identity, and `_stored_names` reports an assignment against the
    statement node.

    Nested function and class scopes are left for their own visit.

    Recursion is by child node, like every other walker here. It used to
    recurse only into fields that were a list whose first element was an
    `ast.stmt`, which silently skipped `Try.handlers` (a list of
    `ExceptHandler`) and `Match.cases` (a list of `match_case`) -- neither
    element type is a statement, so a `consecrated` in a `curse` or a
    `wherein` block was never seen at all, and enforcement was simply off
    there.
    """
    found: dict[str, ast.AST] = {}

    def declare(stmt, target, in_loop):
        name = target.id
        if in_loop:
            raise mkerr(stmt, f"{name} is consecrated inside a loop")
        if name in found:
            raise mkerr(stmt, f"{name} is already consecrated")
        found[name] = stmt

    def descend(node, in_loop):
        for _field, value in ast.iter_fields(node):
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, ast.AST):
                        visit(item, in_loop)
            elif isinstance(value, ast.AST):
                visit(value, in_loop)

    def visit(node, in_loop):
        if isinstance(node, _BOUNDARIES):
            return  # its own visit will collect its own declarations
        target = target_of(node)
        if target is not None:
            declare(node, target, in_loop)
            return  # a declaration holds no further declarations
        descend(node, in_loop or _repeats(node))

    descend(scope, False)
    return found


def _reaching_declaration(scope):
    """The declaration a nested scope needs to rebind a name bound here.

    `universal` (`global`) names the module's binding; `adjacent`
    (`nonlocal`) the nearest enclosing rite's. They are not interchangeable,
    and conflating them is what made this check reject correct programs. A
    class body's names are reachable by neither -- a class scope takes no
    part in closure lookup and is not the module -- so nothing nested can
    rebind a `consecrated` declared in one.
    """
    if isinstance(scope, _MODULES):
        return ast.Global
    if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return ast.Nonlocal
    return None


def _reject_rebindings(scope, consecrated, mkerr) -> None:
    """Reject every rebinding the compiler can see.

    Descends through this scope's own blocks but NOT into nested function
    or class scopes: a function assigning the same name is making its own
    local binding, not rebinding ours.

    A nested scope counts only when it declares the name with the keyword
    that actually reaches this scope and then assigns to it, which is a real
    rebinding and is visible. What is not visible -- setattr, globals(),
    assignment through the module object, exec -- is not enforced, and the
    documentation says so.
    """
    declarations = set(consecrated)
    declaring = {id(node) for node in consecrated.values()}
    reaching = _reaching_declaration(scope)

    for node in _in_scope(scope.body):
        # A nested scope still binds its own *name* in our scope, so check
        # the node itself before handing its interior to _check_nested.
        for name, at in _stored_names(node):
            if name in declarations and id(at) not in declaring:
                raise mkerr(at, f"{name} is consecrated and may not be rebound")
        if isinstance(node, _SCOPES) and reaching is not None:
            _check_nested(node, declarations, reaching, mkerr)


def _check_nested(fn, declarations, reaching, mkerr) -> None:
    """A nested scope rebinds ours only by declaring the name and storing it.

    `reaching` is `ast.Global` when the `consecrated` is at module scope and
    `ast.Nonlocal` when it is in a rite. Only that keyword reaches; the other
    one names some other binding entirely, and rejecting on it rejects
    correct programs.

    Declarations are attributed to the scope that makes them, not harvested
    from the whole subtree, so a `universal` in a doubly-nested rite no
    longer condemns its parent's ordinary locals.
    """
    own = list(_in_scope(fn.body))
    declared = {
        name for node in own if isinstance(node, reaching) for name in node.names
    }
    condemned = declarations & declared
    if condemned:
        for node in own:
            for name, at in _stored_names(node):
                if name in condemned:
                    raise mkerr(
                        at, f"{name} is consecrated and may not be rebound"
                    )

    deeper = declarations
    if reaching is ast.Nonlocal and isinstance(
        fn, (ast.FunctionDef, ast.AsyncFunctionDef)
    ):
        # `nonlocal` binds to the nearest enclosing rite that holds the name
        # as a local, so a rite that binds it locally shields ours from
        # everything below. Merely declaring it `nonlocal` does not: that
        # makes the name free here, and a deeper `nonlocal` resolves straight
        # past to ours. A class body shields nothing, being skipped entirely
        # by closure lookup -- hence the isinstance guard.
        deeper = declarations - _locals_of(fn, own)

    for inner in own:
        if isinstance(inner, _SCOPES) and deeper:
            _check_nested(inner, deeper, reaching, mkerr)


def _locals_of(fn, own) -> set[str]:
    """The names this rite binds as its own -- parameters included."""
    declared = {
        name
        for node in own
        if isinstance(node, (ast.Global, ast.Nonlocal))
        for name in node.names
    }
    bound = {name for node in own for name, _ in _stored_names(node)}
    args = fn.args
    bound |= {
        a.arg for a in (*args.posonlyargs, *args.args, *args.kwonlyargs)
    }
    bound |= {a.arg for a in (args.vararg, args.kwarg) if a is not None}
    return bound - declared


def _stored_names(node):
    """(name, node) for every binding this statement performs."""
    if isinstance(node, ast.Assign):
        for t in node.targets:
            yield from ((n.id, node) for n in _names_in_target(t))
    elif isinstance(node, ast.AugAssign):
        yield from ((n.id, node) for n in _names_in_target(node.target))
    elif isinstance(node, ast.AnnAssign) and node.value is not None:
        yield from ((n.id, node) for n in _names_in_target(node.target))
    elif isinstance(node, ast.NamedExpr):
        yield node.target.id, node
    elif isinstance(node, (ast.For, ast.AsyncFor)):
        yield from ((n.id, node) for n in _names_in_target(node.target))
    elif isinstance(node, ast.withitem) and node.optional_vars is not None:
        # Unlike the other branches, `node` itself carries no location --
        # `withitem` has no lineno/col_offset -- so report against the
        # bound Name instead, which does.
        yield from (
            (n.id, n) for n in _names_in_target(node.optional_vars)
        )
    elif isinstance(node, ast.Delete):
        for t in node.targets:
            yield from ((n.id, node) for n in _names_in_target(t))
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        for alias in node.names:
            yield alias.asname or alias.name.split(".")[0], node
    # The three below bind as surely as an assignment does, and each one
    # silently rebound a consecrated name until it was listed here.
    elif isinstance(node, ast.ExceptHandler) and node.name is not None:
        # `curse MachineCurse styled PORT:`. The name is a plain str on the
        # handler, so the handler is what carries the location.
        yield node.name, node
    elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name is not None:
        # A capture pattern: `wherein PORT:`, `wherein X styled PORT:`,
        # `wherein [head, *PORT]:`.
        yield node.name, node
    elif isinstance(node, ast.MatchMapping) and node.rest is not None:
        # `wherein {**PORT}:`
        yield node.rest, node
    elif isinstance(node, ast.TypeAlias):
        # `archetype PORT = int` binds PORT as surely as an assignment;
        # left unlisted it silently rebound a consecrated name.
        yield node.name.id, node
    elif isinstance(node, _SCOPES):
        # `rite PORT():` / `pattern PORT:` bind PORT in the *declaring*
        # scope, which is the scope this walker is checking.
        yield node.name, node


def _names_in_target(target):
    if isinstance(target, ast.Name):
        yield target
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            yield from _names_in_target(elt)
    elif isinstance(target, ast.Starred):
        yield from _names_in_target(target.value)


def _carrier_call(node: ast.With, name: str):
    """The `__litany__(...)`/`__augur__()` call, if this With is a carrier."""
    if len(node.items) != 1:
        return None
    ctx = node.items[0].context_expr
    if (
        isinstance(ctx, ast.Call)
        and isinstance(ctx.func, ast.Name)
        and ctx.func.id == name
    ):
        return ctx
    return None


def _is_augur_carrier(stmt) -> bool:
    return isinstance(stmt, ast.With) and _carrier_call(stmt, AUGUR_CARRIER) is not None


def _is_one_line_augury(stmt) -> bool:
    """A bare annotation of the name `augur` -- `augur: x > 0` on one line."""
    return (
        isinstance(stmt, ast.AnnAssign)
        and isinstance(stmt.target, ast.Name)
        and stmt.target.id == "augur"
        and stmt.value is None
    )


def _is_docstring(stmt) -> bool:
    return (
        isinstance(stmt, ast.Expr)
        and isinstance(stmt.value, ast.Constant)
        and isinstance(stmt.value.value, str)
    )


def _reject_misplaced_auguries(scope, mkerr) -> None:
    """An augury is a precondition, so it opens a rite or it is nothing."""
    in_rite = isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef))
    allowed = set()
    if in_rite:
        body = scope.body
        j = 1 if body and _is_docstring(body[0]) else 0
        while j < len(body) and _is_augur_carrier(body[j]):
            allowed.add(id(body[j]))
            j += 1

    # `_in_scope` stops below a nested rite, so that rite's own legitimate
    # opening augury is left for its own scope visit to allow.
    for node in _in_scope(scope.body):
        # `augur: x > 0` on one line parses as an annotation of a variable
        # named augur, not as an augury -- and leaving it to annotate
        # silently would check nothing, in a rite or out of one. Rejected
        # everywhere a block augury would be judged, not only at a rite's
        # opening slot: the shape reads as a one-line augury wherever it
        # sits. An annotation *with* a value is unmistakably the author's.
        if _is_one_line_augury(node):
            raise mkerr(
                node,
                "an augury's conditions belong on the lines beneath augur:",
            )
        if _is_augur_carrier(node) and id(node) not in allowed:
            if not in_rite:
                raise mkerr(node, "an augury belongs at the opening of a rite")
            raise mkerr(node, "an augury must be the opening of its rite")


def _reject_loop_control(body, mkerr) -> None:
    """`cease`/`persist` at the litany's own level bind to the retry loop.

    Inside a real loop in the body they are the author's own, so this stops
    at loops as well as at scopes -- a loop is its own break target, a rite
    a different frame entirely.
    """
    for node in _in_scope(body, _LOOPS):
        if isinstance(node, ast.Break):
            raise mkerr(node, "cease in a litany body binds to the retry")
        if isinstance(node, ast.Continue):
            raise mkerr(node, "persist in a litany body binds to the retry")


def _build_retry(node, count, rest, curse, suffix):
    """for __i in range(__n): try: body; break; except curse: ...

    `__n`/`__i`/`__rest` carry a per-callsite `suffix` (see
    `ConstructPass._litany`) rather than being fixed names. Two litanies
    sharing a name would be a silent-corruption bug the moment one nests
    inside the other: the inner loop's assignments would overwrite the
    outer's bookkeeping before the outer's `except` handler ever compares
    attempt-count against total, so the outer's exhaustion check would
    simply never fire and its exception would vanish instead of
    propagating.

    `count` and `rest` are each bound once, up front, and guarded there:
    a bad value fails before the first attempt, not inside the except
    handler where its error would replace the retry and read as the
    body's own failure.
    """
    count_name = f"__liturgy_n_{suffix}"
    attempt_name = f"__liturgy_attempt_{suffix}"
    rest_name = f"__liturgy_rest_{suffix}"
    loc = lambda n: ast.copy_location(n, node)  # noqa: E731

    def guarded(name, value, threshold, op, message):
        """name = value; if name <op> threshold: raise ValueError(message)."""
        bind = loc(ast.Assign(
            targets=[loc(ast.Name(id=name, ctx=ast.Store()))], value=value
        ))
        check = loc(ast.If(
            test=loc(ast.Compare(
                left=loc(ast.Name(id=name, ctx=ast.Load())),
                ops=[op],
                comparators=[loc(ast.Constant(value=threshold))],
            )),
            body=[loc(ast.Raise(
                exc=loc(ast.Call(
                    func=loc(ast.Name(id="ValueError", ctx=ast.Load())),
                    args=[loc(ast.Constant(value=message))],
                    keywords=[],
                )),
                cause=None,
            ))],
            orelse=[],
        ))
        return [bind, check]

    header = guarded(count_name, count, 1, ast.Lt(), _AT_LEAST_ONCE)
    if rest is not None:
        header += guarded(rest_name, rest, 0, ast.Lt(), _NO_NEGATIVE_REST)

    # if __i == __n - 1: raise
    reraise = loc(ast.If(
        test=loc(ast.Compare(
            left=loc(ast.Name(id=attempt_name, ctx=ast.Load())),
            ops=[ast.Eq()],
            comparators=[loc(ast.BinOp(
                left=loc(ast.Name(id=count_name, ctx=ast.Load())),
                op=ast.Sub(),
                right=loc(ast.Constant(value=1)),
            ))],
        )),
        body=[loc(ast.Raise(exc=None, cause=None))],
        orelse=[],
    ))

    handler_body = [reraise]
    if rest is not None:
        # __import__("time").sleep(__rest) -- self-contained, no injected
        # import, and the already-bound, already-guarded name: nothing in
        # this handler can fail for the resting's own sake.
        handler_body.append(loc(ast.Expr(value=loc(ast.Call(
            func=loc(ast.Attribute(
                value=loc(ast.Call(
                    func=loc(ast.Name(id="__import__", ctx=ast.Load())),
                    args=[loc(ast.Constant(value="time"))],
                    keywords=[],
                )),
                attr="sleep",
                ctx=ast.Load(),
            )),
            args=[loc(ast.Name(id=rest_name, ctx=ast.Load()))],
            keywords=[],
        )))))

    attempt = loc(ast.Try(
        body=[*node.body, loc(ast.Break())],
        handlers=[loc(ast.ExceptHandler(
            # `curse` is the caller's expression, re-evaluated every time
            # this handler is reached -- i.e. once per failed attempt. Only
            # the attempt *count* carries a single-evaluation requirement;
            # a non-trivial curse= expression has no such guarantee.
            type=curse, name=None, body=handler_body
        ))],
        orelse=[],
        finalbody=[],
    ))

    loop = loc(ast.For(
        target=loc(ast.Name(id=attempt_name, ctx=ast.Store())),
        iter=loc(ast.Call(
            func=loc(ast.Name(id="range", ctx=ast.Load())),
            args=[loc(ast.Name(id=count_name, ctx=ast.Load()))],
            keywords=[],
        )),
        body=[attempt],
        orelse=[],
    ))

    return [*header, loop]
