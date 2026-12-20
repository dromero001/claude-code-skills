"""Tests for map_tests.py: direct, indirect, mocked-only and untested changed functions, and test cases in each
language. Run: python -m unittest -v"""
import io
import os
import shutil
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diffscope as ds  # noqa: E402
import map_tests  # noqa: E402


def project(files):
    root = tempfile.mkdtemp(prefix="maptests-")
    for rel, text in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(textwrap.dedent(text))
    return root


def whole_file_diff(root, *paths):
    """A diff that adds every line of the given files (as if they were new)."""
    parts = []
    for p in paths:
        with open(os.path.join(root, p), encoding="utf-8") as f:
            lines = f.read().split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        parts.append(f"--- /dev/null\n+++ b/{p}\n@@ -0,0 +1,{len(lines)} @@\n" + "".join(f"+{l}\n" for l in lines))
    return "".join(parts)


SHOP = {
    "shop/__init__.py": "",
    "shop/pricing.py": """\
        def discount(total):
            return total * 0.1 if total > 100 else 0


        def total_with_discount(items):
            total = sum(items)
            return total - discount(total)


        def delivery_fee(zone):
            return 5 if zone == "far" else 2


        def checkout(items, zone):
            return total_with_discount(items) + delivery_fee(zone)


        def tax(amount):
            return round(amount * 0.21, 2)
        """,
    "tests/__init__.py": "",
    "tests/test_pricing.py": """\
        import unittest
        from unittest.mock import patch

        from shop.pricing import checkout, total_with_discount


        class PricingTest(unittest.TestCase):
            def test_total_with_discount(self):
                self.assertEqual(total_with_discount([200]), 180)

            @patch("shop.pricing.delivery_fee", return_value=0)
            def test_checkout_without_fee(self, _fee):
                self.assertEqual(checkout([10], "near"), 10)

            def helper(self):
                return tax(1)   # not a test case: its name does not start with test
        """,
}


class Mapping(unittest.TestCase):
    def setUp(self):
        self.root = project(SHOP)
        self.addCleanup(shutil.rmtree, self.root, True)
        self.report = map_tests.build(self.root, ds.parse_diff(whole_file_diff(self.root, "shop/pricing.py")), "t")
        self.by_name = {cf.name: cf for cf in self.report.functions}

    def test_a_function_a_test_calls_is_direct(self):
        cf = self.by_name["total_with_discount"]
        self.assertEqual(cf.status, "direct")
        self.assertEqual(cf.direct, ["tests/test_pricing.py::PricingTest.test_total_with_discount"])

    def test_a_function_reached_through_one_caller_is_indirect(self):
        cf = self.by_name["discount"]
        self.assertEqual(cf.status, "indirect")
        self.assertIn("tests/test_pricing.py::PricingTest.test_total_with_discount (via total_with_discount)",
                      cf.indirect)

    def test_a_function_only_patched_is_mocked_only(self):
        cf = self.by_name["delivery_fee"]
        self.assertEqual(cf.status, "mocked-only")
        self.assertEqual(cf.mocked_in, ["tests/test_pricing.py::PricingTest.test_checkout_without_fee"])

    def test_a_function_no_test_reaches_is_untested_even_if_a_helper_in_a_test_file_calls_it(self):
        self.assertEqual(self.by_name["tax"].status, "untested")

    def test_the_report_lists_what_no_real_test_reaches(self):
        text = map_tests.render(self.report)
        self.assertIn("5 changed function(s): 2 direct, 1 indirect, 1 mocked-only, 1 untested", text)
        self.assertIn("No real test reaches: shop/pricing.py:10 delivery_fee, shop/pricing.py:18 tax", text)

    def test_changed_tests_are_listed_not_mapped(self):
        diff = whole_file_diff(self.root, "tests/test_pricing.py")
        rep = map_tests.build(self.root, ds.parse_diff(diff), "t")
        self.assertEqual(rep.functions, [])
        self.assertEqual(rep.changed_tests["tests/test_pricing.py"],
                         ["PricingTest.test_total_with_discount", "PricingTest.test_checkout_without_fee"])

    def test_command_line_with_a_diff_file_and_json(self):
        diff_path = os.path.join(self.root, "change.diff")
        with open(diff_path, "w", encoding="utf-8") as f:
            f.write(whole_file_diff(self.root, "shop/pricing.py"))
        out = io.StringIO()
        with redirect_stdout(out):
            code = map_tests.main([self.root, "--diff", diff_path, "--json", os.path.join(self.root, "m.json")])
        self.assertEqual(code, 0)
        self.assertIn("tax (lines 18-19, changed 18-19) - UNTESTED", out.getvalue())
        self.assertTrue(os.path.isfile(os.path.join(self.root, "m.json")))


class TestCasesPerLanguage(unittest.TestCase):
    def names(self, rel, text):
        return [t.name for t in map_tests.test_cases(rel, textwrap.dedent(text))]

    def test_junit_kotlin_and_java(self):
        kt = """\
            class FeesTest {
                @Test
                fun `charges one and a half percent`() {
                    assertEquals(15, fee(1000))
                }
                private fun helper() = fee(1)
                @ParameterizedTest @ValueSource(ints = [1, 2])
                fun rounds(n: Int) { fee(n) }
            }
            """
        self.assertEqual(self.names("src/test/kotlin/FeesTest.kt", kt),
                         ["FeesTest.charges one and a half percent", "FeesTest.rounds"])
        java = """\
            class FeesTest {
                @Test
                void chargesTheFee() {
                    assertEquals(15, Fees.fee(1000));
                }
                void notATest() {}
            }
            """
        self.assertEqual(self.names("src/test/java/FeesTest.java", java), ["FeesTest.chargesTheFee"])

    def test_jest_and_vitest(self):
        js = """\
            describe('fee', () => {
              it('charges 1.5%', () => {
                expect(fee(1000)).toBe(15);
              });
              test.each([[1], [2]])('rounds %i', (n) => {
                fee(n);
              });
            });
            """
        cases = map_tests.test_cases("src/fee.test.ts", textwrap.dedent(js))
        self.assertEqual([(t.name, t.start, t.end) for t in cases], [("charges 1.5%", 2, 4), ("rounds %i", 5, 7)])

    def test_xunit_nunit_mstest(self):
        cs = """\
            public class FeesTests {
                [Fact]
                public void ChargesTheFee() { Assert.Equal(15m, Fees.Fee(1000m)); }
                [TestMethod]
                public void Rounds() { }
                public void Helper() { }
            }
            """
        self.assertEqual(self.names("Bank.Tests/FeesTests.cs", cs), ["FeesTests.ChargesTheFee", "FeesTests.Rounds"])


class Mocks(unittest.TestCase):
    def test_recognises_the_usual_test_doubles(self):
        for raw in ['@patch("shop.pricing.fee")', 'patch.object(pricing, "fee")', 'jest.spyOn(api, "fee").mockReturnValue(1)',
                    "when(repo.fee(any())).thenReturn(1)", "every { repo.fee(any()) } returns 1",
                    "mock.Setup(r => r.fee(It.IsAny<int>())).Returns(1)", "fee = MagicMock(return_value=3)"]:
            self.assertTrue(map_tests.mocks(raw, "fee"), raw)
        self.assertFalse(map_tests.mocks('assertEqual(fee(1), 2)  # patch("x.other")', "fee"))


if __name__ == "__main__":
    unittest.main()
