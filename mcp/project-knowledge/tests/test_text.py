"""Tokenizer, stop words and the English/Spanish stemmer."""
import unittest

import helpers  # noqa: F401  (puts the server's folder on sys.path)
from project_knowledge.text import contains_sequence, fold, quoted_phrases, stem, terms, words


class Folding(unittest.TestCase):
    def test_accents_and_case_are_folded(self):
        self.assertEqual(fold("Decisión ÁRBOL año"), "decision arbol ano")


class Words(unittest.TestCase):
    def test_camel_case_and_snake_case_identifiers_are_split(self):
        self.assertEqual(words("ClientRepository user_account HTTPServer"),
                         ["client", "repository", "user", "account", "http", "server"])

    def test_numbers_lose_leading_zeros_so_adr_ids_meet(self):
        self.assertEqual(words("ADR-0002"), words("ADR 2"))

    def test_link_targets_and_urls_are_ignored(self):
        self.assertEqual(words("see [the outbox](https://example.com/outbox-pattern) or https://x.org/a"),
                         ["see", "the", "outbox", "or"])


class Stemming(unittest.TestCase):
    def assertSameStem(self, *forms):
        stems = {stem(fold(w)) for w in forms}
        self.assertEqual(len(stems), 1, f"{forms} -> {stems}")

    def test_english_plurals(self):
        self.assertSameStem("transfer", "transfers")
        self.assertSameStem("policy", "policies")
        self.assertSameStem("box", "boxes")
        self.assertSameStem("rule", "rules")

    def test_english_verb_and_noun_forms(self):
        self.assertSameStem("validate", "validated", "validating", "validation")
        self.assertSameStem("accept", "accepted")
        self.assertSameStem("quick", "quickly")

    def test_spanish_plurals_gender_and_derivations(self):
        self.assertSameStem("decisión", "decisiones", "decision")
        self.assertSameStem("cuenta", "cuentas")
        self.assertSameStem("factura", "facturas")
        self.assertSameStem("aceptada", "aceptado")
        self.assertSameStem("rápida", "rápidamente")

    def test_spanish_and_english_meet_where_the_root_is_shared(self):
        self.assertSameStem("transferencias", "transfers")

    def test_short_words_and_words_that_only_look_inflected_are_kept(self):
        self.assertEqual(stem("string"), "string")
        self.assertEqual(stem("need"), "need")
        self.assertEqual(stem("status"), "status")
        self.assertEqual(stem("api"), "api")


class Terms(unittest.TestCase):
    def test_stop_words_of_both_languages_are_dropped(self):
        self.assertEqual(terms("The money of the customer"), ["money", "customer"])
        self.assertEqual(terms("las facturas del pedido"), ["factur", "pedid"])

    def test_order_is_kept_for_phrase_matching(self):
        self.assertTrue(contains_sequence(terms("we publish events through the outbox"),
                                          terms("events through outbox")))
        self.assertFalse(contains_sequence(terms("outbox of events"), terms("events outbox")))

    def test_quoted_phrases_are_found(self):
        self.assertEqual(quoted_phrases('"transactional outbox" kafka “dinero exacto”'),
                         ["transactional outbox", "dinero exacto"])


if __name__ == "__main__":
    unittest.main()
