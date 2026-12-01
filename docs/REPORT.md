# IR Project Report, Business Collection (Fall 2026)

Team: Moaaz · Mostafa · Marwan · Hazem · Mohammed

This report covers the system architecture, the implementation of each module, the algorithms and
formulas used, how to run the system, and sample outputs from the business collection
(`data/d1.txt … d10.txt`). All numbers in section 5 come from a real run of `src/main.py data`.

## Requirements map

| Requirement | Where it is met |
|---|---|
| Part A: Spark positional index, positions from 1 | `src/positional_index.py`, sections 2.2 and 5.1 |
| B-1: use the Part A index | section 1 (data structure), 2.3 |
| B-2: TF for every term and document | sections 3.1, 5.2 (weighted TF in 5.3) |
| B-3: DF and IDF | sections 3.3, 5.4 |
| B-4: TF-IDF matrix | sections 3.4, 5.5 |
| B-5: document lengths, normalized TF-IDF | sections 3.5, 5.6, 5.7 |
| B-6: phrase queries `customer service`, `sales growth` | sections 3.7, 5.9, 5.10 |
| B-7: matching docs, similarity, ranking | sections 3.6, 5.9, 5.10, 5.13 |
| B-8: `customer service AND sales growth` | sections 3.8, 5.11 |
| B-9: `customer service AND NOT sales growth` | sections 3.8, 5.12 |
| B-10: Boolean results ranked by similarity | sections 5.11, 5.12, 5.13 |
| C: source code | section 7 |
| C: all tables, results, scores, rankings | section 5 |
| C: screenshots or program outputs | section 5 (program outputs), `docs/screenshots/` |
| C: positional information and phrase queries | section 6.1 |
| C: DF vs IDF, repeated terms and TF | section 6.2 |
| C: purpose of TF-IDF and normalization | section 6.3 |
| C: similarity scores and ranking | section 6.4 |
| C: AND vs AND NOT with dataset examples | section 6.5 |

## 1. System architecture

The system is a pipeline. Each stage takes the output of the previous one and keeps no other state.

```mermaid
flowchart LR
    A[Source<br/>local folder, .zip URL,<br/>GitHub folder URL] --> B[main.resolve<br/>download + unzip if URL]
    B --> C[positional_index.build<br/>PySpark job]
    C --> D[(Positional index<br/>term -> doc -> positions)]
    D --> E[output/positional_index.txt]
    D --> F[TermStats<br/>TF, weighted TF, DF, IDF]
    F --> G[VectorSpace<br/>TF-IDF, lengths, normalized,<br/>query vector, cosine]
    D --> H[QueryProcessor<br/>term, phrase, AND, AND NOT]
    G --> H
    H --> I[CMD: main.py]
    H --> J[GUI: gui.py]
```

| Layer | File | Responsibility | Owner |
|---|---|---|---|
| Input | `src/main.py` (`resolve`) | Turns a folder path or URL into a local folder of `.txt` files | Moaaz |
| Indexing (Part A) | `src/positional_index.py` | Builds the positional index with PySpark, writes it to disk | Moaaz |
| Statistics (B-2, B-3) | `src/term_stats.py` | TF, weighted TF, DF, IDF | Mostafa |
| Vector model (B-4, B-5) | `src/vector_space.py` | TF-IDF, document lengths, normalization, query vector, cosine ranking | Marwan |
| Querying (B-6 to B-10) | `src/query_processor.py` | Term, phrase, AND, AND NOT queries | Hazem |
| Presentation | `src/main.py`, `src/gui.py`, `src/table.py` | CMD loop, Tkinter GUI, aligned tables | Moaaz |

`main.load(folder)` wires the stages together and returns `(index, stats, vs, qp)`. The CMD and
the GUI both call it, so both front ends run exactly the same engine.

### Data structure

The positional index is a plain Python dict, sorted by term, then by document id, then by position:

```
{ "customer": { "d1": [1], "d2": [1, 4], "d4": [4], ... },
  "service":  { "d1": [2], "d2": [2], "d5": [2, 7], "d10": [2] },
  ... }
```

Everything after indexing (TF, DF, phrase matching) is read from this one structure. TF is the
length of a position list and DF is the number of documents under a term, so no separate count
tables are stored.

## 2. Implementation

### 2.1 Input resolution (`main.resolve`)

- A local path is used as is.
- A GitHub folder URL (`https://github.com/<owner>/<repo>/tree/<branch>/<sub>`) is rewritten to the
  codeload zip of that branch, downloaded, extracted to a temp folder, and `<sub>` inside it is used.
- Any other URL is treated as a `.zip`; the first extracted folder holding `.txt` files is used.

### 2.2 Positional index with PySpark (`positional_index.build`)

1. Start a local Spark session (`local[*]`, all cores). `PYSPARK_PYTHON` and `PYTHONPATH` are set
   so the worker processes use the same interpreter and can import the module's helper functions.
2. `wholeTextFiles(folder/*.txt)` reads every file as one `(path, text)` record.
3. `flatMap(_tokens)`: lowercase the text, split on whitespace, and emit
   `(word, (doc_id, position))` for every token, positions starting at 1.
4. `groupByKey()`: gather all `(doc_id, position)` pairs of the same word.
5. `mapValues(_postings)`: turn the pairs into `{doc_id: sorted positions}`, documents in natural
   order (`d2` before `d10`, via `doc_key`).
6. `sortByKey()` then `collect()`: bring the sorted index back to the driver as a dict.
7. `spark.stop()` in a `finally` block, so the JVM is released even on error.

`write()` saves the index as `term<TAB>doc:pos,pos;doc:pos` lines to `output/positional_index.txt`.

### 2.3 Term statistics (`TermStats`)

Thin methods over the index: `tf(term, doc)`, `weighted_tf`, `df`, `idf`. `N` is the number of
`.txt` files in the folder (`doc_ids`), sorted naturally.

### 2.4 Vector space model (`VectorSpace`)

Document lengths are computed once in the constructor. TF-IDF and normalized weights are computed
on demand from `TermStats`. Query vectors use the same weighting as documents (weighted TF times
IDF, then length normalization).

### 2.5 Query processing (`QueryProcessor`)

- Term query: a phrase of one word.
- Phrase query: positional intersection (section 3.7).
- AND / AND NOT: each side is a phrase; their document sets are intersected or subtracted.
- Every query that matches at least one document is then ranked by cosine similarity. Only the
  matching documents are ranked.

### 2.6 Front ends

- CMD (`main.py`): prints all tables, then reads queries in a loop. Syntax:
  `customer`, `customer service`, `customer service AND sales growth`,
  `customer service AND NOT sales growth`. `AND NOT` is checked before `AND`. Empty line quits.
- GUI (`gui.py`, bonus): Tkinter window with folder/URL input, Import & Build Index, a mode
  selector (Term, Phrase, AND, AND NOT), and four tabs (Positional Index, TF / DF / IDF,
  TF-IDF / Lengths, Query Results). Spark runs in a background thread so the window stays
  responsive. The GUI reuses the engine's printed output by capturing stdout.

## 3. Algorithms and formulas

Preprocessing rules: lowercase, split on whitespace, no stop-word removal, no stemming,
positions start at 1. All values are printed with 4 decimals.

### 3.1 Term frequency

$$tf_{t,d} = \text{number of positions of } t \text{ in } d$$

### 3.2 Weighted (log) term frequency

$$w_{t,d} = \begin{cases} 1 + \log_{10}(tf_{t,d}) & tf_{t,d} > 0 \\ 0 & \text{otherwise} \end{cases}$$

### 3.3 Document frequency and inverse document frequency

$$df_t = \text{number of documents containing } t, \qquad idf_t = \log_{10}\frac{N}{df_t}$$

### 3.4 TF-IDF

$$tfidf_{t,d} = w_{t,d} \times idf_t$$

### 3.5 Document length and normalization

$$|d| = \sqrt{\sum_t tfidf_{t,d}^2}, \qquad \hat{w}_{t,d} = \frac{tfidf_{t,d}}{|d|}$$

### 3.6 Query vector and cosine similarity

The query is weighted like a document: for each distinct query term, $w_{t,q} = 1 + \log_{10}(tf_{t,q})$,
$tfidf_{t,q} = w_{t,q} \times idf_t$, then normalized by $|q| = \sqrt{\sum_t tfidf_{t,q}^2}$.

$$\cos(q, d) = \sum_{t \in q} \hat{w}_{t,q} \cdot \hat{w}_{t,d}$$

Both vectors are already unit length, so the dot product is the cosine. Documents are sorted by
score, highest first; ties keep document order.

For AND, the query terms are the words of both phrases. For AND NOT, only the words of the first
phrase are used, since the excluded phrase does not describe what the user wants.

### 3.7 Phrase matching (positional intersection)

For a phrase $w_1 w_2 \dots w_n$:

```
if any word is not in the index: no match
for each doc d in postings(w1):
    for each position p of w1 in d:
        if for every k = 1..n-1, (p + k) is a position of w(k+1) in d:
            record d, start position p
```

A document matches when at least one start position survives. A one-word phrase is a plain term
lookup.

### 3.8 Boolean operators

$$A = \text{docs}(phrase_1), \quad B = \text{docs}(phrase_2)$$
$$A \text{ AND } B = A \cap B, \qquad A \text{ AND NOT } B = A \setminus B$$

### 3.9 Worked example

Query `customer service` against d2 (`customer service improves customer satisfaction`):

| Step | customer | service |
|---|---|---|
| idf | log10(10/7) = 0.1549 | log10(10/4) = 0.3979 |
| query tf-idf | 1 × 0.1549 = 0.1549 | 1 × 0.3979 = 0.3979 |
| \|q\| | sqrt(0.1549² + 0.3979²) = 0.4270 | |
| query normalized | 0.3627 | 0.9319 |
| d2 tf | 2 | 1 |
| d2 tf-idf | (1 + log10 2) × 0.1549 = 0.2015 | 1 × 0.3979 = 0.3979 |
| d2 normalized (\|d2\| = 0.7222) | 0.2790 | 0.5510 |

cos(q, d2) = 0.3627 × 0.2790 + 0.9319 × 0.5510 = 0.1012 + 0.5135 = 0.6147, which matches the
program output in section 5.9.

## 4. Execution instructions

### Requirements

- Python 3.12, with Tk for the GUI (`sudo apt install python3-tk` if missing)
- JDK 17 or newer (Spark runs on the JVM)
- `pyspark==4.3.0` (from `requirements.txt`)

### Setup (once, from the repository root)

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### Run the CMD version

```
.venv/bin/python src/main.py                 # default folder: data
.venv/bin/python src/main.py test-data       # any folder of .txt files
.venv/bin/python src/main.py https://github.com/MoaazHF/ir-project-business/tree/main/data
```

The program prints all tables, writes `output/positional_index.txt`, then prompts for queries.
Queries can also be piped in:

```
printf 'customer service\nsales growth\n\n' | .venv/bin/python src/main.py data
```

### Run the GUI

```
.venv/bin/python src/gui.py
```

Browse for a folder (or paste a URL), click Import & Build Index, choose a mode, type the query,
click Search.

### Run on Google Colab

```
!git clone https://github.com/MoaazHF/ir-project-business.git
%cd ir-project-business
!pip install -r requirements.txt
!python src/main.py data
```

Colab already has Java. The GUI needs a desktop, so use the CMD version there.

### Checking the index

The generated index matches the reference file exactly:

```
diff <(sort output/positional_index.txt) <(sort test-data/expected_positional_index.txt)
```

This prints nothing (no differences) on the business collection.

## 5. Program outputs and results

Output of `printf 'customer\ncustomer service\nsales growth\ncustomer service AND sales growth\ncustomer service AND NOT sales growth\n\n' | .venv/bin/python src/main.py data`, copied unchanged.
Collection: 10 documents, 25 distinct terms, N = 10.

### 5.1 Positional index (Part A)

```
=== Positional Index ===
and            d4: 6; d8: 8
business       d6: 4; d8: 9; d10: 6
customer       d1: 1; d2: 1, 4; d4: 4; d5: 1, 6; d7: 7; d9: 6; d10: 1, 4
design         d9: 4
development    d7: 2; d9: 2
drives         d5: 3
feedback       d7: 8
growth         d3: 2; d5: 5; d7: 5; d8: 2
identifies     d4: 3
improves       d2: 3; d3: 4; d5: 8; d7: 3; d9: 5; d10: 3
market         d4: 1; d6: 1; d8: 6; d10: 8
needs          d4: 5
operations     d10: 7
performance    d8: 4
product        d7: 1; d9: 1, 3
reflects       d8: 5
research       d4: 2; d6: 2; d8: 7; d10: 10
revenue        d3: 5
sales          d3: 1; d5: 4, 9; d7: 4; d8: 1, 3
satisfaction   d2: 5; d9: 7; d10: 5
service        d1: 2; d2: 2; d5: 2, 7; d10: 2
strategy       d3: 3; d6: 5; d10: 9
supports       d6: 3
through        d7: 6
trends         d4: 7; d8: 10
```

### 5.2 Term frequency, TF (B-2)

```
=== Term Frequency (TF) ===
Term          d1  d2  d3  d4  d5  d6  d7  d8  d9  d10
------------  --  --  --  --  --  --  --  --  --  ---
and            0   0   0   1   0   0   0   1   0    0
business       0   0   0   0   0   1   0   1   0    1
customer       1   2   0   1   2   0   1   0   1    2
design         0   0   0   0   0   0   0   0   1    0
development    0   0   0   0   0   0   1   0   1    0
drives         0   0   0   0   1   0   0   0   0    0
feedback       0   0   0   0   0   0   1   0   0    0
growth         0   0   1   0   1   0   1   1   0    0
identifies     0   0   0   1   0   0   0   0   0    0
improves       0   1   1   0   1   0   1   0   1    1
market         0   0   0   1   0   1   0   1   0    1
needs          0   0   0   1   0   0   0   0   0    0
operations     0   0   0   0   0   0   0   0   0    1
performance    0   0   0   0   0   0   0   1   0    0
product        0   0   0   0   0   0   1   0   2    0
reflects       0   0   0   0   0   0   0   1   0    0
research       0   0   0   1   0   1   0   1   0    1
revenue        0   0   1   0   0   0   0   0   0    0
sales          0   0   1   0   2   0   1   2   0    0
satisfaction   0   1   0   0   0   0   0   0   1    1
service        1   1   0   0   2   0   0   0   0    1
strategy       0   0   1   0   0   1   0   0   0    1
supports       0   0   0   0   0   1   0   0   0    0
through        0   0   0   0   0   0   1   0   0    0
trends         0   0   0   1   0   0   0   1   0    0
```

### 5.3 Weighted TF = 1 + log10(TF)

```
=== Weighted TF = 1 + log10(TF) ===
Term          d1      d2      d3      d4      d5      d6      d7      d8      d9      d10   
------------  ------  ------  ------  ------  ------  ------  ------  ------  ------  ------
and           0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000
business      0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  1.0000  0.0000  1.0000
customer      1.0000  1.3010  0.0000  1.0000  1.3010  0.0000  1.0000  0.0000  1.0000  1.3010
design        0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000
development   0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  1.0000  0.0000
drives        0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000  0.0000
feedback      0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000
growth        0.0000  0.0000  1.0000  0.0000  1.0000  0.0000  1.0000  1.0000  0.0000  0.0000
identifies    0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000
improves      0.0000  1.0000  1.0000  0.0000  1.0000  0.0000  1.0000  0.0000  1.0000  1.0000
market        0.0000  0.0000  0.0000  1.0000  0.0000  1.0000  0.0000  1.0000  0.0000  1.0000
needs         0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000
operations    0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000
performance   0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000
product       0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  1.3010  0.0000
reflects      0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000
research      0.0000  0.0000  0.0000  1.0000  0.0000  1.0000  0.0000  1.0000  0.0000  1.0000
revenue       0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000
sales         0.0000  0.0000  1.0000  0.0000  1.3010  0.0000  1.0000  1.3010  0.0000  0.0000
satisfaction  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  1.0000
service       1.0000  1.0000  0.0000  0.0000  1.3010  0.0000  0.0000  0.0000  0.0000  1.0000
strategy      0.0000  0.0000  1.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  1.0000
supports      0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000
through       0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000
trends        0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000
```

### 5.4 DF and IDF (B-3)

```
=== DF and IDF = log10(N / DF), N = 10 ===
Term          DF  IDF   
------------  --  ------
and            2  0.6990
business       3  0.5229
customer       7  0.1549
design         1  1.0000
development    2  0.6990
drives         1  1.0000
feedback       1  1.0000
growth         4  0.3979
identifies     1  1.0000
improves       6  0.2218
market         4  0.3979
needs          1  1.0000
operations     1  1.0000
performance    1  1.0000
product        2  0.6990
reflects       1  1.0000
research       4  0.3979
revenue        1  1.0000
sales          4  0.3979
satisfaction   3  0.5229
service        4  0.3979
strategy       3  0.5229
supports       1  1.0000
through        1  1.0000
trends         2  0.6990
```

### 5.5 TF-IDF matrix (B-4)

```
=== TF-IDF = weighted TF x IDF ===
Term          d1      d2      d3      d4      d5      d6      d7      d8      d9      d10   
------------  ------  ------  ------  ------  ------  ------  ------  ------  ------  ------
and           0.0000  0.0000  0.0000  0.6990  0.0000  0.0000  0.0000  0.6990  0.0000  0.0000
business      0.0000  0.0000  0.0000  0.0000  0.0000  0.5229  0.0000  0.5229  0.0000  0.5229
customer      0.1549  0.2015  0.0000  0.1549  0.2015  0.0000  0.1549  0.0000  0.1549  0.2015
design        0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000
development   0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.6990  0.0000  0.6990  0.0000
drives        0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000  0.0000
feedback      0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000
growth        0.0000  0.0000  0.3979  0.0000  0.3979  0.0000  0.3979  0.3979  0.0000  0.0000
identifies    0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000
improves      0.0000  0.2218  0.2218  0.0000  0.2218  0.0000  0.2218  0.0000  0.2218  0.2218
market        0.0000  0.0000  0.0000  0.3979  0.0000  0.3979  0.0000  0.3979  0.0000  0.3979
needs         0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000
operations    0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000
performance   0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000
product       0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.6990  0.0000  0.9094  0.0000
reflects      0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000
research      0.0000  0.0000  0.0000  0.3979  0.0000  0.3979  0.0000  0.3979  0.0000  0.3979
revenue       0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000
sales         0.0000  0.0000  0.3979  0.0000  0.5177  0.0000  0.3979  0.5177  0.0000  0.0000
satisfaction  0.0000  0.5229  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.5229  0.5229
service       0.3979  0.3979  0.0000  0.0000  0.5177  0.0000  0.0000  0.0000  0.0000  0.3979
strategy      0.0000  0.0000  0.5229  0.0000  0.0000  0.5229  0.0000  0.0000  0.0000  0.5229
supports      0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000  0.0000
through       0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  1.0000  0.0000  0.0000  0.0000
trends        0.0000  0.0000  0.0000  0.6990  0.0000  0.0000  0.0000  0.6990  0.0000  0.0000
```

### 5.6 Document vector lengths (B-5)

```
=== Document Vector Lengths = sqrt(sum TF-IDF^2) ===
Doc  Length
---  ------
d1   0.4270
d2   0.7222
d3   1.2804
d4   1.8215
d5   1.3358
d6   1.3651
d7   1.8350
d8   1.9984
d9   1.6316
d10  1.5444
```

### 5.7 Normalized TF-IDF matrix (B-5)

```
=== Normalized TF-IDF = TF-IDF / length ===
Term          d1      d2      d3      d4      d5      d6      d7      d8      d9      d10   
------------  ------  ------  ------  ------  ------  ------  ------  ------  ------  ------
and           0.0000  0.0000  0.0000  0.3837  0.0000  0.0000  0.0000  0.3498  0.0000  0.0000
business      0.0000  0.0000  0.0000  0.0000  0.0000  0.3830  0.0000  0.2616  0.0000  0.3386
customer      0.3627  0.2790  0.0000  0.0850  0.1509  0.0000  0.0844  0.0000  0.0949  0.1305
design        0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.6129  0.0000
development   0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.3809  0.0000  0.4284  0.0000
drives        0.0000  0.0000  0.0000  0.0000  0.7486  0.0000  0.0000  0.0000  0.0000  0.0000
feedback      0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.5450  0.0000  0.0000  0.0000
growth        0.0000  0.0000  0.3108  0.0000  0.2979  0.0000  0.2169  0.1991  0.0000  0.0000
identifies    0.0000  0.0000  0.0000  0.5490  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000
improves      0.0000  0.3072  0.1733  0.0000  0.1661  0.0000  0.1209  0.0000  0.1360  0.1436
market        0.0000  0.0000  0.0000  0.2185  0.0000  0.2915  0.0000  0.1991  0.0000  0.2577
needs         0.0000  0.0000  0.0000  0.5490  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000
operations    0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.6475
performance   0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.5004  0.0000  0.0000
product       0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.3809  0.0000  0.5574  0.0000
reflects      0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.5004  0.0000  0.0000
research      0.0000  0.0000  0.0000  0.2185  0.0000  0.2915  0.0000  0.1991  0.0000  0.2577
revenue       0.0000  0.0000  0.7810  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000
sales         0.0000  0.0000  0.3108  0.0000  0.3876  0.0000  0.2169  0.2591  0.0000  0.0000
satisfaction  0.0000  0.7240  0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.3205  0.3386
service       0.9319  0.5510  0.0000  0.0000  0.3876  0.0000  0.0000  0.0000  0.0000  0.2577
strategy      0.0000  0.0000  0.4084  0.0000  0.0000  0.3830  0.0000  0.0000  0.0000  0.3386
supports      0.0000  0.0000  0.0000  0.0000  0.0000  0.7325  0.0000  0.0000  0.0000  0.0000
through       0.0000  0.0000  0.0000  0.0000  0.0000  0.0000  0.5450  0.0000  0.0000  0.0000
trends        0.0000  0.0000  0.0000  0.3837  0.0000  0.0000  0.0000  0.3498  0.0000  0.0000
```

### 5.8 Term query: customer

```
### Term query: "customer"
d1: position 1
d2: position 1, position 4
d4: position 4
d5: position 1, position 6
d7: position 7
d9: position 6
d10: position 1, position 4

Query vector length = 0.154902
=== Query Vector ===
Term      Weighted TF  TF-IDF  Normalized
--------  -----------  ------  ----------
customer       1.0000  0.1549      1.0000

=== Similarity Scores (cosine) ===
Doc  Similarity
---  ----------
d1       0.3627
d2       0.2790
d5       0.1509
d10      0.1305
d9       0.0949
d4       0.0850
d7       0.0844

Ranking: d1 > d2 > d5 > d10 > d9 > d4 > d7
```

### 5.9 Phrase query: customer service (B-6, B-7)

```
### Phrase query: "customer service"
d1: position 1 (tokens 1-2)
d2: position 1 (tokens 1-2)
d5: position 1 (tokens 1-2), position 6 (tokens 6-7)
d10: position 1 (tokens 1-2)

Query vector length = 0.427026
=== Query Vector ===
Term      Weighted TF  TF-IDF  Normalized
--------  -----------  ------  ----------
customer       1.0000  0.1549      0.3627
service        1.0000  0.3979      0.9319

=== Similarity Scores (cosine) ===
Doc  Similarity
---  ----------
d1       1.0000
d2       0.6147
d5       0.4159
d10      0.2875

Ranking: d1 > d2 > d5 > d10
```

### 5.10 Phrase query: sales growth (B-6, B-7)

```
### Phrase query: "sales growth"
d3: position 1 (tokens 1-2)
d5: position 4 (tokens 4-5)
d7: position 4 (tokens 4-5)
d8: position 1 (tokens 1-2)

Query vector length = 0.562772
=== Query Vector ===
Term    Weighted TF  TF-IDF  Normalized
------  -----------  ------  ----------
sales        1.0000  0.3979      0.7071
growth       1.0000  0.3979      0.7071

=== Similarity Scores (cosine) ===
Doc  Similarity
---  ----------
d5       0.4847
d3       0.4395
d8       0.3240
d7       0.3067

Ranking: d5 > d3 > d8 > d7
```

### 5.11 Boolean query: customer service AND sales growth (B-8, B-10)

```
### Boolean query: "customer service" AND "sales growth"
A = ['d1', 'd2', 'd5', 'd10']  ("customer service")
B = ['d3', 'd5', 'd7', 'd8']  ("sales growth")
A AND B = ['d5']

Query vector length = 0.706444
=== Query Vector ===
Term      Weighted TF  TF-IDF  Normalized
--------  -----------  ------  ----------
customer       1.0000  0.1549      0.2193
service        1.0000  0.3979      0.5633
sales          1.0000  0.3979      0.5633
growth         1.0000  0.3979      0.5633

=== Similarity Scores (cosine) ===
Doc  Similarity
---  ----------
d5       0.6376

Ranking: d5
```

### 5.12 Boolean query: customer service AND NOT sales growth (B-9, B-10)

```
### Boolean query: "customer service" AND NOT "sales growth"
A = ['d1', 'd2', 'd5', 'd10']  ("customer service")
B = ['d3', 'd5', 'd7', 'd8']  ("sales growth")
A AND NOT B = ['d1', 'd2', 'd10']

Query vector length = 0.427026
=== Query Vector ===
Term      Weighted TF  TF-IDF  Normalized
--------  -----------  ------  ----------
customer       1.0000  0.1549      0.3627
service        1.0000  0.3979      0.9319

=== Similarity Scores (cosine) ===
Doc  Similarity
---  ----------
d1       1.0000
d2       0.6147
d10      0.2875

Ranking: d1 > d2 > d10
```

### 5.13 Summary of query results

| Query | Matching documents | Ranking (cosine) |
|---|---|---|
| `customer service` | d1, d2, d5, d10 | d1 1.0000 > d2 0.6147 > d5 0.4159 > d10 0.2875 |
| `sales growth` | d3, d5, d7, d8 | d5 0.4847 > d3 0.4395 > d8 0.3240 > d7 0.3067 |
| `customer service AND sales growth` | d5 | d5 0.6376 |
| `customer service AND NOT sales growth` | d1, d2, d10 | d1 1.0000 > d2 0.6147 > d10 0.2875 |

## 6. Discussion (Part C questions)

### 6.1 How positional information supports phrase queries

A plain inverted index only says which documents contain a word. It cannot tell whether two
words appear next to each other. The positional index stores every position, so a phrase
$w_1 w_2$ matches document $d$ only when some position $p$ of $w_1$ has $w_2$ at $p + 1$
(section 3.7).

Examples from the dataset:

- `customer service` in d5: `customer` is at 1 and 6, `service` is at 2 and 7. Both 1→2 and 6→7
  are adjacent, so d5 matches twice, at positions 1 and 6.
- `customer` appears in d4, d7 and d9, but `service` does not, so these documents are rejected
  even though they contain the first word.
- `sales growth` in d8: `sales` is at 1 and 3, `growth` is at 2. Only position 1 is followed by
  `growth`, so the phrase starts at 1. The second `sales` (position 3) is followed by
  `performance` and does not count.
- d7 contains both `customer` (7) and `sales` (4), but not next to each other. A query
  `customer sales` would match it with a plain index and is correctly rejected with positions.

The start positions are also reported in the output (for example `d5: position 4 (tokens 4-5)`
for `sales growth`), so the user can see exactly where the phrase occurs.

### 6.2 Relationship between DF and IDF, and why repeated terms affect TF

DF counts how many documents contain a term. IDF = log10(N / DF) is a decreasing function of DF:
the more documents a term appears in, the less it helps to tell documents apart, so the lower its
weight.

| Term | DF | IDF | Meaning |
|---|---|---|---|
| `customer` | 7 | 0.1549 | appears almost everywhere, weak evidence |
| `improves` | 6 | 0.2218 | common, weak |
| `sales`, `service`, `growth` | 4 | 0.3979 | medium |
| `drives`, `revenue`, `design` | 1 | 1.0000 | appears in one document only, strongest evidence |

A term found in all 10 documents would have IDF = log10(10/10) = 0 and add nothing to any score.

TF counts occurrences inside one document, so every repetition raises it: `customer` has TF 2 in
d2 (`customer service improves customer satisfaction`), and `sales` has TF 2 in d5 and d8. A word
repeated in a document is more likely to be what the document is about. The log weighting
1 + log10(TF) damps this: TF 2 gives 1.3010, not 2, so repetition helps but cannot dominate.
This is why d5, which contains `customer service` twice, still ranks below d2 for that phrase
(section 6.4).

### 6.3 Purpose of TF-IDF and vector normalization

TF-IDF = weighted TF × IDF combines both signals. A term gets a high weight in a document when it
is frequent there (high TF) and rare in the collection (high IDF). In d5, `drives` (TF 1,
IDF 1.0) gets 1.0000 while `customer` (TF 2, IDF 0.1549) gets only 0.2015, because `customer`
says little about d5 that is not also true of six other documents.

Normalization divides each document vector by its length $|d|$, so every vector has length 1.
Without it, long documents with many terms have large vectors and would score higher just for
being long. In this collection d8 (10 tokens, length 1.9984) is almost five times longer than d1
(2 tokens, length 0.4270). After normalization, d1's `service` weight is 0.9319, while d10's
is 0.2577, because d10 spreads its weight over many other terms. Since both the query and the
documents are unit vectors, their dot product is directly the cosine of the angle between them.

### 6.4 How similarity scores are used to rank documents

1. The query is turned into a vector with the same weighting as the documents (weighted TF ×
   IDF, then normalized).
2. For each matching document, the score is the dot product of the normalized query vector and
   the normalized document vector, which equals the cosine similarity (section 3.6).
3. Documents are sorted by score, highest first.

For `customer service` the normalized query is (customer 0.3627, service 0.9319). Scores:

| Doc | customer | service | Score |
|---|---|---|---|
| d1 | 0.3627 × 0.3627 | 0.9319 × 0.9319 | 1.0000 |
| d2 | 0.3627 × 0.2790 | 0.9319 × 0.5510 | 0.6147 |
| d5 | 0.3627 × 0.1509 | 0.9319 × 0.3876 | 0.4159 |
| d10 | 0.3627 × 0.1305 | 0.9319 × 0.2577 | 0.2875 |

d1 contains nothing but the phrase, so its vector points in the same direction as the query
(score 1.0). The other documents contain more unrelated terms, which pull their vectors away from
the query direction and lower their scores. The rarer word `service` carries more weight than
`customer`, so documents where `service` has a large share of the weight rank higher.

### 6.5 Difference between AND and AND NOT

Both operators combine the document sets of two phrases:

- A = docs(`customer service`) = {d1, d2, d5, d10}
- B = docs(`sales growth`) = {d3, d5, d7, d8}

| Query | Set operation | Result | Meaning |
|---|---|---|---|
| `customer service AND sales growth` | A ∩ B | {d5} | documents that contain both phrases |
| `customer service AND NOT sales growth` | A \ B | {d1, d2, d10} | documents about customer service that do not mention sales growth |

d5 (`customer service drives sales growth customer service improves sales`) is the only
document with both phrases, so it is the only AND result. The same d5 is the one document removed
by AND NOT, because it contains `sales growth` at position 4. AND narrows the result to the
overlap; AND NOT keeps the first set and removes the overlap.

The ranking also differs. For AND, the query vector uses all four words (`customer`, `service`,
`sales`, `growth`), so d5 scores 0.6376. For AND NOT, only `customer service` describes what the
user wants, so the vector uses those two words, and the ranking d1 > d2 > d10 is the same as the
phrase query with d5 left out.

## 7. Submission contents

| Item | Location |
|---|---|
| Spark positional index source | `src/positional_index.py` |
| Retrieval and ranking source | `src/term_stats.py`, `src/vector_space.py`, `src/query_processor.py`, `src/main.py`, `src/table.py` |
| GUI (bonus) | `src/gui.py` |
| Dataset | `data/d1.txt … d10.txt` |
| Generated positional index | `output/positional_index.txt` (also in section 5.1) |
| Reference index for checking | `test-data/expected_positional_index.txt` |
| Program outputs | section 5 of this report |
| Screenshots | `docs/screenshots/` |
