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

        if (!index.containsKey(words.get(0))) return result;

        for (String doc : index.get(words.get(0)).keySet()) {
            boolean allWordsInDoc = true;
            for (String word : words) {
                if (!index.containsKey(word) || !index.get(word).containsKey(doc)) {
                    allWordsInDoc = false;
                }
            }
            if (!allWordsInDoc) continue;

            List<Integer> starts = new ArrayList<>();
            for (int position : index.get(words.get(0)).get(doc)) {
                boolean match = true;
                for (int wordIndex = 1; wordIndex < words.size(); wordIndex++) {
                    List<Integer> positions = index.get(words.get(wordIndex)).get(doc);
                    if (!positions.contains(position + wordIndex)) match = false;
                }
                if (match) starts.add(position);
            }
            if (!starts.isEmpty()) result.put(doc, starts);
        }
        return result;
    }

    public static Set<String> and(Set<String> first, Set<String> second) {
        Set<String> result = new TreeSet<>(IndexLoader.DOC_ORDER);
        for (String doc : first) if (second.contains(doc)) result.add(doc);
        return result;
    }

    public static Set<String> andNot(Set<String> first, Set<String> second) {
        Set<String> result = new TreeSet<>(IndexLoader.DOC_ORDER);
        for (String doc : first) if (!second.contains(doc)) result.add(doc);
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
        int phraseLength = terms(phrase).size();
        for (String doc : matches.keySet()) {
            System.out.print(doc + ": ");
            for (int start : matches.get(doc)) {
                System.out.print("position " + start + " (tokens " + start + "-"
                        + (start + phraseLength - 1) + ")  ");
            }
            System.out.println();
        }
        System.out.println();
        vectorSpace.printQueryVector(terms(phrase));
        vectorSpace.printRanking(terms(phrase), matches.keySet());
    }

    public void runAnd(String firstPhrase, String secondPhrase) {
        System.out.println();
        System.out.println("Boolean query: \"" + firstPhrase + "\" AND \"" + secondPhrase + "\"");
        Set<String> firstMatches = phrase(firstPhrase).keySet();
        Set<String> secondMatches = phrase(secondPhrase).keySet();
        Set<String> result = and(firstMatches, secondMatches);
        System.out.println("A = " + firstMatches);
        System.out.println("B = " + secondMatches);
        System.out.println("Result = " + result);
        if (result.isEmpty()) return;
        List<String> queryTerms = new ArrayList<>(terms(firstPhrase));
        queryTerms.addAll(terms(secondPhrase));
        System.out.println();
        vectorSpace.printQueryVector(queryTerms);
        vectorSpace.printRanking(queryTerms, result);
    }

    public void runAndNot(String firstPhrase, String secondPhrase) {
        System.out.println();
        System.out.println("Boolean query: \"" + firstPhrase + "\" AND NOT \"" + secondPhrase + "\"");
        Set<String> firstMatches = phrase(firstPhrase).keySet();
        Set<String> secondMatches = phrase(secondPhrase).keySet();
        Set<String> result = andNot(firstMatches, secondMatches);
        System.out.println("A = " + firstMatches);
        System.out.println("B = " + secondMatches);
        System.out.println("Result = " + result);
        if (result.isEmpty()) return;
        List<String> queryTerms = terms(firstPhrase);
        System.out.println();
        vectorSpace.printQueryVector(queryTerms);
        vectorSpace.printRanking(queryTerms, result);
    }

    public void explainDocs(String firstPhrase, String secondPhrase, List<String> docs) {
        Map<String, List<Integer>> first = phrase(firstPhrase);
        Map<String, List<Integer>> second = phrase(secondPhrase);
        System.out.println();
        System.out.println("Doc | " + firstPhrase + " | " + secondPhrase + " | AND | AND NOT");
        for (String doc : docs) {
            boolean inFirst = first.containsKey(doc);
            boolean inSecond = second.containsKey(doc);
            System.out.println(doc + " | " + (inFirst ? "yes " + first.get(doc) : "no")
                    + " | " + (inSecond ? "yes " + second.get(doc) : "no")
                    + " | " + (inFirst && inSecond ? "YES" : "no")
                    + " | " + (inFirst && !inSecond ? "YES" : "no"));
        }
    }
}
