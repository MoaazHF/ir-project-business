package com.team.ir;

import java.util.List;
import java.util.Map;

/**
 * PART B — runs everything and prints outputs in requirement order.   Owner: Moaaz
 *
 * Run PositionalIndexSpark first (creates output/positional_index.txt).
 * Before Part A is ready, run with argument:  test-data/expected_positional_index.txt
 */
public class Main {

    public static void main(String[] args) throws Exception {
        String indexFile = args.length > 0 ? args[0] : PositionalIndexSpark.OUTPUT_FILE;

        // B-1  positional index from Part A
        Map<String, Map<String, List<Integer>>> index = IndexLoader.load(indexFile);
        List<String> docIds = IndexLoader.docIds(PositionalIndexSpark.DATA_DIR);
        IndexLoader.print(index);

        // B-2, B-3  (Mostafa)
        TermStats stats = new TermStats(index, docIds);
        stats.printTf();
        stats.printWeightedTf();
        stats.printDfIdf();

        // B-4, B-5  (Marwan)
        VectorSpace vs = new VectorSpace(stats);
        vs.printTfIdf();
        vs.printLengths();
        vs.printNormalized();

        // B-6 .. B-10  (Hazem)
        QueryProcessor qp = new QueryProcessor(index, vs);
        qp.runPhrase("customer service");
        qp.runPhrase("sales growth");
        qp.runAnd("customer service", "sales growth");
        qp.runAndNot("customer service", "sales growth");
    }
}
