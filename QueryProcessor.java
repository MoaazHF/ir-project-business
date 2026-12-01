package com.team.ir;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;

public class QueryProcessor {

    private final Map<String, Map<String, List<Integer>>> index;
    private final VectorSpace vectorSpace;

    public QueryProcessor(Map<String, Map<String, List<Integer>>> index, VectorSpace vectorSpace) {
        this.index = index;
        this.vectorSpace = vectorSpace;
    }

    public static List<String> terms(String phrase) {
        return List.of(phrase.toLowerCase().trim().split("\\s+"));
    }

    public Map<String, List<Integer>> phrase(String phrase) {
        List<String> words = terms(phrase);
        Map<String, List<Integer>> result = new TreeMap<>(IndexLoader.DOC_ORDER);

        if (!index.containsKey(words.get(0))) {
            return result;
        }

        for (String doc : index.get(words.get(0)).keySet()) {
            boolean allWordsInDoc = true;
            for (String word : words) {
                if (!index.containsKey(word) || !index.get(word).containsKey(doc)) {
                    allWordsInDoc = false;
                }
            }
            if (!allWordsInDoc) {
                continue;
            }

            List<Integer> starts = new ArrayList<>();
            for (int p : index.get(words.get(0)).get(doc)) {
                boolean match = true;
                for (int k = 1; k < words.size(); k++) {
                    List<Integer> positions = index.get(words.get(k)).get(doc);
                    if (!positions.contains(p + k)) {
                        match = false;
                    }
                }
                if (match) {
                    starts.add(p);
                }
            }

            if (!starts.isEmpty()) {
                result.put(doc, starts);
            }
        }
        return result;
    }

    public static Set<String> and(Set<String> a, Set<String> b) {
        Set<String> result = new TreeSet<>(IndexLoader.DOC_ORDER);
        for (String doc : a) {
            if (b.contains(doc)) {
                result.add(doc);
            }
        }
        return result;
    }

    public static Set<String> andNot(Set<String> a, Set<String> b) {
        Set<String> result = new TreeSet<>(IndexLoader.DOC_ORDER);
        for (String doc : a) {
            if (!b.contains(doc)) {
                result.add(doc);
            }
        }
        return result;
    }

    public void runPhrase(String phrase) {
        System.out.println();
        System.out.println("Phrase query: \"" + phrase + "\"");

        Map<String, List<Integer>> matches = phrase(phrase);
        if (matches.isEmpty()) {
            System.out.println("No matching documents");
            return;
        }

        int length = terms(phrase).size();
        for (String doc : matches.keySet()) {
            System.out.print(doc + ": ");
            for (int start : matches.get(doc)) {
                System.out.print("position " + start + " (tokens " + start + "-" + (start + length - 1) + ")  ");
            }
            System.out.println();
        }

        System.out.println();
        vectorSpace.printQueryVector(terms(phrase));
        vectorSpace.printRanking(terms(phrase), matches.keySet());
    }

    public void runAnd(String p1, String p2) {
        System.out.println();
        System.out.println("Boolean query: \"" + p1 + "\" AND \"" + p2 + "\"");

        Set<String> a = phrase(p1).keySet();
        Set<String> b = phrase(p2).keySet();
        Set<String> result = and(a, b);

        System.out.println("A = " + a);
        System.out.println("B = " + b);
        System.out.println("Result = " + result);

        if (result.isEmpty()) {
            return;
        }

        List<String> queryTerms = new ArrayList<>(terms(p1));
        queryTerms.addAll(terms(p2));

        System.out.println();
        vectorSpace.printQueryVector(queryTerms);
        vectorSpace.printRanking(queryTerms, result);
    }

    public void runAndNot(String p1, String p2) {
        System.out.println();
        System.out.println("Boolean query: \"" + p1 + "\" AND NOT \"" + p2 + "\"");

        Set<String> a = phrase(p1).keySet();
        Set<String> b = phrase(p2).keySet();
        Set<String> result = andNot(a, b);

        System.out.println("A = " + a);
        System.out.println("B = " + b);
        System.out.println("Result = " + result);

        if (result.isEmpty()) {
            return;
        }

        List<String> queryTerms = terms(p1);

        System.out.println();
        vectorSpace.printQueryVector(queryTerms);
        vectorSpace.printRanking(queryTerms, result);
    }

    public void explainDocs(String p1, String p2, List<String> docs) {
        Map<String, List<Integer>> a = phrase(p1);
        Map<String, List<Integer>> b = phrase(p2);

        System.out.println();
        System.out.println("Doc | " + p1 + " | " + p2 + " | AND | AND NOT");
        for (String doc : docs) {
            boolean inA = a.containsKey(doc);
            boolean inB = b.containsKey(doc);
            System.out.println(doc + " | " + (inA ? "yes " + a.get(doc) : "no")
                    + " | " + (inB ? "yes " + b.get(doc) : "no")
                    + " | " + ((inA && inB) ? "YES" : "no")
                    + " | " + ((inA && !inB) ? "YES" : "no"));
        }
    }
}
