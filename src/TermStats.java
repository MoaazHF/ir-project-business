package com.team.ir;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * PART B-2, B-3 — TF, weighted TF, DF, IDF.                 Owner: Mostafa
 *
 * Input: the positional index (do NOT re-read the text files).
 * Formulas: weighted TF = 1 + log10(tf) if tf > 0 else 0;  IDF = log10(N / DF), N = docIds.size() = 10.
 * Print every number with "%.4f".
 *
 * Check values: tf(customer, d10) = 2, weightedTf = 1.3010,
 *               df(customer) = 7, idf = 0.1549;  df(service) = 4, idf = 0.3979;  idf(business) = 0.5229
 */
public class TermStats {

    private final Map<String, Map<String, List<Integer>>> index;
    private final List<String> docIds;

    public TermStats(Map<String, Map<String, List<Integer>>> index, List<String> docIds) {
        this.index = index;
        this.docIds = docIds;
    }

    public List<String> terms() { return new ArrayList<>(index.keySet()); }   // already sorted A-Z

    public List<String> docIds() { return docIds; }

    /** 1 + log10(rawTf) if rawTf > 0, else 0. Marwan also uses this for query terms. */
    public static double logTf(int rawTf) {
        // TODO(Mostafa)
        throw new UnsupportedOperationException("TODO");
    }

    /** Raw count of term in doc = number of positions (0 if absent). */
    public int tf(String term, String doc) {
        // TODO(Mostafa)
        throw new UnsupportedOperationException("TODO");
    }

    public double weightedTf(String term, String doc) {
        // TODO(Mostafa)
        throw new UnsupportedOperationException("TODO");
    }

    /** Number of documents containing the term. */
    public int df(String term) {
        // TODO(Mostafa)
        throw new UnsupportedOperationException("TODO");
    }

    public double idf(String term) {
        // TODO(Mostafa)
        throw new UnsupportedOperationException("TODO");
    }

    /** Table: rows = terms, columns = d1..d10, raw TF (zeros included). */
    public void printTf() {
        // TODO(Mostafa)
    }

    /** Same table with weighted TF. */
    public void printWeightedTf() {
        // TODO(Mostafa)
    }

    /** Table: term | DF | IDF. */
    public void printDfIdf() {
        // TODO(Mostafa)
    }
}
