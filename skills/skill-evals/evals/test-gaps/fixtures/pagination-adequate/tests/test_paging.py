import unittest

from search.paging import page_count, page_of

ITEMS = list(range(1, 8))   # 7 items


class PageOfTest(unittest.TestCase):
    def test_first_page(self):
        self.assertEqual(page_of(ITEMS, 1, 3), [1, 2, 3])

    def test_middle_page(self):
        self.assertEqual(page_of(ITEMS, 2, 3), [4, 5, 6])

    def test_last_page_is_partial(self):
        self.assertEqual(page_of(ITEMS, 3, 3), [7])

    def test_a_page_past_the_end_is_empty(self):
        self.assertEqual(page_of(ITEMS, 4, 3), [])

    def test_no_items_give_an_empty_first_page(self):
        self.assertEqual(page_of([], 1, 3), [])

    def test_page_and_size_start_at_one(self):
        for page, size in [(0, 3), (1, 0), (-1, 3)]:
            with self.subTest(page=page, size=size), self.assertRaises(ValueError):
                page_of(ITEMS, page, size)

    def test_page_one_and_size_one_are_allowed(self):
        self.assertEqual(page_of(ITEMS, 1, 1), [1])


class PageCountTest(unittest.TestCase):
    def test_counts(self):
        for n, size, pages in [(0, 3, 0), (1, 3, 1), (3, 3, 1), (4, 3, 2), (7, 3, 3), (6, 3, 2)]:
            with self.subTest(n=n, size=size):
                self.assertEqual(page_count(n, size), pages)

    def test_size_starts_at_one(self):
        with self.assertRaises(ValueError):
            page_count(5, 0)
        self.assertEqual(page_count(5, 1), 5)
