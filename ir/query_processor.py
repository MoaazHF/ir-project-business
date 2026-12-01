"""PART B-6..B-10 — term search, phrase queries and Boolean AND / AND NOT.   Owner: Hazem

Phrase = exact, contiguous: word[k+1] must be at position p + 1 of word[k] at p, same doc.
A single word is a phrase of length 1 (= term search).
AND = intersection of the two phrase-match doc sets.  AND NOT = first set minus second set.
Ranking: AND uses the terms of both phrases; AND NOT uses only the first phrase's terms.

Check values: "customer service" -> d1 [1], d2 [1], d5 [1, 6], d10 [1]
              "sales growth"     -> d3 [1], d5 [4], d7 [4], d8 [1]
              AND -> d5 (0.6376);  AND NOT -> d1 > d2 > d10
"""
from ir.positional_index import doc_key


def terms(phrase):
    """"customer service" -> ["customer", "service"]."""
    return phrase.lower().split()


class QueryProcessor:

    def __init__(self, index, vector_space):
        self.index = index
        self.vector_space = vector_space

    def phrase(self, phrase):
        """{docId: start positions of the phrase}, docs in natural order."""
        words = terms(phrase)
        if not words or any(w not in self.index for w in words):
            return {}
        result = {}
        for doc, positions in self.index[words[0]].items():
            later = [set(self.index[w].get(doc, ())) for w in words[1:]]
            starts = [p for p in positions if all(p + k in s for k, s in enumerate(later, start=1))]
            if starts:
                result[doc] = starts
        return result

    def _rank(self, query_terms, docs):
        if not docs:
            print("No matching documents\n")
            return
        self.vector_space.print_query_vector(query_terms)
        self.vector_space.print_ranking(query_terms, docs)

    def run_phrase(self, phrase):
        n = len(terms(phrase))
        print(f"\n### {'Term' if n == 1 else 'Phrase'} query: \"{phrase}\"")
        matches = self.phrase(phrase)
        for doc, starts in matches.items():
            print(f"{doc}: " + ", ".join(f"position {p}" + (f" (tokens {p}-{p + n - 1})" if n > 1 else "")
                                         for p in starts))
        print()
        self._rank(terms(phrase), list(matches))

    def _boolean(self, p1, p2, op):
        print(f"\n### Boolean query: \"{p1}\" {op} \"{p2}\"")
        a, b = set(self.phrase(p1)), set(self.phrase(p2))
        result = sorted(a & b if op == "AND" else a - b, key=doc_key)
        print(f"A = {sorted(a, key=doc_key)}  (\"{p1}\")")
        print(f"B = {sorted(b, key=doc_key)}  (\"{p2}\")")
        print(f"A {op} B = {result}\n")
        return result

    def run_and(self, p1, p2):
        self._rank(terms(p1) + terms(p2), self._boolean(p1, p2, "AND"))

    def run_and_not(self, p1, p2):
        self._rank(terms(p1), self._boolean(p1, p2, "AND NOT"))
