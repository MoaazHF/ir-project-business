package com.team.ir;

import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;


public class VectorSpace {

    private final TermStats stats;

    public VectorSpace(TermStats stats) {
        this.stats = stats;
    }

    public double tfIdf(String term, String doc) {
        double wTf = stats.weightedTf(term, doc);
        double idfValue = stats.idf(term);
        double result = wTf * idfValue;
        return result;
    }

    public double length(String doc) {
        double sumOfSquares = 0.0;
        List<String> terms = stats.terms();

        for (int i = 0; i < terms.size(); i++) {
            String term = terms.get(i);
            double weight = tfIdf(term, doc);
            double squared = weight * weight;
            sumOfSquares = sumOfSquares + squared;
        }

        double docLength = Math.sqrt(sumOfSquares);
        return docLength;
    }

    public double normalized(String term, String doc) {
        double docLength = length(doc);

        if (docLength == 0.0) {
            return 0.0;
        }

        double weight = tfIdf(term, doc);
        double normValue = weight / docLength;
        return normValue;
    }

    
    public Map<String, Double> queryVector(List<String> queryTerms) {
        // Step 1: Count how many times each word appears in the query
        List<String> uniqueWords = new ArrayList<>();
        List<Integer> rawCounts = new ArrayList<>();

        for (int i = 0; i < queryTerms.size(); i++) {
            String word = queryTerms.get(i);
            int position = uniqueWords.indexOf(word);

            if (position == -1) {
                uniqueWords.add(word);
                rawCounts.add(1);
            } else {
                int oldCount = rawCounts.get(position);
                rawCounts.set(position, oldCount + 1);
            }
        }

        
        List<Double> tfIdfList = new ArrayList<>();
        double sumOfSquares = 0.0;

        for (int i = 0; i < uniqueWords.size(); i++) {
            String word = uniqueWords.get(i);
            int rawTf = rawCounts.get(i);

            double weightedTf = TermStats.logTf(rawTf);
            double idfValue = stats.idf(word);
            double tfIdfValue = weightedTf * idfValue;

            tfIdfList.add(tfIdfValue);
            sumOfSquares = sumOfSquares + (tfIdfValue * tfIdfValue);
        }

        
        double queryLength = Math.sqrt(sumOfSquares);
        Map<String, Double> normalizedQuery = new LinkedHashMap<>();

        for (int i = 0; i < uniqueWords.size(); i++) {
            String word = uniqueWords.get(i);
            double tfIdfValue = tfIdfList.get(i);
            double normValue = 0.0;

            if (queryLength > 0.0) {
                normValue = tfIdfValue / queryLength;
            }

            normalizedQuery.put(word, normValue);
        }

        return normalizedQuery;
    }

    
    public List<Map.Entry<String, Double>> rank(List<String> queryTerms, Collection<String> docs) {
        Map<String, Double> normQuery = queryVector(queryTerms);

        List<String> docList = new ArrayList<>();
        List<Double> scoreList = new ArrayList<>();

        
        for (String doc : docs) {
            double similarity = 0.0;

            for (String term : normQuery.keySet()) {
                double qWeight = normQuery.get(term);
                double dWeight = normalized(term, doc);
                double product = qWeight * dWeight;
                similarity = similarity + product;
            }

            docList.add(doc);
            scoreList.add(similarity);
        }

        
        for (int i = 0; i < scoreList.size() - 1; i++) {
            for (int j = 0; j < scoreList.size() - 1 - i; j++) {
                double currentScore = scoreList.get(j);
                double nextScore = scoreList.get(j + 1);

                if (currentScore < nextScore) {
                    // Swap scores
                    scoreList.set(j, nextScore);
                    scoreList.set(j + 1, currentScore);

                    // Swap matching doc IDs
                    String currentDoc = docList.get(j);
                    String nextDoc = docList.get(j + 1);
                    docList.set(j, nextDoc);
                    docList.set(j + 1, currentDoc);
                }
            }
        }

        
        Map<String, Double> rankedMap = new LinkedHashMap<>();
        for (int i = 0; i < docList.size(); i++) {
            rankedMap.put(docList.get(i), scoreList.get(i));
        }

        return new ArrayList<>(rankedMap.entrySet());
    }

    
    public void printTfIdf() {
        List<String> terms = stats.terms();
        List<String> docs = stats.docs();

        System.out.print("Term\t");
        for (int i = 0; i < docs.size(); i++) {
            System.out.print(docs.get(i) + "\t");
        }
        System.out.println();

        for (int i = 0; i < terms.size(); i++) {
            String term = terms.get(i);
            System.out.print(term + "\t");

            for (int j = 0; j < docs.size(); j++) {
                String doc = docs.get(j);
                double value = tfIdf(term, doc);
                System.out.print(String.format("%.4f", value) + "\t");
            }
            System.out.println();
        }
        System.out.println();
    }

    
    public void printLengths() {
        List<String> docs = stats.docs();

        System.out.println("Doc\tVector Length");
        for (int i = 0; i < docs.size(); i++) {
            String doc = docs.get(i);
            double docLength = length(doc);
            System.out.println(doc + "\t" + String.format("%.4f", docLength));
        }
        System.out.println();
    }

    public void printNormalized() {
        List<String> terms = stats.terms();
        List<String> docs = stats.docs();

        System.out.print("Term\t");
        for (int i = 0; i < docs.size(); i++) {
            System.out.print(docs.get(i) + "\t");
        }
        System.out.println();

        for (int i = 0; i < terms.size(); i++) {
            String term = terms.get(i);
            System.out.print(term + "\t");

            for (int j = 0; j < docs.size(); j++) {
                String doc = docs.get(j);
                double value = normalized(term, doc);
                System.out.print(String.format("%.4f", value) + "\t");
            }
            System.out.println();
        }
        System.out.println();
    }

    
    public void printQueryVector(List<String> queryTerms) {
        List<String> uniqueWords = new ArrayList<>();
        List<Integer> rawCounts = new ArrayList<>();

        for (int i = 0; i < queryTerms.size(); i++) {
            String word = queryTerms.get(i);
            int position = uniqueWords.indexOf(word);

            if (position == -1) {
                uniqueWords.add(word);
                rawCounts.add(1);
            } else {
                rawCounts.set(position, rawCounts.get(position) + 1);
            }
        }

        List<Double> wTfList = new ArrayList<>();
        List<Double> tfIdfList = new ArrayList<>();
        double sumOfSquares = 0.0;

        for (int i = 0; i < uniqueWords.size(); i++) {
            String word = uniqueWords.get(i);
            int rawTf = rawCounts.get(i);

            double wTf = TermStats.logTf(rawTf);
            double tfIdfValue = wTf * stats.idf(word);

            wTfList.add(wTf);
            tfIdfList.add(tfIdfValue);
            sumOfSquares = sumOfSquares + (tfIdfValue * tfIdfValue);
        }

        double queryLength = Math.sqrt(sumOfSquares);
        System.out.println("Query Length: " + String.format("%.6f", queryLength));
        System.out.println("Term\tWeighted TF\tTF-IDF\tNormalized");

        for (int i = 0; i < uniqueWords.size(); i++) {
            String word = uniqueWords.get(i);
            double wTf = wTfList.get(i);
            double tfIdfValue = tfIdfList.get(i);
            double normValue = 0.0;

            if (queryLength > 0.0) {
                normValue = tfIdfValue / queryLength;
            }

            System.out.println(word + "\t"
                    + String.format("%.4f", wTf) + "\t"
                    + String.format("%.4f", tfIdfValue) + "\t"
                    + String.format("%.4f", normValue));
        }
        System.out.println();
    }

    
    public void printRanking(List<String> queryTerms, Collection<String> docs) {
        List<Map.Entry<String, Double>> ranked = rank(queryTerms, docs);

        System.out.println("Doc\tSimilarity");
        for (int i = 0; i < ranked.size(); i++) {
            Map.Entry<String, Double> entry = ranked.get(i);
            System.out.println(entry.getKey() + "\t" + String.format("%.4f", entry.getValue()));
        }

        System.out.print("Ranking: ");
        for (int i = 0; i < ranked.size(); i++) {
            System.out.print(ranked.get(i).getKey());
            if (i < ranked.size() - 1) {
                System.out.print(" > ");
            }
        }
        System.out.println();
        System.out.println();
    }
}
