import unittest

from grades.model import NoScores, NonEmpty, student_from_rows
from grades.summary import Summary, summarise


class SummariseTest(unittest.TestCase):
    def test_summary(self):
        self.assertEqual(Summary("Ana", 7.3, 9, 6), summarise(student_from_rows("Ana", [6, 9, 7])))

    def test_single_score(self):
        self.assertEqual(Summary("Bea", 4.0, 4, 4), summarise(student_from_rows("Bea", [4])))

    def test_a_student_without_scores_cannot_exist(self):
        with self.assertRaises(NoScores):
            student_from_rows("Carl", [])
        with self.assertRaises(TypeError):
            NonEmpty()
