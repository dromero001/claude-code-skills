import unittest

from slugify import slugify


class SlugifyTest(unittest.TestCase):
    def test_accents_and_punctuation(self):
        self.assertEqual(slugify("Crème Brûlée, 2 ways!"), "creme-brulee-2-ways")

    def test_empty_and_symbol_only_titles_give_an_empty_slug(self):
        self.assertEqual(slugify(""), "")
        self.assertEqual(slugify("!!! ???"), "")

    def test_runs_of_separators_collapse(self):
        self.assertEqual(slugify("a  --  b"), "a-b")
