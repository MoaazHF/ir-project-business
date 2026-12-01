from positional_index import doc_key


def terms(phrase):
    return phrase.lower().split()


class QueryProcessor:

    def __init__(self, index, vector_space):
        self.index = index
        self.vector_space = vector_space

    def phrase(self, phrase):
        """Returns {doc: positions where the phrase starts}."""
        words = terms(phrase)
        if not words or any(w not in self.index for w in words):
            return {}
        result = {}
        for doc, positions in self.index[words[0]].items():
            starts = []
            for p in positions:
                # word number k of the phrase must be at position p + k
                if all(p + k in self.index[w].get(doc, []) for k, w in enumerate(words[1:], start=1)):
                    starts.append(p)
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
        kind = "Term" if n == 1 else "Phrase"
        print(f'\n### {kind} query: "{phrase}"')
        matches = self.phrase(phrase)
        for doc, starts in matches.items():
            if n == 1:
                found = [f"position {p}" for p in starts]
            else:
                found = [f"position {p} (tokens {p}-{p + n - 1})" for p in starts]
            print(f"{doc}: " + ", ".join(found))
        print()
        self._rank(terms(phrase), list(matches))

    def _boolean(self, p1, p2, op):
        print(f'\n### Boolean query: "{p1}" {op} "{p2}"')
        a = set(self.phrase(p1))
        b = set(self.phrase(p2))
        result = a & b if op == "AND" else a - b
        result = sorted(result, key=doc_key)
        print(f'A = {sorted(a, key=doc_key)}  ("{p1}")')
        print(f'B = {sorted(b, key=doc_key)}  ("{p2}")')
        print(f"A {op} B = {result}\n")
        return result

    def run_and(self, p1, p2):
        self._rank(terms(p1) + terms(p2), self._boolean(p1, p2, "AND"))

    def run_and_not(self, p1, p2):
        self._rank(terms(p1), self._boolean(p1, p2, "AND NOT"))
