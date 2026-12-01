"""PART B-2, B-3 — TF, weighted TF, DF, IDF.   Owner: Mostafa

Input: the positional index (do NOT re-read the text files).
Formulas: weighted TF = 1 + log10(tf) if tf > 0 else 0;  IDF = log10(N / DF), N = len(doc_ids) = 10.

Check values: tf(customer, d10) = 2, weighted_tf = 1.3010,
              df(customer) = 7, idf = 0.1549;  df(service) = 4, idf = 0.3979;  idf(business) = 0.5229
"""
import math

from ir.table import print_table


def log_tf(raw_tf):
    """1 + log10(raw_tf) if raw_tf > 0, else 0. VectorSpace also uses this for query terms."""
    return 1.0 + math.log10(raw_tf) if raw_tf > 0 else 0.0


class TermStats:

    def __init__(self, index, doc_ids):
        self.index = index        # term -> {docId: [positions]}, terms sorted A-Z
        self.doc_ids = doc_ids    # d1..d10

    def terms(self):
        return list(self.index)

    def tf(self, term, doc):
        """Raw count of term in doc = number of positions (0 if absent)."""
        return len(self.index.get(term, {}).get(doc, []))

    def weighted_tf(self, term, doc):
        return log_tf(self.tf(term, doc))

    def df(self, term):
        """Number of documents containing the term."""
        return len(self.index.get(term, {}))

    def idf(self, term):
        df = self.df(term)
        return math.log10(len(self.doc_ids) / df) if df else 0.0

    def print_tf(self):
        print_table("Term Frequency (TF)", ["Term"] + self.doc_ids,
                    [[t] + [self.tf(t, d) for d in self.doc_ids] for t in self.terms()])

    def print_weighted_tf(self):
        print_table("Weighted TF = 1 + log10(TF)", ["Term"] + self.doc_ids,
                    [[t] + [self.weighted_tf(t, d) for d in self.doc_ids] for t in self.terms()])

    def print_df_idf(self):
        print_table(f"DF and IDF = log10(N / DF), N = {len(self.doc_ids)}", ["Term", "DF", "IDF"],
                    [[t, self.df(t), self.idf(t)] for t in self.terms()])
