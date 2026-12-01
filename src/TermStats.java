package com.team.ir;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Locale;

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

    /** Alias of docIds(): VectorSpace calls this name. */
    public List<String> docs() { return docIds; }

    /** 1 + log10(rawTf) if rawTf > 0, else 0. Marwan also uses this for query terms. */
    public static double logTf(int rawTf) {
        return rawTf > 0 ? 1.0 + Math.log10(rawTf) : 0.0;
    }

    /** Raw count of term in doc = number of positions (0 if absent). */
    public int tf(String term, String doc) {
        Map<String, List<Integer>> postings = index.get(term);
        if (postings == null || postings.get(doc) == null) return 0;
        return postings.get(doc).size();
    }

    public double weightedTf(String term, String doc) {
        return logTf(tf(term, doc));
    }

    /** Number of documents containing the term. */
    public int df(String term) {
        Map<String, List<Integer>> postings = index.get(term);
        return postings == null ? 0 : postings.size();
    }

    public double idf(String term) {
        int documentFrequency = df(term);
        return documentFrequency == 0 ? 0.0 : Math.log10((double) docIds.size() / documentFrequency);
    }

    /** Table: rows = terms, columns = d1..d10, raw TF (zeros included). */
    public void printTf() {
        printTable(false);
    }

    /** Same table with weighted TF. */
    public void printWeightedTf() {
        printTable(true);
    }

    /** Table: term | DF | IDF. */
    public void printDfIdf() {
        System.out.println("term  DF  IDF");
        for (String term : terms()) {
            System.out.printf(Locale.US, "%s  %d  %.4f%n", term, df(term), idf(term));
        }
    }

    private void printTable(boolean weighted) {
        System.out.print("term");
        for (String doc : docIds) System.out.printf(Locale.US, "\t%s", doc);
        System.out.println();
        for (String term : terms()) {
            System.out.print(term);
            for (String doc : docIds) {
                double value = weighted ? weightedTf(term, doc) : tf(term, doc);
                System.out.printf(Locale.US, "\t%.4f", value);
            }
            System.out.println();
        }
    }
}
