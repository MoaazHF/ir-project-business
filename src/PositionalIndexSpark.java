package com.team.ir;

import org.apache.spark.SparkConf;
import org.apache.spark.api.java.JavaPairRDD;
import org.apache.spark.api.java.JavaSparkContext;
import scala.Tuple2;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class PositionalIndexSpark {

    static final String DATA_DIR = "data";
    static final String OUTPUT_FILE = "output/positional_index.txt";

    /** Usage: PositionalIndexSpark [dataFolder]  — builds the index and writes OUTPUT_FILE. */
    public static void main(String[] args) throws Exception {
        Map<String, Map<String, List<Integer>>> index = build(args.length > 0 ? args[0] : DATA_DIR);
        IndexLoader.print(index);
        IndexLoader.write(index, OUTPUT_FILE);
        System.out.println("Written: " + OUTPUT_FILE + " (" + index.size() + " terms)");
    }

    /** Reads every .txt file in dataDir with Spark and returns term (A-Z) -> docId -> positions. */
    public static Map<String, Map<String, List<Integer>>> build(String dataDir) {
        //All Cpu Cores ):
        SparkConf conf = new SparkConf().setAppName("PositionalIndex").setMaster("local[*]");

        try (JavaSparkContext sc = new JavaSparkContext(conf)) {

            // READ: one record per .txt file -> (path, whole text)
            JavaPairRDD<String, String> files = sc.wholeTextFiles(dataDir + "/*.txt");

            // MAP: (path, text) -> (term, (docId, position)) for every word
            JavaPairRDD<String, Tuple2<String, Integer>> termPositions = files.flatMapToPair(file -> {
                String path = file._1();
                String content = file._2();

                String fileName = path.substring(path.lastIndexOf('/') + 1);
                String docId = fileName.replace(".txt", "");

                String[] words = content.toLowerCase().trim().split("\\s+");

                List<Tuple2<String, Tuple2<String, Integer>>> out = new ArrayList<>();
                for (int i = 0; i < words.length; i++) {
                    if (words[i].isEmpty()) continue;
                    out.add(new Tuple2<>(words[i], new Tuple2<>(docId, i + 1)));
                }
                return out.iterator();
            });

            // REDUCE: group all (docId, position) pairs of the same term
            List<Tuple2<String, Iterable<Tuple2<String, Integer>>>> grouped =
                    termPositions.groupByKey().collect();

            // BUILD sorted index: term (A-Z) -> docId (d1..d10) -> positions
            Map<String, Map<String, List<Integer>>> index = new TreeMap<>();
            for (Tuple2<String, Iterable<Tuple2<String, Integer>>> entry : grouped) {
                String term = entry._1();
                Map<String, List<Integer>> postings = new TreeMap<>(IndexLoader.DOC_ORDER);

                for (Tuple2<String, Integer> docPos : entry._2()) {
                    postings.computeIfAbsent(docPos._1(), k -> new ArrayList<>()).add(docPos._2());
                }
                for (List<Integer> positions : postings.values()) {
                    Collections.sort(positions);          // Spark does not keep order
                }
                index.put(term, postings);
            }
            return index;
        }
    }
}
