import unittest

from catalog.ratings import average_rating, rating_label


class RatingsTest(unittest.TestCase):
    def test_mean_of_the_ratings(self):
        self.assertEqual(average_rating([4, 5]), 4.5)

    def test_rounded_to_one_decimal(self):
        self.assertEqual(average_rating([4, 4, 5]), 4.3)

    def test_label_shows_the_average(self):
        self.assertEqual(rating_label([5, 4]), "4.5 / 5")
