"""Tests for mutate_diff.py: which mutants each line gets, the budget and ordering, and real runs on small
Python projects - a mutant that survives, one that is killed, a timeout - that never leave a trace in the
project. Run: python -m unittest -v"""
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diffscope as ds  # noqa: E402
import mutate_diff as md  # noqa: E402

PY = [sys.executable, "-m", "unittest", "-q"]


def changes_of(src, lang, decl="", next_line=""):
    return [(op, change) for _, op, _, change in
            md.mutations_for_line(src, ds.mask(src, lang), lang, decl, next_line)]


def mutated_lines(src, lang, decl="", next_line=""):
    return [(op, line) for _, op, line, _ in md.mutations_for_line(src, ds.mask(src, lang), lang, decl, next_line)]


class Operators(unittest.TestCase):
    def test_python_condition_line(self):
        self.assertEqual(changes_of("    if total >= limit and not express:", "python"), [
            ("boundary", ">= -> >"),
            ("negate-condition", "if total >= limit and not express -> if not (total >= limit and not express)"),
            ("negate-condition", "remove not"),
            ("and-or", "and -> or")])

    def test_c_like_condition_line(self):
        self.assertEqual(changes_of("    if (amount > max || !allowed) {", "java"), [
            ("boundary", "> -> >="),
            ("negate-condition", "if (amount > max || !allowed) -> if (!(amount > max || !allowed))"),
            ("negate-condition", "remove !"),
            ("and-or", "|| -> &&")])

    def test_equality_identity_and_strict_equality(self):
        self.assertEqual(changes_of("x = a == b", "python"), [("equality", "== -> !=")])
        self.assertEqual(changes_of("ok = item is None", "python"), [("equality", "is -> is not")])
        self.assertEqual(changes_of("const ok = a !== b;", "ts"), [("equality", "!== -> ===")])

    def test_arithmetic_and_constants(self):
        self.assertEqual(changes_of("fee = amount * 15 / 1000", "python"), [
            ("arithmetic", "* -> /"), ("arithmetic", "/ -> *"), ("constant", "15 -> 16"), ("constant", "1000 -> 1001")])
        self.assertEqual(changes_of("total += 1", "python"), [("arithmetic", "+= -> -="), ("constant", "1 -> 0")])

    def test_strings_comments_generics_arrows_and_unary_minus_are_left_alone(self):
        self.assertEqual(changes_of('label = "a < b" + name  # c > d', "python"), [])
        self.assertEqual(changes_of("List<String> names = new ArrayList<>();", "java"), [])
        self.assertEqual(changes_of("const f = (x) => -x;", "ts"), [])
        self.assertEqual(changes_of("def f(self) -> int:", "python"), [])
        self.assertEqual(changes_of("# total > 0", "python"), [])

    def test_imports_annotations_and_decorators_are_not_mutated(self):
        for line, lang in [("from shop import x2", "python"), ("import com.x.Fee2;", "java"),
                           ("@Retry(times = 3)", "kotlin"), ("@lru_cache(maxsize=128)", "python"),
                           ("[Range(1, 10)]", "csharp")]:
            self.assertEqual(changes_of(line, lang), [], line)

    def test_returned_values_by_language_and_declared_type(self):
        self.assertEqual(mutated_lines("    return total - fee", "python")[0], ("return-value", "    return None"))
        self.assertEqual(mutated_lines("    return True", "python"), [("return-value", "    return False")])
        self.assertEqual(mutated_lines("        return amount * rate;", "java", "    public long fee(long amount) {")[0],
                         ("return-value", "        return 0;"))
        self.assertEqual(mutated_lines("        return name;", "java", "    public String name() {")[0],
                         ("return-value", "        return null;"))
        self.assertEqual(mutated_lines("        return amount * rate", "kotlin", "    fun fee(amount: Long): Long {")[0],
                         ("return-value", "        return 0L"))
        self.assertIn(("return-value", "        return !(a < b)"),
                      mutated_lines("        return a < b", "kotlin", "    fun lt(a: Int, b: Int): Boolean {"))
        self.assertEqual(mutated_lines("  return order.total;", "ts")[0], ("return-value", "  return null;"))
        self.assertEqual(mutated_lines("    return sum(items,", "python"), [])   # continues on the next line

    def test_removed_call_statements(self):
        self.assertEqual(mutated_lines("    audit.record(order.id, 'cancelled')", "python"),
                         [("remove-call", "    pass")])
        self.assertEqual(mutated_lines("        repository.save(order);", "java"), [("remove-call", "        ;")])
        self.assertEqual(mutated_lines("        events.publish(OrderCancelled(id))", "kotlin"),
                         [("remove-call", "        Unit")])
        self.assertEqual(mutated_lines("    await mailer.send(receipt);", "ts"), [("remove-call", "    ;")])
        self.assertEqual(changes_of("    order = repository.load(id)", "python"), [])         # an assignment
        self.assertEqual(changes_of("    repository.save(order)", "java"), [])               # statement continues
        self.assertEqual(changes_of("    items.stream()", "kotlin", next_line="        .map { it.price }"), [])
        self.assertEqual(changes_of("    print(total)", "python"), [])                       # output only

    def test_removed_raise_and_throw(self):
        self.assertEqual(mutated_lines('        raise InsufficientFunds(f"{owner}")', "python"),
                         [("remove-raise", "        pass")])
        self.assertEqual(mutated_lines('        throw new IllegalStateException("closed");', "java"),
                         [("remove-raise", "        ;")])
        self.assertEqual(mutated_lines("        throw CannotCancel(id)", "kotlin"), [("remove-raise", "        Unit")])
        self.assertEqual(changes_of("        throw new IllegalStateException(", "java"), [])     # continues
        self.assertEqual(changes_of("    val x = y ?: throw Missing()", "kotlin"), [])          # an expression

    def test_a_single_negation_is_removed_not_wrapped_and_a_compound_one_is_wrapped(self):
        self.assertEqual(changes_of("    if not ratings:", "python"),
                         [("negate-condition", "if not ratings -> if ratings")])
        self.assertIn(("negate-condition", "if not a or b -> if not (not a or b)"), changes_of("    if not a or b:", "python"))
        self.assertIn(("negate-condition", "remove not"), changes_of("    if not a or b:", "python"))
        self.assertEqual(changes_of("    if (!ready) {", "ts"), [("negate-condition", "remove !")])


def project(files):
    root = tempfile.mkdtemp(prefix="mutdiff-")
    for rel, text in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(textwrap.dedent(text))
    return root


def snapshot(root):
    """Every file under root with its content hash and modification time."""
    out = {}
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            with open(p, "rb") as f:
                out[os.path.relpath(p, root)] = (hashlib.sha256(f.read()).hexdigest(), os.stat(p).st_mtime_ns)
    return out


SHIPPING = {
    "shop/__init__.py": "",
    "shop/shipping.py": """\
        FREE_FROM = 50


        def shipping_cost(total):
            if total >= FREE_FROM:
                return 0
            return 4
        """,
    "tests/__init__.py": "",
    "tests/test_shipping.py": """\
        import unittest

        from shop.shipping import shipping_cost


        class ShippingTest(unittest.TestCase):
            def test_small_orders_pay(self):
                self.assertEqual(shipping_cost(30), 4)

            def test_big_orders_are_free(self):
                self.assertEqual(shipping_cost(80), 0)
        """,
}

# The change under review: the free-shipping rule (lines 5-6 of shop/shipping.py).
SHIPPING_DIFF = """\
--- a/shop/shipping.py
+++ b/shop/shipping.py
@@ -4,2 +4,4 @@
 def shipping_cost(total):
+    if total >= FREE_FROM:
+        return 0
     return 4
"""


class Planning(unittest.TestCase):
    def setUp(self):
        self.root = project(SHIPPING)
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_only_added_lines_of_source_files_are_mutated(self):
        p = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 30)
        self.assertEqual([(m.line, m.operator, m.change) for m in p.mutants], [
            (5, "boundary", ">= -> >"),
            (5, "negate-condition", "if total >= FREE_FROM -> if not (total >= FREE_FROM)"),
            (6, "return-value", "return 0 -> return 1")])
        self.assertTrue(all(m.function == "shipping_cost" for m in p.mutants))
        self.assertEqual([m.id for m in p.mutants], [1, 2, 3])

    def test_test_files_and_lines_that_do_not_match_the_diff_are_skipped(self):
        diff = SHIPPING_DIFF.replace("+        return 0", "+        return 99") + textwrap.dedent("""\
            --- a/tests/test_shipping.py
            +++ b/tests/test_shipping.py
            @@ -7,0 +8,1 @@
            +        self.assertEqual(shipping_cost(30), 4)
            """)
        p = md.plan(self.root, ds.parse_diff(diff), 30)
        self.assertEqual({m.line for m in p.mutants}, {5})
        self.assertIn("shop/shipping.py:6: the file does not match the diff here (stale diff?)", p.skipped)
        self.assertIn("tests/test_shipping.py: test file (tests are not mutated)", p.skipped)

    def test_the_budget_gives_every_line_a_mutant_before_any_line_gets_two(self):
        p = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 2)
        self.assertEqual([(m.line, m.operator) for m in p.mutants], [(5, "boundary"), (6, "return-value")])
        self.assertEqual(p.total_candidates, 3)

    def test_planning_is_deterministic_and_operators_can_be_chosen(self):
        a = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 30)
        b = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 30)
        self.assertEqual(a, b)
        only = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 30, {"return-value"})
        self.assertEqual([m.operator for m in only.mutants], ["return-value"])


class Running(unittest.TestCase):
    def setUp(self):
        self.root = project(SHIPPING)
        self.addCleanup(shutil.rmtree, self.root, True)
        self.before = snapshot(self.root)
        self.copies = []
        real = md.make_copy

        def recording(*a, **k):
            tmp, dest = real(*a, **k)
            self.copies.append(tmp)
            return tmp, dest
        md.make_copy = recording
        self.addCleanup(setattr, md, "make_copy", real)

    def assert_untouched(self):
        self.assertEqual(snapshot(self.root), self.before, "the project was modified")
        for tmp in self.copies:
            self.assertFalse(os.path.exists(tmp), f"throw-away copy left behind: {tmp}")

    def test_a_boundary_without_a_test_survives_and_a_checked_value_is_killed(self):
        p = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 30)
        info = md.execute(self.root, p, PY, 60, [], [], log=lambda s: None)
        self.assertNotIn("error", info)
        self.assertEqual({m.change: m.status for m in p.mutants}, {
            ">= -> >": "survived",                       # nobody tests a total of exactly 50
            "if total >= FREE_FROM -> if not (total >= FREE_FROM)": "killed",
            "return 0 -> return 1": "killed"})
        self.assert_untouched()
        report = md.render(p, "change.diff", PY, info, 30, False)
        self.assertIn("KILLED 2 | SURVIVED 1 | TIMEOUT 0 | INVALID 0   mutation score 66% (2/3)", report)
        self.assertIn("1. shop/shipping.py:5:14 [boundary] >= -> >   in shipping_cost", report)
        self.assertIn("exactly at this boundary", report)

    def test_adding_the_boundary_test_kills_the_survivor(self):
        path = os.path.join(self.root, "tests", "test_shipping.py")
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n    def test_exactly_fifty_is_free(self):\n        self.assertEqual(shipping_cost(50), 0)\n")
        self.before = snapshot(self.root)
        p = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 30)
        md.execute(self.root, p, PY, 60, [], [], log=lambda s: None)
        self.assertEqual([m.status for m in p.mutants], ["killed"] * 3)
        self.assert_untouched()

    def test_crlf_files_are_mutated_and_restored_byte_for_byte(self):
        path = os.path.join(self.root, "shop", "shipping.py")
        with open(path, "rb") as f:
            data = f.read()
        with open(path, "wb") as f:
            f.write(data.replace(b"\n", b"\r\n"))
        self.before = snapshot(self.root)
        p = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 30)
        md.execute(self.root, p, PY, 60, [], [], log=lambda s: None)
        self.assertEqual([m.status for m in p.mutants], ["survived", "killed", "killed"])
        self.assert_untouched()

    def test_red_tests_before_any_mutation_stop_the_run(self):
        p = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 30)
        failing = [sys.executable, "-c", "import sys; sys.exit(3)"]
        info = md.execute(self.root, p, failing, 60, [], [], log=lambda s: None)
        self.assertIn("the tests do not pass before any mutation (exit code 3)", info["error"])
        self.assertEqual({m.status for m in p.mutants}, {"pending"})
        self.assert_untouched()

    def test_an_endless_loop_times_out_and_counts_as_detected(self):
        loop = {
            "calc/__init__.py": "",
            "calc/count.py": "def count_up(n):\n    i = 0\n    while i < n:\n        i += 1\n    return i\n",
            "tests/__init__.py": "",
            "tests/test_count.py": "import unittest\nfrom calc.count import count_up\n\n\n"
                                   "class T(unittest.TestCase):\n    def test_counts(self):\n"
                                   "        self.assertEqual(count_up(3), 3)\n",
        }
        root = project(loop)
        self.addCleanup(shutil.rmtree, root, True)
        before = snapshot(root)
        diff = "--- a/calc/count.py\n+++ b/calc/count.py\n@@ -3,0 +4,1 @@\n+        i += 1\n"
        p = md.plan(root, ds.parse_diff(diff), 30, {"arithmetic"})
        self.assertEqual([m.change for m in p.mutants], ["+= -> -="])
        md.execute(root, p, PY, 3, [], [], log=lambda s: None)
        self.assertEqual(p.mutants[0].status, "timeout")
        self.assertEqual(snapshot(root), before)
        self.assertIn("TIMEOUT 1", md.render(p, "d", PY, {}, 30, False))

    def test_a_mutant_that_does_not_parse_is_invalid_and_not_run(self):
        p = md.plan(self.root, ds.parse_diff(SHIPPING_DIFF), 1)
        p.mutants[0].mutated = "    if total >=:"
        md.execute(self.root, p, PY, 60, [], [], log=lambda s: None)
        self.assertEqual(p.mutants[0].status, "invalid")
        self.assertIsNone(p.mutants[0].seconds)
        self.assert_untouched()

    def test_writes_outside_the_copy_are_refused(self):
        with self.assertRaises(RuntimeError):
            md._write_inside(self.root, "../outside.py", b"x", 0)


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.root = project(SHIPPING)
        self.addCleanup(shutil.rmtree, self.root, True)
        self.diff = os.path.join(tempfile.mkdtemp(prefix="mutdiff-diff-"), "change.diff")
        self.addCleanup(shutil.rmtree, os.path.dirname(self.diff), True)
        with open(self.diff, "w", encoding="utf-8") as f:
            f.write(SHIPPING_DIFF)

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = md.main([self.root, "--diff", self.diff, *args])
        return code, out.getvalue(), err.getvalue()

    def test_dry_run_lists_mutants_and_runs_nothing(self):
        marker = os.path.join(os.path.dirname(self.diff), "ran")
        cmd = f'"{sys.executable}" -c "open(r\'{marker}\', \'w\').close()"'
        before = snapshot(self.root)
        code, out, _ = self.run_main("--dry-run", "--test-cmd", cmd)
        self.assertEqual(code, 0)
        self.assertIn("#1 shop/shipping.py:5:14 [boundary] >= -> >   in shipping_cost", out)
        self.assertIn("dry run, nothing executed", out)
        self.assertFalse(os.path.exists(marker))
        self.assertEqual(snapshot(self.root), before)

    def test_survivors_give_exit_code_1_and_a_json_record(self):
        js = os.path.join(os.path.dirname(self.diff), "m.json")
        code, out, _ = self.run_main("--test-cmd", f'"{sys.executable}" -m unittest -q', "--json", js)
        self.assertEqual(code, 1, out)
        with open(js, encoding="utf-8") as f:
            record = json.load(f)
        self.assertEqual([m["status"] for m in record["mutants"]], ["survived", "killed", "killed"])

    def test_no_survivors_give_exit_code_0(self):
        code, out, _ = self.run_main("--test-cmd", f'"{sys.executable}" -m unittest -q', "--operators", "return-value")
        self.assertEqual(code, 0, out)
        self.assertIn("No mutant survived", out)

    def test_bad_operator_and_empty_diff_give_exit_code_2(self):
        self.assertEqual(self.run_main("--operators", "nonsense")[0], 2)
        with open(self.diff, "w", encoding="utf-8") as f:
            f.write("")
        code, out, _ = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("the diff is empty", out)


class Detection(unittest.TestCase):
    def detect(self, files):
        root = project(files)
        self.addCleanup(shutil.rmtree, root, True)
        return md.detect_test_command(root)

    def test_build_tools_and_python_runners(self):
        win = os.name == "nt"
        self.assertEqual(self.detect({"gradlew": "", "src/A.kt": ""}), r".\gradlew.bat test" if win else "./gradlew test")
        self.assertEqual(self.detect({"pom.xml": "<project/>"}), "mvn -q test")
        self.assertEqual(self.detect({"pom.xml": "<project/>", "mvnw": "", "mvnw.cmd": ""}),
                         r".\mvnw.cmd -q test" if win else "./mvnw -q test")
        self.assertEqual(self.detect({"Bank.sln": ""}), "dotnet test")
        self.assertEqual(self.detect({"package.json": '{"scripts": {"test": "vitest run"}}'}), "npm test --silent")
        self.assertIsNone(self.detect({"package.json": '{"scripts": {"test": "echo \\"Error: no test specified\\""}}'}))
        self.assertEqual(self.detect({"a/b.py": ""}), [sys.executable, "-m", "unittest", "-q", "-f"])


if __name__ == "__main__":
    unittest.main()
