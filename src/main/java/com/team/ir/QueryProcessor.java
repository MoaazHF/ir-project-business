package com.team.ir;

import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * PART B-6..B-10 — phrase queries and Boolean AND / AND NOT.   Owner: Hazem
 *
 * Phrase = exact, contiguous: word[k+1] must be at position p + 1 of word[k] at p, same doc.
 * AND = intersection of the two phrase-match doc sets.  AND NOT = first set minus second set.
 * Ranking: AND uses all 4 terms (customer, service, sales, growth); AND NOT uses only the first phrase's terms.
 *
 * Check values: "customer service" -> d1 [1], d2 [1], d5 [1, 6], d10 [1]
 *               "sales growth"     -> d3 [1], d5 [4], d7 [4], d8 [1]
 *               AND -> d5 (0.6376);  AND NOT -> d1 > d2 > d10
 */
public class QueryProcessor {

    private final Map<String, Map<String, List<Integer>>> index;
    private final VectorSpace vectorSpace;

    public QueryProcessor(Map<String, Map<String, List<Integer>>> index, VectorSpace vectorSpace) {
        this.index = index;
        this.vectorSpace = vectorSpace;
    }

    /** "customer service" -> ["customer", "service"]. */
    public static List<String> terms(String phrase) {
        return List.of(phrase.toLowerCase().trim().split("\\s+"));
    }

    /** docId -> start positions of the phrase, docs sorted with IndexLoader.DOC_ORDER. */
    public Map<String, List<Integer>> phrase(String phrase) {
        // TODO(Hazem)
        throw new UnsupportedOperationException("TODO");
    }

    public static Set<String> and(Set<String> a, Set<String> b) {
        // TODO(Hazem)
        throw new UnsupportedOperationException("TODO");
    }

    public static Set<String> andNot(Set<String> a, Set<String> b) {
        // TODO(Hazem)
        throw new UnsupportedOperationException("TODO");
    }

    /** Print matches (doc, start positions, token ranges like 1-2, 6-7), then query vector + ranking. */
    public void runPhrase(String phrase) {
        // TODO(Hazem)
    }

    /** "p1 AND p2": print matching docs, then query vector + ranking using terms of both phrases. */
    public void runAnd(String p1, String p2) {
        // TODO(Hazem)
    }

    /** "p1 AND NOT p2": print matching docs, then query vector + ranking using terms of p1 only. */
    public void runAndNot(String p1, String p2) {
        // TODO(Hazem)
    }
}
