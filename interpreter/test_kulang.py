#!/usr/bin/env python3
"""
test_kulang.py -- Test suite for the KULANG interpreter.
Run:  python test_kulang.py
Expects: "OK -- N tests passed" printed to stdout.

Uses only stdlib unittest so no external deps are needed.
"""

import os
import sys
import unittest

# Make sure we can import kulang from the same directory
sys.path.insert(0, os.path.dirname(__file__))
import kulang
from kulang import run_source, run_source_safe, KulangError, SealViolation


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def run(src: str) -> str:
    """Execute src and return captured stdout (trailing newline stripped)."""
    return run_source(src).rstrip("\n")


def run_lines(src: str):
    """Return list of stdout lines from src."""
    return run_source(src).splitlines()


# ---------------------------------------------------------------------------
# TEST CASES
# ---------------------------------------------------------------------------

class TestArithmetic(unittest.TestCase):

    def test_integer_addition(self):
        """1: basic integer add"""
        assert run("core.observe(1 + 2)") == "3"

    def test_float_arithmetic(self):
        """2: float arithmetic"""
        assert run("core.observe(3.5 * 2.0)") == "7"

    def test_operator_precedence(self):
        """3: operator precedence (* before +)"""
        assert run("core.observe(2 + 3 * 4)") == "14"

    def test_parenthesised_expression(self):
        """4: parentheses override precedence"""
        assert run("core.observe((2 + 3) * 4)") == "20"

    def test_modulo(self):
        """5: modulo operator"""
        assert run("core.observe(10 % 3)") == "1"

    def test_negation(self):
        """6: unary minus"""
        assert run("core.observe(-7)") == "-7"


class TestStrings(unittest.TestCase):

    def test_string_concat(self):
        """7: string concatenation with +"""
        assert run('core.observe("hello" + " " + "world")') == "hello world"

    def test_single_quoted_string(self):
        """8: single-quoted strings"""
        assert run("core.observe('razor ku')") == "razor ku"

    def test_escape_newline(self):
        """9: backslash escape \\n in string"""
        lines = run_lines('core.observe("line1\\nline2")')
        assert lines == ["line1", "line2"], f"got {lines}"

    def test_str_coercion(self):
        """10: str() coercion"""
        assert run("core.observe(str(42))") == "42"


class TestListsAndDicts(unittest.TestCase):

    def test_list_literal(self):
        """11: list literal + len"""
        assert run("core.observe(len([1, 2, 3]))") == "3"

    def test_dict_literal(self):
        """12: dict literal rendered"""
        out = run('x = {"name": "ku", "power": 9000}\ncore.observe(x)')
        assert "name: ku" in out
        assert "power: 9000" in out

    def test_range(self):
        """13: range(n) produces list"""
        assert run("core.observe(len(range(5)))") == "5"

    def test_range_start_end(self):
        """14: range(start, end)"""
        assert run("core.observe(len(range(2, 7)))") == "5"


class TestAssignmentAndSeal(unittest.TestCase):

    def test_assignment(self):
        """15: variable assignment + retrieval"""
        assert run("x = 99\ncore.observe(x)") == "99"

    def test_summon_alias(self):
        """16: summon is alias for assignment"""
        assert run("summon y = 42\ncore.observe(y)") == "42"

    def test_seal_binds(self):
        """17: seal stores value"""
        assert run("seal PI = 3.14159\ncore.observe(PI)") == "3.14159"

    def test_seal_prevents_rebind(self):
        """18: reassigning a sealed name raises SealViolation"""
        src = "seal PI = 3.14\nPI = 99"
        with self.assertRaises(SealViolation):
            run_source(src)

    def test_sigil_at_assignment(self):
        """19: @sigil-prefixed variable binding"""
        assert run("@boot = 'start'\ncore.observe(@boot)") == "start"

    def test_sigil_dollar(self):
        """20: $sigil-prefixed variable binding"""
        assert run("$state = 7\ncore.observe($state)") == "7"


class TestSpells(unittest.TestCase):

    def test_basic_spell_call(self):
        """21: define and call a spell"""
        src = """
spell double(x) {
    cut x * 2
}
core.observe(double(5))
"""
        assert run(src) == "10"

    def test_spell_multiple_statements(self):
        """22: spell with multiple statements, last is return value"""
        src = """
spell greet(name) {
    msg = "hello " + name
    cut msg
}
core.observe(greet("ku"))
"""
        assert run(src) == "hello ku"

    def test_pipe_simple(self):
        """23: pipe |> chains f(x)"""
        src = """
spell inc(x) { cut x + 1 }
result = 4 |> inc
core.observe(result)
"""
        assert run(src) == "5"

    def test_pipe_with_args(self):
        """24: pipe with partial args x |> f(y)"""
        src = """
spell add(a, b) { cut a + b }
result = 3 |> add(7)
core.observe(result)
"""
        assert run(src) == "10"

    def test_pipe_chain(self):
        """25: multi-step pipe chain"""
        src = """
spell double(x) { cut x * 2 }
spell inc(x) { cut x + 1 }
result = 5 |> double |> inc
core.observe(result)
"""
        assert run(src) == "11"


class TestCoreBuiltins(unittest.TestCase):

    def test_core_observe_returns_value(self):
        """26: core.observe returns its argument"""
        src = """
x = core.observe(42)
core.observe(x + 1)
"""
        lines = run_lines(src)
        assert lines == ["42", "43"]

    def test_core_map(self):
        """27: core.map applies spell to each element"""
        src = """
spell sq(x) { cut x * x }
result = core.map([1, 2, 3], sq)
core.observe(result)
"""
        assert run(src) == "[1, 4, 9]"

    def test_core_discern(self):
        """28: core.discern filters list"""
        src = """
spell big(x) { cut x > 3 }
result = core.discern([1, 2, 3, 4, 5], big)
core.observe(result)
"""
        assert run(src) == "[4, 5]"

    def test_core_fold(self):
        """29: core.fold left-folds list"""
        src = """
spell add(acc, x) { cut acc + x }
result = core.fold([1, 2, 3, 4], 0, add)
core.observe(result)
"""
        assert run(src) == "10"

    def test_len_string(self):
        """30: len() on string"""
        assert run('core.observe(len("kulang"))') == "6"


class TestRazorBuiltins(unittest.TestCase):

    def test_razor_arm_and_test(self):
        """31: razor.arm + razor.test"""
        src = """
x = razor.arm("commit-x")
core.observe(razor.test(x))
"""
        assert run(src) == "true"

    def test_razor_test_bare_value(self):
        """32: razor.test on unarmed value returns false"""
        assert run("core.observe(razor.test(42))") == "false"

    def test_razor_cut_fn(self):
        """33: razor.cut() returns a dict with cut=true"""
        src = """
result = razor.cut("noisy-commit", "spam")
core.observe(result)
"""
        out = run(src)
        assert "cut: true" in out
        assert "noisy-commit" in out


class TestRitualBuiltins(unittest.TestCase):

    def setUp(self):
        # Freeze time so outputs are deterministic
        os.environ["KULANG_FREEZE_TIME"] = "2099-01-01T00:00:00Z"

    def tearDown(self):
        os.environ.pop("KULANG_FREEZE_TIME", None)

    def test_ritual_boot(self):
        """34: ritual.boot returns dict with name and started_at"""
        src = """
r = ritual.boot("test-ritual")
core.observe(r)
"""
        out = run(src)
        assert "test-ritual" in out
        assert "2099-01-01T00:00:00Z" in out

    def test_ritual_seal(self):
        """35: ritual.seal closes the ritual"""
        src = """
r = ritual.boot("test-ritual")
sealed = ritual.seal(r, "proof-42")
core.observe(sealed)
"""
        out = run(src)
        assert "sealed: true" in out
        assert "proof-42" in out
        assert "ended_at" in out


class TestGlyphAndCrew(unittest.TestCase):

    def test_glyph_draw_json(self):
        """36: glyph.draw emits valid JSON line"""
        import json
        out = run_lines('glyph.draw("baihu", "gold")')
        assert len(out) == 1
        data = json.loads(out[0])
        assert data == {"glyph": "baihu", "color": "gold"}

    def test_crew_call(self):
        """37: crew.call returns standby string"""
        assert run('core.observe(crew.call("ghost"))') == "crew member ghost is on standby"

    def test_crew_combo(self):
        """38: crew.combo joins members with COMBO suffix"""
        out = run('core.observe(crew.combo(["alpha", "beta", "gamma"]))')
        assert out == "alpha + beta + gamma = COMBO"


class TestCooldown(unittest.TestCase):

    def test_cooldown_second_call_returns_nil(self):
        """39: spell with @cd(60) returns nil on immediate second call"""
        import time
        src = """
spell blast(x) @cd(60) {
    cut x * 2
}
a = blast(5)
b = blast(5)
core.observe(a)
core.observe(b)
"""
        lines = run_lines(src)
        # first call: 10; second call: prints cooldown warning then returns nil
        assert "10" in lines
        # nil output: core.observe(nil) prints "nil"
        assert "nil" in lines


class TestComments(unittest.TestCase):

    def test_comment_ignored(self):
        """40: comment lines are transparent"""
        src = """
# this is a comment
x = 5  # inline comment
core.observe(x)
"""
        assert run(src) == "5"


class TestErrorHandling(unittest.TestCase):

    def test_undefined_variable(self):
        """41: accessing undefined variable raises KulangError"""
        with self.assertRaises(KulangError):
            run_source("core.observe(ghost_variable)")

    def test_run_source_safe_undefined(self):
        """42: run_source_safe formats undefined as razor.cut line"""
        out = run_source_safe("core.observe(undefined_thing)")
        assert "razor.cut" in out

    def test_parse_error_safe(self):
        """43: run_source_safe handles parse error gracefully"""
        out = run_source_safe("spell (")
        assert "razor.cut" in out


class TestBoolAndNil(unittest.TestCase):

    def test_bool_true(self):
        """44: true literal"""
        assert run("core.observe(true)") == "true"

    def test_bool_false(self):
        """45: false literal"""
        assert run("core.observe(false)") == "false"

    def test_nil_literal(self):
        """46: nil literal"""
        assert run("core.observe(nil)") == "nil"

    def test_not_operator(self):
        """47: 'not' unary operator"""
        assert run("core.observe(not false)") == "true"


class TestIfWhen(unittest.TestCase):

    def test_if_then_true(self):
        """48: if/then branch taken"""
        src = """
x = 10
if x > 5 then {
    core.observe("big")
}
"""
        assert run(src) == "big"

    def test_if_then_else(self):
        """49: if/then/else else branch"""
        src = """
x = 2
if x > 5 then {
    core.observe("big")
} else {
    core.observe("small")
}
"""
        assert run(src) == "small"

    def test_when(self):
        """50: when expression (alias of if without else)"""
        src = """
armed = razor.arm("x")
when razor.test(armed) {
    core.observe("armed!")
}
"""
        assert run(src) == "armed!"


class TestInvoke(unittest.TestCase):

    def test_invoke_keyword(self):
        """51: invoke keyword calls a spell by name"""
        src = """
spell triple(x) { cut x * 3 }
result = invoke triple(4)
core.observe(result)
"""
        assert run(src) == "12"


class TestLoreAndRazor(unittest.TestCase):

    def test_lore_fork(self):
        """52: lore.fork returns faction dict"""
        out = run('core.observe(lore.fork("ninja"))')
        assert "ninja" in out
        assert "ninja/main" in out

    def test_amp_sigil_string(self):
        """53: &name evaluates to string"""
        assert run("core.observe(&DANGER)") == "DANGER"


# ---------------------------------------------------------------------------
# RUNNER
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromModule(sys.modules[__name__]))

    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)

    total = result.testsRun
    failures = len(result.failures) + len(result.errors)
    passed = total - failures

    print()
    if failures == 0:
        print(f"OK -- {passed} tests passed")
    else:
        print(f"FAIL -- {failures} failures/errors out of {total} tests")
        sys.exit(1)
