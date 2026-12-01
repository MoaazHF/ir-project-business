import os
import re
import sys

from pyspark.sql import SparkSession


def doc_key(doc_id):
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", doc_id)]


def doc_ids(folder):
    names = [f[:-4] for f in os.listdir(folder) if f.endswith(".txt")]
    return sorted(names, key=doc_key)


def _tokens(file):
    path, text = file
    doc_id = os.path.basename(path)[:-4]
    return [(word, (doc_id, pos)) for pos, word in enumerate(text.lower().split(), start=1)]


def _postings(pairs):
    postings = {}
    for doc_id, pos in pairs:
        postings.setdefault(doc_id, []).append(pos)
    # Spark gives the pairs back in no particular order
    return {d: sorted(postings[d]) for d in sorted(postings, key=doc_key)}


def build(folder):
    # Spark workers must run the same Python and be able to import this file
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    src_dir = os.path.dirname(os.path.abspath(__file__))
    old_path = os.environ.get("PYTHONPATH")
    os.environ["PYTHONPATH"] = src_dir + os.pathsep + old_path if old_path else src_dir

    spark = SparkSession.builder.appName("PositionalIndex").master("local[*]").getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    try:
        files = spark.sparkContext.wholeTextFiles(os.path.join(os.path.abspath(folder), "*.txt"))
        index = (files.flatMap(_tokens)    # map: (term, (doc, position)) for every word
                 .groupByKey()             # reduce: collect all pairs of one term
                 .mapValues(_postings)
                 .sortByKey()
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
