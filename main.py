"""Runs the whole IR application from the command line (CMD).   Owner: Moaaz

Usage:  python main.py [data_folder]        (default: data)
Builds the positional index of the folder with PySpark, prints all tables,
then reads queries from the user until an empty line:
    customer                                term search
    customer service                        phrase query
    customer service AND sales growth       Boolean AND
    customer service AND NOT sales growth   Boolean AND NOT
GUI version: python gui.py
"""
import re
import sys

from ir import positional_index
from ir.query_processor import QueryProcessor
from ir.term_stats import TermStats
from ir.vector_space import VectorSpace

OUTPUT_FILE = "output/positional_index.txt"


def load(folder):
    """Build everything for a dataset folder: positional index (PySpark) -> stats -> vector space -> queries."""
    index = positional_index.build(folder)
    positional_index.write(index, OUTPUT_FILE)
    stats = TermStats(index, positional_index.doc_ids(folder))
    vs = VectorSpace(stats)
    return index, stats, vs, QueryProcessor(index, vs)


def print_tables(index, stats, vs):
    positional_index.show(index)   # A + B-1  (Moaaz)
    stats.print_tf()               # B-2, B-3 (Mostafa)
    stats.print_weighted_tf()
    stats.print_df_idf()
    vs.print_tf_idf()              # B-4, B-5 (Marwan)
    vs.print_lengths()
    vs.print_normalized()


def run_query(qp, query):
    """B-6 .. B-10 (Hazem): term / phrase / p1 AND p2 / p1 AND NOT p2."""
    if m := re.fullmatch(r"(.+?)\s+AND\s+NOT\s+(.+)", query, re.IGNORECASE):
        qp.run_and_not(m[1], m[2])
    elif m := re.fullmatch(r"(.+?)\s+AND\s+(.+)", query, re.IGNORECASE):
        qp.run_and(m[1], m[2])
    else:
        qp.run_phrase(query)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "data"
    index, stats, vs, qp = load(folder)
    print_tables(index, stats, vs)
    while True:
        try:
            query = input("Query (empty line to quit): ").strip()
        except EOFError:
            break
        if not query:
            break
        run_query(qp, query)


if __name__ == "__main__":
    main()
