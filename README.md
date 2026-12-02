# Information Retrieval System: PySpark Positional Index

**IS 313 · Information Storage and Retrieval · Fall 2026 · Business Version**

A complete retrieval system over ten business documents. It builds a **positional index with Apache Spark** and answers **term, phrase and Boolean (AND / AND NOT) queries**. Results are ranked by **TF-IDF cosine similarity**. It runs as a command-line app or as a desktop GUI.

| Team member | Responsibility |
|---|---|
| Moaaz | Part A: PySpark positional index · CLI app · GUI · table output |
| Mostafa | TF, weighted TF, DF, IDF |
| Marwan | TF-IDF, vector lengths, normalization, cosine ranking |
| Hazem | Term, phrase, AND, AND NOT queries |
| Mohammed | Part C documentation and screenshots |

---

## Contents

1. [Features](#features)
2. [Architecture](#architecture)
3. [Project structure](#project-structure)
4. [Installation](#installation)
5. [Usage](#usage)
6. [Retrieval model](#retrieval-model)
7. [Results](#results)
8. [Screenshots](#screenshots)
9. [Documentation](#documentation)
10. [Contributing](#contributing)

---

## Features

| Requirement | Implementation |
|---|---|
| **A** · Positional index built with Spark | `src/positional_index.py`: PySpark RDD job (`flatMap → groupByKey → mapValues → sortByKey`) |
| **B-2** · Term frequency | `src/term_stats.py` |
| **B-3** · DF and IDF | `src/term_stats.py` |
| **B-4** · TF-IDF matrix | `src/vector_space.py` |
| **B-5** · Vector lengths and normalized TF-IDF | `src/vector_space.py` |
| **B-6 / B-7** · Phrase queries with similarity ranking | `src/query_processor.py` |
| **B-8 / B-9** · `AND` and `AND NOT` queries | `src/query_processor.py` |
| **B-10** · Ranking of Boolean results | cosine similarity, highest first |
| **Bonus** · Desktop GUI | `src/gui.py` (Tkinter) |
| **Bonus** · Online datasets | local folder, `.zip` URL or public GitHub folder URL |

---

## Architecture

```mermaid
flowchart LR
    D[(data/domain/*.txt)] --> PI["positional_index.py<br/>PySpark"]
    PI -->|"term → {doc: [positions]}"| TS["term_stats.py<br/>TF · DF · IDF"]
    TS --> VS["vector_space.py<br/>TF-IDF · lengths · cosine"]
    VS --> QP["query_processor.py<br/>phrase · AND · AND NOT"]
    PI -. positions .-> QP
    PI --> OUT[/output/positional_index.txt/]
    CLI["main.py (CLI)"] --> L["main.load()"]
    GUI["gui.py (GUI)"] --> L
    L --> PI
    QP --> R[["Matches · query vector · cosine scores · ranking"]]
```

**Spark job inside `build()`** (local mode, one worker thread per CPU core):

```mermaid
flowchart LR
    A["wholeTextFiles<br/>(path, text)"] --> B["flatMap(_tokens)<br/>(term, (doc, pos))"]
    B -->|shuffle| C["groupByKey<br/>(term, [(doc, pos)…])"]
    C --> E["mapValues(_postings)<br/>(term, {doc: [pos]})"]
    E -->|shuffle| F["sortByKey"]
    F --> G["collect() → dict"]
```

This is the MapReduce indexing scheme from Lecture 7. `flatMap` plays the parsers, the shuffle splits the terms into partitions, and `groupByKey` with `mapValues` plays the inverters. Detailed flowcharts of every algorithm are in [`IR_Project_Architecture_and_Algorithms.excalidraw`](IR_Project_Architecture_and_Algorithms.excalidraw).

---

## Project structure

```
ir-project-business/
├── data/                        one folder per domain (Healthcare, Technology, Education, Business), d1.txt … d10.txt each
├── src/
│   ├── main.py                  CLI entry point; load() builds the whole pipeline
│   ├── gui.py                   Tkinter GUI
│   ├── positional_index.py      PySpark positional index (Part A)
│   ├── term_stats.py            TF, weighted TF, DF, IDF
│   ├── vector_space.py          TF-IDF, lengths, normalization, cosine ranking
│   ├── query_processor.py       term, phrase, AND, AND NOT
│   └── table.py                 aligned table printing
├── test-data/
│   └── expected_positional_index.txt
├── docs/
│   ├── IR_Project_Documentation.pdf
│   └── screenshots/
├── IR_Project_Architecture_and_Algorithms.excalidraw
├── requirements.txt             pyspark==4.3.0
└── output/                      generated: positional_index.txt (git-ignored)
```

---

## Installation

**Prerequisites**

| Tool | Version | Why |
|---|---|---|
| Python | 3.12 | application language |
| JDK | 17 or newer | Spark runs on the JVM |
| Tk | system package | GUI only: `sudo apt install python3-tk` |

**Setup (once)**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

---

## Usage

Run all commands from the repository root.

### Command line

```bash
.venv/bin/python src/main.py [source]      # default source: data/4. Business
```

The program prints the positional index, TF, weighted TF, DF/IDF, TF-IDF, vector lengths and normalized TF-IDF. Then it reads queries until you enter an empty line:

| Query type | Example |
|---|---|
| Term | `customer` |
| Phrase | `customer service` |
| AND | `customer service AND sales growth` |
| AND NOT | `customer service AND NOT sales growth` |

### Desktop GUI

```bash
.venv/bin/python src/gui.py
```

1. Pick a domain from the **Dataset** list (it builds right away), or choose a folder with **Browse…** / paste a URL and click **Import & Build Index**.
2. Pick a mode: **Term**, **Phrase**, **AND** or **AND NOT**.
3. Type the query and click **Search**.

The results are shown in four tabs: Positional Index, TF / DF / IDF, TF-IDF / Lengths and Query Results.

### Data sources

| Source | Example |
|---|---|
| Local folder | `"data/1. Healthcare"`, `test-data/medical`, any folder of `.txt` files |
| GitHub folder (public repo) | `https://github.com/MoaazHF/ir-project-business/tree/main/data/4.%20Business` |
| ZIP archive | any `.zip` URL containing `.txt` files |

Online sources are downloaded to a temporary folder and indexed the same way as a local folder.

### Google Colab

```python
!git clone https://github.com/MoaazHF/ir-project-business.git
%cd ir-project-business
!pip install -r requirements.txt
!python src/main.py "data/4. Business"
```

Colab already includes Java. Use the CLI there, because the GUI needs a desktop.

---

## Retrieval model

| Step | Rule |
|---|---|
| Tokenization | lowercase, split on whitespace, no stop-word removal, no stemming |
| Positions | 1-based, every token counted |
| Term frequency | `TF(t, d)` = number of positions of `t` in `d` |
| Weighted TF | `1 + log10(TF)`, or `0` when `TF = 0` |
| Inverse document frequency | `IDF(t) = log10(N / DF(t))`, `N = 10` |
| TF-IDF | `weighted TF × IDF` |
| Normalization | each document and query vector is divided by its length `√Σw²` |
| Similarity | cosine = dot product of the normalized vectors |
| Phrase match | word *k* of the phrase must be at position `p + k` in the same document |
| AND / AND NOT | intersection / difference of the documents matching each phrase |

All values are printed to four decimal places (`%.4f`). The expected values come from Part 2, Section 4 of `IR_Project_Requirements_and_Expected_Outputs_Fall2026.pdf`.

---

## Results

These are the program's outputs for the four assigned queries:

| Query | Matching documents | Ranking (cosine) |
|---|---|---|
| `customer service` | d1, d2, d5 (twice), d10 | d1 **1.0000** > d2 0.6147 > d5 0.4159 > d10 0.2875 |
| `sales growth` | d3, d5, d7, d8 | d5 **0.4847** > d3 0.4395 > d8 0.3240 > d7 0.3067 |
| `customer service AND sales growth` | d5 | d5 **0.6376** |
| `customer service AND NOT sales growth` | d1, d2, d10 | d1 **1.0000** > d2 0.6147 > d10 0.2875 |

---

## Screenshots

### Index and weighting tables (CLI)

| | |
|---|---|
| ![Positional index](docs/screenshots/01_positional_index.png) **Positional index** | ![Term frequency](docs/screenshots/02_tf.png) **Term frequency** |
| ![Weighted TF](docs/screenshots/03_weighted_tf.png) **Weighted TF** | ![DF and IDF](docs/screenshots/04_df_idf.png) **DF and IDF** |
| ![TF-IDF](docs/screenshots/05_tfidf.png) **TF-IDF** | ![Normalized TF-IDF](docs/screenshots/07_normalized_tfidf.png) **Normalized TF-IDF** |
| ![Document lengths](docs/screenshots/06_doc_lengths.png) **Document vector lengths** | |

### GUI queries

**Term query** `and`: matches d4 and d8, ranking d4 > d8

![GUI term query](docs/screenshots/10_gui_term_and.png)

**Phrase mode** with the one-word query `and`: same matches as Term mode

![GUI phrase query](docs/screenshots/08_gui_phrase_and.png)

**AND query** `and` AND `business`: A = {d4, d8}, B = {d6, d8, d10}, result d8

![GUI AND query](docs/screenshots/09_gui_and_query.png)

**AND NOT query** `and` AND NOT `business`: result d4

![GUI AND NOT query](docs/screenshots/11_gui_and_not_query.png)

---

## Documentation

| Document | Contents |
|---|---|
| [`docs/IR_Project_Documentation.pdf`](docs/IR_Project_Documentation.pdf) | Part C report: all tables, query results, rankings and explanations |
| [`IR_Project_Architecture_and_Algorithms.excalidraw`](IR_Project_Architecture_and_Algorithms.excalidraw) | Architecture and flowcharts (Spark build, phrase, Boolean, ranking, intersect) |
| [`Information_Retrieval_Project_Coversheet.pdf`](Information_Retrieval_Project_Coversheet.pdf) | Submission coversheet |
| [`IR_Project_Team_Plan_Business.pdf`](IR_Project_Team_Plan_Business.pdf) | Team plan and task split |

---

## Contributing

- Create a branch named `feature/<name>-<task>`.
- Open a pull request into `main`. One reviewer must approve it.
- Never commit generated or local files: `output/`, `.venv/`, `__pycache__/`, `target/`, `.idea/`.
