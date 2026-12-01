"""PART A — PySpark positional index.   Owner: Moaaz

Reads every .txt file of a folder with Spark and builds
    term (A-Z) -> {docId (d1, d2, ..., d10): [positions]}
Rules: lowercase, split on whitespace, no stop-word removal, no stemming, positions start at 1.

File format of write(), one term per line (tab between term and postings):
    customer	d1:1;d2:1,4;d4:4;d5:1,6;d7:7;d9:6;d10:1,4
"""
import os
import re
import sys

from pyspark.sql import SparkSession


def doc_key(doc_id):
    """Natural sort key: d1, d2, ..., d10 (not d1, d10, d2). Works for any file name."""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", doc_id)]


def doc_ids(folder):
    """All document ids in the folder (file names without .txt), naturally sorted. N = len(doc_ids)."""
    return sorted((f[:-4] for f in os.listdir(folder) if f.endswith(".txt")), key=doc_key)


def _tokens(path_and_text):
    """(path, text) -> [(term, (docId, position)), ...] for every word of one document."""
    path, text = path_and_text
    doc_id = os.path.basename(path)[:-4]
    return [(word, (doc_id, pos)) for pos, word in enumerate(text.lower().split(), start=1)]


def _postings(doc_positions):
    """[(docId, position), ...] -> {docId: sorted positions}, docs in natural order."""
    postings = {}
    for doc_id, pos in doc_positions:
        postings.setdefault(doc_id, []).append(pos)
    return {d: sorted(postings[d]) for d in sorted(postings, key=doc_key)}  # Spark does not keep order


def build(folder):
    """Build the positional index of all .txt files in folder with PySpark."""
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)  # workers use the same Python as the driver
    src_dir = os.path.dirname(os.path.abspath(__file__))
    os.environ["PYTHONPATH"] = os.pathsep.join(filter(None, [src_dir, os.environ.get("PYTHONPATH")]))  # workers can import the src modules
    spark = SparkSession.builder.appName("PositionalIndex").master("local[*]").getOrCreate()  # all CPU cores
    spark.sparkContext.setLogLevel("ERROR")
    try:
        files = spark.sparkContext.wholeTextFiles(os.path.join(os.path.abspath(folder), "*.txt"))  # READ
        index = (files.flatMap(_tokens)        # MAP:    (term, (docId, position)) for every word
                 .groupByKey()                 # REDUCE: all (docId, position) pairs of the same term
                 .mapValues(_postings)         # term -> {docId: positions}
                 .sortByKey()                  # terms A-Z
                 .collect())
        return dict(index)
    finally:
        spark.stop()


def show(index):
    print("=== Positional Index ===")
    for term, postings in index.items():
        print(f"{term:<14} " + "; ".join(f"{d}: {', '.join(map(str, p))}" for d, p in postings.items()))
    print()


def write(index, file):
    os.makedirs(os.path.dirname(file) or ".", exist_ok=True)
    with open(file, "w") as f:
        for term, postings in index.items():
            f.write(term + "\t" + ";".join(f"{d}:{','.join(map(str, p))}" for d, p in postings.items()) + "\n")
