# IR project, business version (Fall 2026)

Team: Moaaz · Mostafa · Marwan · Hazem · Mohammed

Spark positional index over `data/d1.txt … d10.txt`, then TF, DF/IDF, TF-IDF, normalization,
phrase queries ("customer service", "sales growth"), Boolean AND / AND NOT, cosine ranking.

Full report (architecture, formulas, sample results): [docs/REPORT.md](docs/REPORT.md)

## Requirements
- Python 3.12 (system Python, it has Tk for the GUI: `sudo apt install python3-tk` if missing), JDK 17+ (Spark runs on Java)
- Setup once: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`

## Run from the repository root
- CMD: `.venv/bin/python src/main.py [source]` (default `data`)
- GUI: `.venv/bin/python src/gui.py`, then click Browse folder (or paste a URL) and Import & Build Index, pick a mode (Term, Phrase, AND or AND NOT) and click Search

`source` can be a local folder or an online one:
- local: `data`, `test-data`, any folder of `.txt` files
- GitHub folder: `https://github.com/MoaazHF/ir-project-business/tree/main/data` (repo must be public)
- any `.zip` URL holding `.txt` files

Online data is downloaded to a temp folder, then indexed the same way as a local folder.

## Run online (Google Colab)
```
!git clone https://github.com/MoaazHF/ir-project-business.git
%cd ir-project-business
!pip install -r requirements.txt
!python src/main.py data
```
Colab already has Java. The GUI needs a desktop, so use the CMD version there.

Both build the positional index with PySpark from the chosen folder (every `.txt` file, any names),
write `output/positional_index.txt`, show TF, weighted TF, DF/IDF, TF-IDF, lengths, normalized TF-IDF,
then answer queries with matching docs, query vector, cosine similarity and ranking.
CMD query syntax: `customer` · `customer service` · `customer service AND sales growth` ·
`customer service AND NOT sales growth`. Empty line quits.

## Files and owners
| File | Part | Owner |
|---|---|---|
| `src/positional_index.py` | A: PySpark positional index | Moaaz |
| `src/term_stats.py` | B-2, B-3: TF, weighted TF, DF, IDF | Mostafa |
| `src/vector_space.py` | B-4, B-5: TF-IDF, lengths, normalized, cosine, ranking | Marwan |
| `src/query_processor.py` | B-6 to B-10: term, phrase, AND, AND NOT | Hazem |
| `src/main.py` | CMD app: runs everything, reads user queries | Moaaz |
| `src/gui.py` | GUI app (bonus) | Moaaz |
| `src/table.py` | aligned table printing | Moaaz |
| `docs/` | report + screenshots (Part C) | Mohammed |

## Rules
- Lowercase, split on whitespace, no stop-word removal, no stemming, positions start at 1.
- IDF = log10(N/DF), weighted TF = 1 + log10(TF), print with `%.4f`.
- Expected values: Part 2, Section 4 of `IR_Project_Requirements_and_Expected_Outputs_Fall2026.pdf`.

## Git
- Work on your branch: `feature/<name>-<task>`; open a Pull Request into `main`; one reviewer.
- Never commit `output/`, `target/`, `.idea/`.
