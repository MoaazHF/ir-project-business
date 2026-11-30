package com.team.ir;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.stream.Collectors;

/**
 * Shared contract: reads / writes the positional index file.   Owner: Moaaz
 * Everyone else only uses load(), docIds() and DOC_ORDER.
 *
 * File format, one term per line (tab between term and postings):
 *     customer	d1:1;d2:1,4;d4:4;d5:1,6;d7:7;d9:6;d10:1,4
 */
public final class IndexLoader {

    /** Sorts doc ids numerically: d1, d2, ..., d10 (not d1, d10, d2). */
    public static final Comparator<String> DOC_ORDER =
            Comparator.comparingInt(d -> Integer.parseInt(d.substring(1)));

    private IndexLoader() {}

    /** term -> (docId -> positions). Terms sorted A-Z, docs sorted by DOC_ORDER. */
    public static Map<String, Map<String, List<Integer>>> load(String file) throws IOException {
        Map<String, Map<String, List<Integer>>> index = new TreeMap<>();
        for (String line : Files.readAllLines(Path.of(file))) {
            if (line.isBlank()) continue;
            String[] parts = line.split("\t");
            Map<String, List<Integer>> postings = new TreeMap<>(DOC_ORDER);
            for (String posting : parts[1].split(";")) {
                String[] dp = posting.split(":");
                List<Integer> positions = Arrays.stream(dp[1].split(","))
                        .map(Integer::parseInt).collect(Collectors.toList());
                postings.put(dp[0], positions);
            }
            index.put(parts[0], postings);
        }
        return index;
    }

    /** All document ids found in the data folder (d1..d10), sorted. N = docIds.size(). */
    public static List<String> docIds(String dataDir) throws IOException {
        try (var files = Files.list(Path.of(dataDir))) {
            return files.map(p -> p.getFileName().toString())
                    .filter(n -> n.endsWith(".txt"))
                    .map(n -> n.substring(0, n.length() - 4))
                    .sorted(DOC_ORDER)
                    .collect(Collectors.toList());
        }
    }

    public static void write(Map<String, Map<String, List<Integer>>> index, String file) throws IOException {
        Path out = Path.of(file);
        if (out.getParent() != null) Files.createDirectories(out.getParent());
        List<String> lines = new ArrayList<>();
        index.forEach((term, postings) -> lines.add(term + "\t" + postings.entrySet().stream()
                .map(e -> e.getKey() + ":" + e.getValue().stream().map(String::valueOf).collect(Collectors.joining(",")))
                .collect(Collectors.joining(";"))));
        Files.write(out, lines);
    }

    public static void print(Map<String, Map<String, List<Integer>>> index) {
        System.out.println("=== Positional Index ===");
        index.forEach((term, postings) -> System.out.printf("%-14s %s%n", term, postings.entrySet().stream()
                .map(e -> e.getKey() + ": " + e.getValue().stream().map(String::valueOf).collect(Collectors.joining(", ")))
                .collect(Collectors.joining("; "))));
        System.out.println();
    }
}
