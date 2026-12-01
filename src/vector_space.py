import math
from collections import Counter

from table import print_table
from term_stats import log_tf


class VectorSpace:

    def __init__(self, stats):
        self.stats = stats
        self.lengths = {}
        for d in stats.doc_ids:
            self.lengths[d] = math.sqrt(sum(self.tf_idf(t, d) ** 2 for t in stats.terms()))

    def tf_idf(self, term, doc):
        return self.stats.weighted_tf(term, doc) * self.stats.idf(term)

    def normalized(self, term, doc):
        length = self.lengths[doc]
        return self.tf_idf(term, doc) / length if length else 0.0

    def query_weights(self, query_terms):
        """Returns (term, weighted tf, tf-idf) for each distinct query word."""
        rows = []
        for term, count in Counter(query_terms).items():
            wtf = log_tf(count)
            rows.append((term, wtf, wtf * self.stats.idf(term)))
        return rows

    def query_length(self, query_terms):
        return math.sqrt(sum(w ** 2 for _, _, w in self.query_weights(query_terms)))

    def query_vector(self, query_terms):
        """Returns {term: normalized query weight}."""
        length = self.query_length(query_terms)
        return {t: (w / length if length else 0.0) for t, _, w in self.query_weights(query_terms)}

    def rank(self, query_terms, docs):
        q = self.query_vector(query_terms)
        scores = [(d, sum(w * self.normalized(t, d) for t, w in q.items())) for d in docs]
        return sorted(scores, key=lambda s: -s[1])  # ties keep document order

    def print_tf_idf(self):
        rows = [[t] + [self.tf_idf(t, d) for d in self.stats.doc_ids] for t in self.stats.terms()]
        print_table("TF-IDF = weighted TF x IDF", ["Term"] + self.stats.doc_ids, rows)

    def print_lengths(self):
        rows = [[d, self.lengths[d]] for d in self.stats.doc_ids]
        print_table("Document Vector Lengths = sqrt(sum TF-IDF^2)", ["Doc", "Length"], rows)

    def print_normalized(self):
        rows = [[t] + [self.normalized(t, d) for d in self.stats.doc_ids] for t in self.stats.terms()]
        print_table("Normalized TF-IDF = TF-IDF / length", ["Term"] + self.stats.doc_ids, rows)

    def print_query_vector(self, query_terms):
        length = self.query_length(query_terms)
        print(f"Query vector length = {length:.6f}")
        rows = [[t, wtf, w, w / length if length else 0.0] for t, wtf, w in self.query_weights(query_terms)]
        print_table("Query Vector", ["Term", "Weighted TF", "TF-IDF", "Normalized"], rows)

    def print_ranking(self, query_terms, docs):
        ranked = self.rank(query_terms, docs)
        print_table("Similarity Scores (cosine)", ["Doc", "Similarity"], ranked)
        print("Ranking: " + " > ".join(d for d, _ in ranked) + "\n")
