"""Okapi BM25 over pre-analysed documents.

A document is a bag of terms (see ``text.terms``) with weighted frequencies. Heading terms are folded in by the caller
with a weight, the usual single-field approximation of BM25F: a word in a heading counts as several in the body.
"""
import math


class BM25:
    def __init__(self, documents, k1=1.2, b=0.75):
        """``documents``: a list of ``Counter``s (term -> weighted frequency), one per document."""
        self.k1, self.b = k1, b
        self.tf = documents
        self.lengths = [sum(c.values()) for c in documents]
        self.avg_length = (sum(self.lengths) / len(documents)) if documents else 0.0
        self.postings = {}
        for i, counter in enumerate(documents):
            for term, f in counter.items():
                self.postings.setdefault(term, []).append((i, f))
        n = len(documents)
        # The "plus one" form keeps every idf positive, so a term present in most chunks still never subtracts.
        self.idf = {term: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for term, p in self.postings.items()}

    def scores(self, query_terms):
        """``{document index: score}`` for the documents that contain at least one query term."""
        out = {}
        for term in set(query_terms):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, f in self.postings[term]:
                norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / (self.avg_length or 1))
                out[i] = out.get(i, 0.0) + idf * f * (self.k1 + 1) / (f + norm)
        return out
