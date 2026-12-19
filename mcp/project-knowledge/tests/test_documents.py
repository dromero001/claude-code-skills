"""Parsers: decision records in several templates, glossaries in several shapes, changelogs and rule files."""
import textwrap
import unittest

import helpers  # noqa: F401
from project_knowledge import documents, markdown


def parsed(text):
    lines = textwrap.dedent(text).split("\n")
    meta, first = markdown.split_front_matter(lines)
    return lines, meta, first, markdown.sections(lines, first)


def decision(name, text):
    lines, meta, first, file_sections = parsed(text)
    return documents.parse_decision(f"docs/adr/{name}", lines, meta, first, file_sections)


class Decisions(unittest.TestCase):
    def test_nygard_template_with_a_status_section(self):
        d = decision("0001-record-decisions.md", """\
            # 1. Record architecture decisions

            Date: 2026-01-05

            ## Status

            Accepted

            ## Context
            Why.

            ## Decision
            What.

            ## Consequences
            So what.
            """)
        self.assertEqual((d.id, d.number, d.title, d.status, d.date),
                         ("ADR-0001", 1, "Record architecture decisions", "accepted", "2026-01-05"))
        self.assertEqual(sorted(d.sections), ["consequences", "context", "decision"])
        self.assertEqual(d.sections["consequences"][1:3], (15, 16))

    def test_bullet_metadata_and_a_superseded_status(self):
        d = decision("0002-kafka.md", """\
            # 2. Publish to Kafka

            - Status: superseded by [ADR-0005](0005-outbox.md)
            - Date: 2026-02-01
            """)
        self.assertEqual((d.status, d.superseded_by, d.date), ("superseded", ["ADR-0005"], "2026-02-01"))

    def test_madr_front_matter_and_decision_outcome_with_nested_consequences(self):
        d = decision("0004-webhooks.md", """\
            ---
            status: proposed
            date: 2026-03-01
            ---

            # Detect missed webhooks

            ## Decision Outcome

            Chosen option: nightly reconciliation.

            ### Consequences

            * Good, because nothing is missed.
            """)
        self.assertEqual((d.id, d.title, d.status, d.date), ("ADR-0004", "Detect missed webhooks", "proposed",
                                                             "2026-03-01"))
        self.assertIn("nightly reconciliation", d.sections["decision"][3])
        self.assertIn("nothing is missed", d.sections["decision"][3])
        self.assertIn("nothing is missed", d.sections["consequences"][3])
        self.assertEqual(d.start, 6)  # the citation starts at the title, after the front matter

    def test_spanish_records(self):
        d = decision("0006-facturas.md", """\
            # 6. Facturas en PDF

            - Estado: Reemplazada por ADR-0009
            - Fecha: 2026-04-01

            ## Consecuencias
            Una cola.
            """)
        self.assertEqual((d.status, d.superseded_by, d.date), ("superseded", ["ADR-0009"], "2026-04-01"))
        self.assertIn("consequences", d.sections)

    def test_status_words_in_both_languages(self):
        cases = {"Accepted": "accepted", "Aceptada": "accepted", "Propuesta": "proposed", "Draft": "proposed",
                 "Rejected": "rejected", "Obsoleta": "deprecated", "Accepted, superseded by 7": "superseded",
                 "": "unknown"}
        for written, status in cases.items():
            self.assertEqual(documents.normalize_status(written), status, written)

    def test_an_index_in_the_adr_folder_is_not_a_decision(self):
        self.assertIsNone(decision("README.md", "# Decision log\n\nOne file per decision.\n"))

    def test_supersedes_links_are_made_symmetric(self):
        old = decision("0002-a.md", "# 2. A\n\n- Status: accepted\n")
        new = decision("0005-b.md", "# 5. B\n\n- Status: accepted\n- Supersedes: ADR-0002\n")
        documents.link_decisions([old, new])
        self.assertEqual((old.superseded_by, new.supersedes), (["ADR-0005"], ["ADR-0002"]))


def glossary(text):
    lines, _, _, file_sections = parsed(text)
    return documents.parse_glossary("docs/GLOSSARY.md", lines, file_sections)


class Glossary(unittest.TestCase):
    def test_the_domain_glossary_skill_format(self):
        entries = glossary("""\
            # Glossary

            ## Sales

            ### Customer
            **Means:** Someone who has placed an order.
            **Not:** A visitor.
            **Avoid:** *client* (the API consumer), user — too vague; buyer
            **In the code:** `Customer`
            **Decided:** 2026-01-01, kick-off
            """)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual((e.term, e.area, e.means, e.not_, e.in_code, e.decided),
                         ("Customer", "Sales", "Someone who has placed an order.", "A visitor.", "`Customer`",
                          "2026-01-01, kick-off"))
        self.assertEqual(e.avoid, ["client", "user", "buyer"])
        self.assertEqual((e.start, e.end), (5, 10))

    def test_labels_in_spanish_and_values_that_wrap(self):
        (e,) = glossary("""\
            ## Envío
            **Significa:** Los paquetes de un pedido,
            con un transportista.
            **Evitar:** entrega, paquete
            """)
        self.assertEqual((e.term, e.means, e.avoid), ("Envío", "Los paquetes de un pedido, con un transportista.",
                                                       ["entrega", "paquete"]))

    def test_a_table_glossary(self):
        entries = glossary("""\
            # Glossary

            ## Payments

            | Term | Definition | Avoid |
            |------|------------|-------|
            | Refund | Money returned | reimbursement, chargeback |
            | Capture | Taking the money | — |
            """)
        self.assertEqual([(e.term, e.area, e.avoid, e.start) for e in entries],
                         [("Refund", "Payments", ["reimbursement", "chargeback"], 7), ("Capture", "Payments", [], 8)])

    def test_a_bold_list_glossary(self):
        entries = glossary("# Glossary\n\n- **Basket**: items not yet ordered.\n- **Order** — a confirmed basket.\n")
        self.assertEqual([(e.term, e.means) for e in entries],
                         [("Basket", "items not yet ordered."), ("Order", "a confirmed basket.")])

    def test_plain_headings_with_a_definition(self):
        entries = glossary("# Glossary\n\n## Basket\nItems not yet ordered.\n\n## Order\nA confirmed basket.\n")
        self.assertEqual([(e.term, e.means) for e in entries],
                         [("Basket", "Items not yet ordered."), ("Order", "A confirmed basket.")])

    def test_avoided_words_drop_reasons_and_markup(self):
        self.assertEqual(documents.avoided_words('purchase, booking — reserves a slot; "parcel" (as in post), none'),
                         ["purchase", "booking", "parcel"])
        self.assertEqual(documents.avoided_words("none"), [])


class Changelog(unittest.TestCase):
    def test_keep_a_changelog_releases(self):
        lines, _, _, file_sections = parsed("""\
            # Changelog

            ## [Unreleased]
            - Next.

            ## [1.10.0] - 2026-05-01
            ### Added
            - Ten.

            ## v1.9.2 (2026-04-01)
            - Nine.
            """)
        releases = documents.parse_changelog("CHANGELOG.md", lines, file_sections)
        self.assertEqual([(r.version, r.date, r.start, r.end) for r in releases],
                         [("Unreleased", "", 3, 4), ("1.10.0", "2026-05-01", 6, 8), ("1.9.2", "2026-04-01", 10, 11)])
        self.assertGreater(documents.version_key("1.10.0"), documents.version_key("1.9.2"))


class Rules(unittest.TestCase):
    def test_items_paragraphs_and_code_blocks_with_lines(self):
        lines, meta, _, file_sections = parsed("""\
            # Rules

            Read the design first.

            - One rule
              that wraps.
              - a nested detail
            - Another rule.

            ## Build

            ```bash
            make check

            make lint
            ```
            """)
        rules = documents.parse_rules("CLAUDE.md", lines, meta, file_sections)
        self.assertEqual(rules.scope, "")
        self.assertEqual([(r.start, r.end, r.heading) for r in rules.rules],
                         [(3, 3, ("Rules",)), (5, 7, ("Rules",)), (8, 8, ("Rules",)), (12, 16, ("Rules", "Build"))])
        self.assertEqual(rules.rules[1].text, "One rule\nthat wraps.\n- a nested detail")

    def test_scope_from_the_folder_or_from_paths_front_matter(self):
        lines, meta, _, file_sections = parsed("- Rule.\n")
        self.assertEqual(documents.parse_rules("src/api/CLAUDE.md", lines, meta, file_sections).scope, "src/api")
        lines, meta, _, file_sections = parsed("---\npaths:\n  - src/web/**\n---\n- Rule.\n")
        scoped = documents.parse_rules(".claude/rules/web.md", lines, meta, file_sections)
        self.assertTrue(scoped.applies_to("src/web/app.ts"))
        self.assertFalse(scoped.applies_to("src/api/app.ts"))


if __name__ == "__main__":
    unittest.main()
