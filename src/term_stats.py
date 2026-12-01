import math

from table import print_table


def log_tf(tf):
    # also used for the query terms in vector_space.py
    return 1 + math.log10(tf) if tf > 0 else 0.0


class TermStats:

    def __init__(self, index, doc_ids):
        self.index = index
        self.doc_ids = doc_ids

    def terms(self):
        return list(self.index)

    def tf(self, term, doc):
        return len(self.index.get(term, {}).get(doc, []))

    def weighted_tf(self, term, doc):
        return log_tf(self.tf(term, doc))

    def df(self, term):
        return len(self.index.get(term, {}))

    def idf(self, term):
        df = self.df(term)
        return math.log10(len(self.doc_ids) / df) if df else 0.0

    def print_tf(self):
        rows = [[t] + [self.tf(t, d) for d in self.doc_ids] for t in self.terms()]
        print_table("Term Frequency (TF)", ["Term"] + self.doc_ids, rows)

    def print_weighted_tf(self):
        rows = [[t] + [self.weighted_tf(t, d) for d in self.doc_ids] for t in self.terms()]
        print_table("Weighted TF = 1 + log10(TF)", ["Term"] + self.doc_ids, rows)

    def print_df_idf(self):
        rows = [[t, self.df(t), self.idf(t)] for t in self.terms()]
        print_table(f"DF and IDF = log10(N / DF), N = {len(self.doc_ids)}", ["Term", "DF", "IDF"], rows)
