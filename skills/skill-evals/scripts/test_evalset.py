import json
import os
import tempfile
import unittest
from pathlib import Path

import evalset


def write(dir_: Path, name: str, data) -> Path:
    p = dir_ / name
    p.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return p


CASE = {"id": "c1", "fixture": {"files": {"src/a.py": "import os\n"}},
        "expected": [{"id": "e1", "file": "src/a.py", "keywords": ["os", "environ"]}]}


class LoadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / ".git").mkdir()

    def test_defaults_baseline_and_with_skill_conditions(self):
        es = evalset.load(write(self.tmp, "set.json", {"skill": "skills/x", "cases": [CASE]}))
        self.assertEqual({"baseline": {}, "with-skill": {"skills": ["skills/x"]}}, es.conditions)
        self.assertEqual(self.tmp, es.root)
        self.assertEqual(evalset.DEFAULT_PROMPT, es.cases[0].prompt)

    def test_a_flat_keyword_list_is_one_group_of_alternatives(self):
        es = evalset.load(write(self.tmp, "set.json", {"cases": [CASE]}))
        self.assertEqual([["os", "environ"]], es.cases[0].expected[0].keywords)
        self.assertEqual(["src/a.py"], es.cases[0].expected[0].files)

    def test_root_is_found_from_a_relative_path(self):
        nested = self.tmp / "results" / "x"
        nested.mkdir(parents=True)
        cwd = os.getcwd()
        os.chdir(self.tmp / "results")
        try:
            self.assertEqual(self.tmp, evalset.find_root(Path("x")))
        finally:
            os.chdir(cwd)

    def test_jsonl_one_case_per_line(self):
        es = evalset.load(write(self.tmp, "set.jsonl", json.dumps(CASE) + "\n\n" + json.dumps({**CASE, "id": "c2"})),
                          prompt="find bugs")
        self.assertEqual(["c1", "c2"], [c.id for c in es.cases])
        self.assertEqual("find bugs", es.cases[1].prompt)

    def test_validation_errors(self):
        bad = [
            {"cases": []},
            {"cases": [CASE, CASE]},
            {"cases": [{**CASE, "fixture": {}}]},
            {"cases": [{**CASE, "fixture": {"dir": "missing"}}]},
            {"cases": [{**CASE, "split": "test"}]},
            {"cases": [{**CASE, "expected": [{"id": "e1"}]}]},
            {"cases": [{**CASE, "expected": [{"file": "a.py"}]}]},
            {"cases": [{**CASE, "non_issues": [{"id": "e1", "file": "a.py"}]}]},
        ]
        for i, data in enumerate(bad):
            with self.subTest(i=i), self.assertRaises(evalset.EvalSetError):
                evalset.load(write(self.tmp, f"bad{i}.json", data))

    def test_dir_fixture_is_copied_into_the_workspace(self):
        fx = self.tmp / "fixtures" / "p"
        (fx / "src").mkdir(parents=True)
        (fx / "src" / "Main.kt").write_text("fun main() {}", encoding="utf-8")
        es = evalset.load(write(self.tmp, "set.json", {"cases": [{**CASE, "fixture": {"dir": "fixtures/p"}}]}))
        ws = self.tmp / "ws"
        evalset.materialise(es.cases[0], ws)
        self.assertEqual("fun main() {}", (ws / "src" / "Main.kt").read_text(encoding="utf-8"))
        self.assertEqual(["src/Main.kt"], evalset.fixture_files(es, es.cases[0]))

    def test_inline_files_cannot_escape_the_workspace(self):
        es = evalset.load(write(self.tmp, "set.json", {"cases": [{**CASE, "fixture": {"files": {"../x.py": ""}}}]}))
        with self.assertRaises(evalset.EvalSetError):
            evalset.materialise(es.cases[0], self.tmp / "ws")

    def test_fixture_identifiers_are_case_ids_and_identifier_shaped_stems(self):
        files = {"src/TransferMoney.kt": "", "src/crear_reserva.py": "", "src/book-room.ts": "",
                 "src/product.entity.ts": "", "src/Wiring.kt": "", "src/__init__.py": "", "src/App.kt": ""}
        es = evalset.load(write(self.tmp, "set.json", {"cases": [{**CASE, "fixture": {"files": files}}]}))
        self.assertEqual({"c1", "TransferMoney", "crear_reserva", "book-room"}, es.fixture_identifiers())


class SeedSetTest(unittest.TestCase):
    def test_the_shipped_eval_sets_load(self):
        for path in sorted((Path(__file__).resolve().parent.parent / "evals").glob("*/evalset.json")):
            with self.subTest(path=path.parent.name):
                es = evalset.load(path)
                self.assertGreaterEqual(len(es.cases), 3)
                for c in es.cases:
                    files = evalset.fixture_files(es, c)
                    for m in c.expected + c.non_issues:
                        for f in m.files:
                            self.assertTrue(any(x == f or x.endswith("/" + f) for x in files),
                                            f"{c.id}/{m.id}: {f} is not a fixture file")


if __name__ == "__main__":
    unittest.main()
