# IR Project — Business Version (Fall 2026)

Team: Moaaz · Mostafa · Marwan · Hazem · Mohammed

Spark positional index over `data/d1.txt … d10.txt`, then TF, DF/IDF, TF-IDF, normalization,
phrase queries ("customer service", "sales growth"), Boolean AND / AND NOT, cosine ranking.

## Requirements
- JDK 25 (Temurin 25.0.3 or newer) — everyone on the same version
- IntelliJ IDEA (open folder as Maven project) — Maven downloads Spark 4.2.1

## Run
1. `PositionalIndexSpark` → writes `output/positional_index.txt`
2. `Main` → prints all Part B outputs

Working directory of both run configurations = this folder.
Before Part A is done, run `Main` with program argument `test-data/expected_positional_index.txt`.

If Spark fails with `IllegalAccessError ... sun.nio.ch`, add VM option:
`--add-opens=java.base/sun.nio.ch=ALL-UNNAMED`

## Files and owners
| File | Part | Owner |
|---|---|---|
| `PositionalIndexSpark.java` | A — Spark positional index | Moaaz |
| `IndexLoader.java` | shared index file read/write | Moaaz |
| `TermStats.java` | B-2, B-3 — TF, weighted TF, DF, IDF | Mostafa |
| `VectorSpace.java` | B-4, B-5 — TF-IDF, lengths, normalized, cosine, ranking | Marwan |
| `QueryProcessor.java` | B-6 … B-10 — phrase, AND, AND NOT | Hazem |
| `Main.java` | runs everything | Moaaz |
| `docs/` | report + screenshots (Part C) | Mohammed |

## Rules
- Lowercase, split on whitespace, **no stop-word removal, no stemming**, positions start at **1**.
- IDF = log10(N/DF), weighted TF = 1 + log10(TF), print with `%.4f`.
- Expected values: Part 2, Section 4 of `IR_Project_Requirements_and_Expected_Outputs_Fall2026.pdf`.

## Git
- Work on your branch: `feature/<name>-<task>`; open a Pull Request into `main`; one reviewer.
- Never commit `output/`, `target/`, `.idea/`.
