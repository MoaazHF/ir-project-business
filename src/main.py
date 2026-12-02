import io
import os
import re
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile

import positional_index
from query_processor import QueryProcessor
from term_stats import TermStats
from vector_space import VectorSpace

OUTPUT_FILE = "output/positional_index.txt"


def resolve(source):
    # local folder as-is; a .zip URL or GitHub folder URL is downloaded to a temp folder
    if not source.startswith(("http://", "https://")):
        return source
    # ponytail: branch names with "/" not supported in GitHub tree URLs
    github = re.fullmatch(r"https://github\.com/([^/]+)/([^/]+)/tree/([^/]+)/?(.*)", source)
    if github:
        owner, repo, branch, sub = github.groups()
        source = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}"
    tmp = tempfile.mkdtemp(prefix="ir-data-")
    with urllib.request.urlopen(source) as r:
        zipfile.ZipFile(io.BytesIO(r.read())).extractall(tmp)
    if github:
        return os.path.join(tmp, os.listdir(tmp)[0], urllib.parse.unquote(sub))
    return next(root for root, _, files in sorted(os.walk(tmp)) if any(f.endswith(".txt") for f in files))


def load(folder):
    # index (Spark) -> TF/IDF -> TF-IDF vectors -> query processor
    folder = resolve(folder)
    index = positional_index.build(folder)
    positional_index.write(index, OUTPUT_FILE)
    stats = TermStats(index, positional_index.doc_ids(folder))
    vs = VectorSpace(stats)
    return index, stats, vs, QueryProcessor(index, vs)


def print_tables(index, stats, vs):
    positional_index.show(index)
    stats.print_tf()
    stats.print_weighted_tf()
    stats.print_df_idf()
    vs.print_tf_idf()
    vs.print_lengths()
    vs.print_normalized()


def run_query(qp, query):
    # "x", "x y", "x AND y" or "x AND NOT y"; check AND NOT first
    if m := re.fullmatch(r"(.+?)\s+AND\s+NOT\s+(.+)", query, re.IGNORECASE):
        qp.run_and_not(m[1], m[2])
    elif m := re.fullmatch(r"(.+?)\s+AND\s+(.+)", query, re.IGNORECASE):
        qp.run_and(m[1], m[2])
    else:
        qp.run_phrase(query)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "data/4. Business"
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
