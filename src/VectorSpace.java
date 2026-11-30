package com.team.ir;

import java.util.Collection;
import java.util.List;
import java.util.Map;

/**
 * PART B-4, B-5, similarity of B-7 / B-10 — TF-IDF, lengths, normalization, cosine ranking.   Owner: Marwan
 *
 * TF-IDF = weightedTf * idf;  length(doc) = sqrt(sum of TF-IDF^2);  normalized = TF-IDF / length.
 * Query: weight each query term with TermStats.logTf(count in query) * idf, then normalize.
 * Similarity = sum over query terms of (normalized query weight * normalized doc weight).
 *
 * Check values: length(d1) = 0.4270, length(d2) = 0.7222
 *   "customer service" query length = 0.427026 -> d1 1.0000, d2 0.6147, d5 0.4159, d10 0.2875
 *   "sales growth" -> d5 0.4847 > d3 0.4395 > d8 0.3240 > d7 0.3067
 */
public class VectorSpace {

    private final TermStats stats;

    public VectorSpace(TermStats stats) {
        this.stats = stats;
    }

    public double tfIdf(String term, String doc) {
        // TODO(Marwan)
        throw new UnsupportedOperationException("TODO");
    }

    public double length(String doc) {
        // TODO(Marwan)
        throw new UnsupportedOperationException("TODO");
    }

    public double normalized(String term, String doc) {
        // TODO(Marwan)
        throw new UnsupportedOperationException("TODO");
    }

    /** term -> normalized query weight. queryTerms may repeat a word (count it as query TF). */
    public Map<String, Double> queryVector(List<String> queryTerms) {
        // TODO(Marwan)
        throw new UnsupportedOperationException("TODO");
    }

    /** Matching docs with their similarity, sorted highest first. Hazem calls this. */
    public List<Map.Entry<String, Double>> rank(List<String> queryTerms, Collection<String> docs) {
        // TODO(Marwan)
        throw new UnsupportedOperationException("TODO");
    }

    /** Table: rows = terms, columns = d1..d10. */
    public void printTfIdf() {
        // TODO(Marwan)
    }

    /** Table: doc | vector length. */
    public void printLengths() {
        // TODO(Marwan)
    }

    public void printNormalized() {
        // TODO(Marwan)
    }

    /** Query length, then table: term | weighted TF | TF-IDF | normalized weight. */
    public void printQueryVector(List<String> queryTerms) {
        // TODO(Marwan)
    }

    /** Table: doc | similarity, then line "Ranking: d1 > d2 > ...". */
    public void printRanking(List<String> queryTerms, Collection<String> docs) {
        // TODO(Marwan)
    }
}
