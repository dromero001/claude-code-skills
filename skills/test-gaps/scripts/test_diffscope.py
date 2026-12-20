"""Tests for diffscope.py: diff parsing, test-file names, masking and functions per language.
Run: python -m unittest -v"""
import os
import sys
import textwrap
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diffscope as ds  # noqa: E402


class ParseDiff(unittest.TestCase):
    def test_added_lines_carry_their_new_line_numbers(self):
        diff = textwrap.dedent("""\
            diff --git a/shop/orders.py b/shop/orders.py
            index 1111111..2222222 100644
            --- a/shop/orders.py
            +++ b/shop/orders.py
            @@ -10,3 +10,4 @@ def list_orders(page, size):
                 rows = load()
            -    start = page * size
            +    start = (page - 1) * size
            +    end = start + size
                 return rows[start:end]
            @@ -40,0 +42,1 @@
            +LIMIT = 100
            """)
        ch = ds.parse_diff(diff)["shop/orders.py"]
        self.assertEqual(ch.added, {11: "    start = (page - 1) * size", 12: "    end = start + size", 42: "LIMIT = 100"})
        self.assertEqual(ch.deleted_at, {11})

    def test_new_files_deleted_files_and_pure_deletions(self):
        diff = textwrap.dedent("""\
            diff --git a/a.py b/a.py
            new file mode 100644
            --- /dev/null
            +++ b/a.py
            @@ -0,0 +1,2 @@
            +x = 1
            +y = 2
            \\ No newline at end of file
            diff --git a/gone.py b/gone.py
            deleted file mode 100644
            --- a/gone.py
            +++ /dev/null
            @@ -1 +0,0 @@
            -z = 3
            diff --git a/b.py b/b.py
            --- a/b.py
            +++ b/b.py
            @@ -5,2 +4,0 @@
            -old()
            -older()
            """)
        changes = ds.parse_diff(diff)
        self.assertEqual(set(changes), {"a.py", "b.py"})   # a deleted file has nothing left to test
        self.assertTrue(changes["a.py"].new_file)
        self.assertEqual(changes["a.py"].added, {1: "x = 1", 2: "y = 2"})
        self.assertEqual(changes["b.py"].added, {})
        self.assertEqual(changes["b.py"].deleted_at, {5})

    def test_plain_diff_u_without_git_prefixes_and_crlf(self):
        diff = "--- calc.py\t2026-12-20\r\n+++ calc.py\t2026-12-20\r\n@@ -1,2 +1,2 @@\r\n def f(x):\r\n-    return x\r\n+    return x + 1\r\n"
        self.assertEqual(ds.parse_diff(diff)["calc.py"].added, {2: "    return x + 1"})


class TestFiles(unittest.TestCase):
    def test_conventions_of_each_language(self):
        for path in ["tests/test_orders.py", "pkg/orders_test.py", "src/test/kotlin/com/x/FeesTest.kt",
                     "src/test/java/com/x/FeesTests.java", "Bank.Tests/FeesTests.cs", "src/fees.test.ts",
                     "web/__tests__/cart.js", "src/cart.spec.js", "src/integrationTest/kotlin/A.kt"]:
            self.assertTrue(ds.is_test_file(path), path)
        for path in ["shop/orders.py", "src/main/kotlin/com/x/Fees.kt", "src/contest.py", "src/latest.ts",
                     "src/main/java/com/x/Manifest.java", "Bank/Fees.cs", "src/main/kotlin/Credit.kt",
                     "src/main/java/Audit.java", "Games/Contest.cs"]:
            self.assertFalse(ds.is_test_file(path), path)


class Masking(unittest.TestCase):
    def test_python_strings_and_comments_are_masked_with_the_same_length(self):
        src = 'x = "a < b" + f\'{y}\'  # if c > d\ns = """\nz > 1\n"""\n'
        m = ds.mask(src, "python")
        self.assertEqual(len(m), len(src))
        self.assertNotIn("<", m)
        self.assertNotIn(">", m)
        self.assertEqual(m.count("\n"), src.count("\n"))
        self.assertTrue(m.startswith("x = "))

    def test_c_like_comments_strings_and_templates(self):
        src = 'let a = `x ${b > 1}`; // a > b\n/* c < d */ if (e > f) { s = "}"; }\n'
        m = ds.mask(src, "ts")
        self.assertIn("e > f", m)
        self.assertEqual(m.count(">"), 1)
        self.assertEqual(m.count("}"), 1)

    def test_csharp_verbatim_and_kotlin_raw_strings(self):
        self.assertNotIn("<", ds.mask('var p = @"C:\\a<b""c";', "csharp"))
        self.assertNotIn("<", ds.mask('val q = """a < b\n "x" """', "kotlin"))


class Functions(unittest.TestCase):
    def names(self, text, lang):
        return [(f.qualname, f.start, f.end) for f in ds.functions(textwrap.dedent(text), lang) if f.kind != "class"]

    def test_python_methods_nested_signatures_and_docstrings_at_column_zero(self):
        src = '''\
            class Cart:
                def total(self, items,
                          rate):
                    """Doc
            at column zero
                    """
                    return sum(items)

            def free(total):
                return total >= 50
            '''
        self.assertEqual(self.names(src, "python"), [("Cart.total", 2, 7), ("free", 9, 10)])

    def test_kotlin_block_expression_and_backtick_names(self):
        src = '''\
            class Fees(val rate: Double) {
                init {
                    require(rate >= 0)
                }
                fun fee(amount: Long): Long {
                    val s = "}"
                    return amount * 2
                }
                fun twice(x: Int) = x * 2
                @Test fun `charges the fee`() {
                }
            }
            '''
        self.assertEqual(self.names(src, "kotlin"),
                         [("Fees.init", 2, 4), ("Fees.fee", 5, 8), ("Fees.twice", 9, 9),
                          ("Fees.charges the fee", 10, 11)])

    def test_java_constructors_methods_and_abstract_methods_not_calls_or_fields(self):
        src = '''\
            public class Fees {
                private final int x = compute(3);
                public Fees(int x) { this.x = x; }
                public static long fee(long amount) {
                    if (amount > 0) {
                        return amount;
                    }
                    helper.call(1);
                    return 0;
                }
                abstract void nothing();
            }
            '''
        self.assertEqual(self.names(src, "java"), [("Fees.Fees", 3, 3), ("Fees.fee", 4, 10), ("Fees.nothing", 11, 11)])

    def test_typescript_functions_arrows_and_methods(self):
        src = '''\
            export function fee(a: number): number {
              return a * 2;
            }
            const twice = (x: number) => x * 2;
            const block = async (x) => {
              return x;
            };
            class A {
              total(items: Item[]): number {
                if (items.length > 0) {
                  return 1;
                }
                return 0;
              }
            }
            '''
        self.assertEqual(self.names(src, "ts"), [("fee", 1, 3), ("twice", 4, 4), ("block", 5, 7), ("A.total", 9, 14)])

    def test_csharp_methods_and_expression_bodies(self):
        src = '''\
            namespace Bank {
              public class Fees {
                public decimal Fee(decimal amount) {
                  return amount * 2m;
                }
                public bool IsFree(int n) => n > 3;
              }
            }
            '''
        self.assertEqual(self.names(src, "csharp"), [("Fees.Fee", 3, 5), ("Fees.IsFree", 6, 6)])

    def test_enclosing_picks_the_innermost_function(self):
        funcs = ds.functions("def outer():\n    def inner():\n        return 1\n    return inner\n", "python")
        self.assertEqual(ds.enclosing(funcs, 3).name, "inner")
        self.assertEqual(ds.enclosing(funcs, 4).name, "outer")
        self.assertIsNone(ds.enclosing(funcs, 9))


if __name__ == "__main__":
    unittest.main()
