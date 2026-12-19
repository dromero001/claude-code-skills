"""Front matter, heading sections with line ranges, and chunking."""
import textwrap
import unittest

import helpers  # noqa: F401
from project_knowledge import markdown


def lines(text):
    return textwrap.dedent(text).split("\n")


class FrontMatter(unittest.TestCase):
    def test_keys_values_and_lists(self):
        meta, first = markdown.split_front_matter(lines("""\
            ---
            status: accepted
            date: 2026-01-02
            paths:
              - src/api/**
              - "src/web/**"
            ---
            # Title"""))
        self.assertEqual(meta, {"status": "accepted", "date": "2026-01-02", "paths": ["src/api/**", "src/web/**"]})
        self.assertEqual(first, 7)

    def test_a_document_without_front_matter(self):
        self.assertEqual(markdown.split_front_matter(lines("# Title\n---\n")), ({}, 0))


class Sections(unittest.TestCase):
    DOC = """\
        Intro line.

        # Title

        ## First
        text
        ```bash
        # not a heading
        ```

        Second
        ------
        more

        ### Deep
        deep text
        """

    def test_headings_paths_and_line_ranges(self):
        found = markdown.sections(lines(self.DOC))
        self.assertEqual([(s.level, s.title, s.start, s.end) for s in found],
                         [(0, "", 1, 2), (1, "Title", 3, 4), (2, "First", 5, 10), (2, "Second", 11, 14),
                          (3, "Deep", 15, 17)])
        self.assertEqual(found[-1].path, ("Title", "Second", "Deep"))
        self.assertEqual(found[1].subtree_end, 17)
        self.assertEqual(found[2].subtree_end, 10)

    def test_a_horizontal_rule_after_a_list_is_not_a_heading(self):
        found = markdown.sections(lines("# T\n\n- item\n---\n"))
        self.assertEqual([s.title for s in found], ["T"])


class Chunks(unittest.TestCase):
    def test_one_chunk_per_section_with_content_and_exact_lines(self):
        doc = lines("# Title\n\n## Empty\n\n## Full\nbody\n\n")
        found = markdown.chunks("a.md", "design", doc, markdown.sections(doc))
        self.assertEqual([(c.heading, c.start, c.end) for c in found], [(("Title", "Full"), 5, 6)])

    def test_long_sections_split_at_blank_lines(self):
        body = "\n\n".join(f"paragraph {n}\nsecond line" for n in range(30))
        doc = lines("# Long\n" + body)
        found = markdown.chunks("a.md", "design", doc, markdown.sections(doc))
        self.assertGreater(len(found), 1)
        self.assertTrue(all(c.end - c.start < markdown.MAX_CHUNK_LINES for c in found))
        self.assertEqual(found[0].start, 1)
        self.assertEqual(found[-1].end, len(doc))
        for before, after in zip(found, found[1:]):
            self.assertGreater(after.start, before.end)


if __name__ == "__main__":
    unittest.main()
