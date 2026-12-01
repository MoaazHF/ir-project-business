"""PART B-4, B-5, similarity of B-7 / B-10 — TF-IDF, lengths, normalization, cosine ranking.   Owner: Marwan

TF-IDF = weighted_tf * idf;  length(doc) = sqrt(sum of TF-IDF^2);  normalized = TF-IDF / length.
Query: weight each query term with log_tf(count in query) * idf, then normalize.
Similarity = sum over query terms of (normalized query weight * normalized doc weight).

Check values: length(d1) = 0.4270, length(d2) = 0.7222
  "customer service" query length = 0.427026 -> d1 1.0000, d2 0.6147, d5 0.4159, d10 0.2875
  "sales growth" -> d5 0.4847 > d3 0.4395 > d8 0.3240 > d7 0.3067
"""
import math
from collections import Counter

from ir.table import print_table
from ir.term_stats import log_tf


class VectorSpace:

    def __init__(self, stats):
        self.stats = stats  # TermStats
        self.lengths = {d: math.sqrt(sum(self.tf_idf(t, d) ** 2 for t in stats.terms())) for d in stats.doc_ids}

    def tf_idf(self, term, doc):
        return self.stats.weighted_tf(term, doc) * self.stats.idf(term)

    def length(self, doc):
        return self.lengths[doc]

    def normalized(self, term, doc):
        return self.tf_idf(term, doc) / self.lengths[doc] if self.lengths[doc] else 0.0

    def _query_weights(self, query_terms):
        """[(term, weighted TF, TF-IDF), ...] in query order, repeated words counted as query TF."""
        return [(t, log_tf(n), log_tf(n) * self.stats.idf(t)) for t, n in Counter(query_terms).items()]

    def query_length(self, query_terms):
        return math.sqrt(sum(w ** 2 for _, _, w in self._query_weights(query_terms)))

    def query_vector(self, query_terms):
        """term -> normalized query weight."""
        length = self.query_length(query_terms)
        return {t: (w / length if length else 0.0) for t, _, w in self._query_weights(query_terms)}

    def rank(self, query_terms, docs):
        """[(doc, similarity), ...] for the matching docs, highest first."""
        q = self.query_vector(query_terms)
        scores = [(d, sum(w * self.normalized(t, d) for t, w in q.items())) for d in docs]
        return sorted(scores, key=lambda s: -s[1])  # stable: ties keep document order

    def print_tf_idf(self):
        print_table("TF-IDF = weighted TF x IDF", ["Term"] + self.stats.doc_ids,
                    [[t] + [self.tf_idf(t, d) for d in self.stats.doc_ids] for t in self.stats.terms()])

    def print_lengths(self):
        print_table("Document Vector Lengths = sqrt(sum TF-IDF^2)", ["Doc", "Length"],
                    [[d, self.lengths[d]] for d in self.stats.doc_ids])

    def print_normalized(self):
        print_table("Normalized TF-IDF = TF-IDF / length", ["Term"] + self.stats.doc_ids,
                    [[t] + [self.normalized(t, d) for d in self.stats.doc_ids] for t in self.stats.terms()])

    def print_query_vector(self, query_terms):
        length = self.query_length(query_terms)
        print(f"Query vector length = {length:.6f}")
        print_table("Query Vector", ["Term", "Weighted TF", "TF-IDF", "Normalized"],
                    [[t, wtf, w, w / length if length else 0.0] for t, wtf, w in self._query_weights(query_terms)])

    def print_ranking(self, query_terms, docs):
        ranked = self.rank(query_terms, docs)
        print_table("Similarity Scores (cosine)", ["Doc", "Similarity"], ranked)
        print("Ranking: " + " > ".join(d for d, _ in ranked) + "\n")
