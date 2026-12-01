# Run Guide

## Requirements

- JDK 25 (the Maven compiler release is set to 25).
- IntelliJ IDEA with Maven support, or Maven installed on your PATH.
- Internet access the first time Maven downloads Spark dependencies.

Open the repository root as a Maven project in IntelliJ and wait for dependency
import to finish. Set the working directory for run configurations to the
repository root.

## Check term statistics

`TermStatsCheck` loads the checked-in expected positional index and prints the
TF, weighted TF, and DF/IDF tables, followed by nine PASS/FAIL checks.

In IntelliJ, run `com.team.ir.TermStatsCheck` from `src/TermStatsCheck.java`.
From PowerShell at the repository root, compile and run it with JDK 25:

```powershell
javac -d out-check src\IndexLoader.java src\TermStats.java src\TermStatsCheck.java
java -cp out-check com.team.ir.TermStatsCheck
```

The paths in the checker are relative to the repository root. Do not use
`out-check/` as project input or commit it; it contains compiled classes.

## Run the full application with the expected index

This runs the available Part B workflow, including phrase queries, Boolean
queries, and rankings. Run these commands from PowerShell in the repository
root. JDK 25 must be on `PATH` or replace `javac` and `java` with their full
JDK paths.

```powershell
$compileDir = 'out-check'
$stubDir = Join-Path $env:TEMP 'ir-project-check-src\com\team\ir'
New-Item -ItemType Directory -Force -Path $stubDir | Out-Null
Set-Content (Join-Path $stubDir 'PositionalIndexSpark.java') 'package com.team.ir; public final class PositionalIndexSpark { static final String OUTPUT_FILE = "output/positional_index.txt"; static final String DATA_DIR = "data"; }'
$sources = Get-ChildItem src\*.java | Where-Object { $_.Name -notin @('PositionalIndexSpark.java', 'TermStatsCheck.java') } | ForEach-Object { $_.FullName }
javac -d $compileDir $sources (Join-Path $stubDir 'PositionalIndexSpark.java')
if ($LASTEXITCODE -eq 0) {
    java -cp $compileDir com.team.ir.Main test-data/expected_positional_index.txt
}
```

The temporary stub supplies only the two path constants that `Main` references
from the unfinished Spark class; it does not replace any project source. The
program reads the expected index and prints term statistics, vector output,
phrase matches, Boolean results, and rankings.

## Generate an index from data

The normal sequence is to run `com.team.ir.PositionalIndexSpark` first, then
run `com.team.ir.Main` with no arguments. The Spark class writes
`output/positional_index.txt`, which Main reads by default.

**Current source limitation:** `PositionalIndexSpark` still has TODOs and sets
its generated index to `null`, so the normal Spark generation step is not
ready. The PowerShell command above runs the available application against the
checked-in expected index. It relies on the temporary constants stub because
the Spark class itself is excluded from compilation.

If Spark reports `IllegalAccessError` mentioning `sun.nio.ch`, add this VM
option to the run configuration:

```text
--add-opens=java.base/sun.nio.ch=ALL-UNNAMED
```

## Keep generated files out of Git

Do not commit `out-check/`, `target/`, `.idea/`, or generated
`output/positional_index.txt`.
