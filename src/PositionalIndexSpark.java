package com.team.ir;

import org.apache.spark.SparkConf;
import org.apache.spark.api.java.JavaPairRDD;
import org.apache.spark.api.java.JavaSparkContext;
import scala.Tuple2;

import java.util.List;
import java.util.Map;

/**
 * PART A — Spark Positional Index.                         Owner: Moaaz
 *
 * Reads data/d1.txt .. d10.txt, builds term -> docId -> positions (1-based),
 * prints it and writes output/positional_index.txt in the shared format:
 *
 *     customer	d1:1;d2:1,4;d4:4;...
 *
 * Rules: lowercase, split on whitespace, NO stop-word removal, NO stemming,
 * positions start at 1, terms sorted A-Z, docs sorted d1..d10 (numeric).
 * Check: output must equal test-data/expected_positional_index.txt.
 */
public class PositionalIndexSpark {

    static final String DATA_DIR = "data";
    static final String OUTPUT_FILE = "output/positional_index.txt";

    public static void main(String[] args) throws Exception {
        SparkConf conf = new SparkConf().setAppName("PositionalIndex").setMaster("local[*]");
        try (JavaSparkContext sc = new JavaSparkContext(conf)) {
            JavaPairRDD<String, String> files = sc.wholeTextFiles(DATA_DIR); // (path, content)

            // TODO(Moaaz): flatMapToPair -> (term, (docId, position)), docId = "d1" (strip path + ".txt"),
            //              position = i + 1. See Spark Section/PositionalIndex.java (it uses i — fix to i + 1).
            JavaPairRDD<String, Tuple2<String, Integer>> termPositions = null;

            // TODO(Moaaz): groupByKey + collect, then build a sorted index:
            //              TreeMap<term, TreeMap<docId (IndexLoader.DOC_ORDER), List<position>>>
            Map<String, Map<String, List<Integer>>> index = null;

            IndexLoader.print(index);
            IndexLoader.write(index, OUTPUT_FILE);
        }
    }
}
