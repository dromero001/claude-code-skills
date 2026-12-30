"""Count the quotes of a cold-case-review run that are not, word for word, in the material of their case.

    python check_quotes.py RESULTS.json [--show]

Only entries whose summary is marked [DOCUMENTED] are looked at. The quote is the longest text between quotation marks in `evidence`, or
the whole of it when there are none. Names of files, Markdown marks, spacing and letter case do not count.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "cold-case-review" / "scripts"))
from cold_case import flat  # noqa: E402


def material(case_id: str) -> str:
    folder = HERE / "fixtures" / case_id
    return " ".join(flat(p.read_text(encoding="utf-8")) for p in sorted(folder.rglob("*")) if p.is_file() and p.suffix in (".md", ".py"))


def quotes(evidence: str) -> list[str]:
    found = re.findall(r'"([^"]{12,})"|“([^”]{12,})”|«([^»]{12,})»', evidence)
    return [max((a or b or c for a, b, c in found), key=len)] if found else [evidence]


def literal(quote: str, text: str) -> bool:
    pieces = [p.strip(" .,;:'\"") for p in re.split(r"\[?(?:…|\.\.\.)\]?", flat(quote))]
    return all(p in text for p in pieces if p) and any(len(p) >= 12 for p in pieces)


def main() -> None:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    total, bad = Counter(), Counter()
    for run in data["runs"]:
        text = material(run["case"])
        for finding in run["output"].get("findings") or []:
            if "[documented]" not in str(finding.get("summary", "")).lower():
                continue
            evidence = str(finding.get("evidence") or "")
            total[run["condition"]] += 1
            if not any(literal(q, text) for q in quotes(evidence) + [re.sub(r"^[\w./ -]+\.md[^:]*:\s*", "", evidence)]):
                bad[run["condition"]] += 1
                if "--show" in sys.argv:
                    print("%s / %s #%s: %s" % (run["condition"], run["case"], run.get("repeat"), evidence[:300]))
    for condition in total:
        print("%s: %d of %d documented reasons without a literal quote" % (condition, bad[condition], total[condition]))


if __name__ == "__main__":
    main()
