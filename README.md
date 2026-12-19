# Crash Report Categoriser

A simple, dependency-free Python CLI that parses weekly mobile crash report files, groups related reports into stable issues, tracks their lifecycle across weeks (`new`, `ongoing`, `back`, `quiet`), and ranks them by current user impact.

State is stored locally in SQLite (`state.db`, built into Python). It also includes an optional interactive HTML dashboard exporter (`report.html`, **Midnight / Aurora / Paper** themes, dark mode default) powered by **Inter**, **JetBrains Mono**, and **Apache ECharts** (with graceful offline fallback so it never crashes without internet).

**Demo video:** [Watch walkthrough on Google Drive](https://drive.google.com/file/d/17a7JIro8cv_vFt7A30gnhU1Bpmv1ApaQ/view?usp=drivesdk) (1 min 46 sec — CLI pipeline, `ISS-007` refactor merge, `evaluate.py` benchmark, and interactive HTML dashboard).

## How It Works

```mermaid
flowchart LR
    File["Weekly .txt file"] --> Parser["parser.py<br/>Stream & validate"]
    Parser --> Grouping["grouping.py<br/>Unwrap cause, normalize,<br/>exact + fuzzy match"]
    Grouping --> Store["store.py<br/>Dedup + SQLite (state.db)"]
    Store --> Ranking["ranking.py<br/>Status + current-week score"]
    Ranking --> CLI["cli.py<br/>Terminal output (auto-color)"]
    Store --> HTML["html_report.py<br/>Interactive report.html"]
```

## Results at a Glance

| Metric | Result |
| --- | --- |
| Test suite (`python -m pytest -v`) | **43 / 43 passed** (`~0.8s`) |
| `labelled-sample.txt` (500 reports, 37 issues) | **Precision `1.0000` / Recall `0.9824` / F1 `0.9911`** |
| Full 4-week run (`~53 MB`, `24,410` valid reports) | **43 stable issues** in `~15s` (`invalid=19` per file) |
| Runtime dependencies | **None** (Python 3.10+ stdlib only) |

## Environment & Setup

- **OS used:** Windows 11 (works on macOS/Linux as well)
- **Python:** 3.10+ (tested on Python 3.11.5)
- **Test dependency:** `pytest` (`requirements-dev.txt`)

```bash
git clone https://github.com/Mayur-arora-05/crash-report-categoriser.git
cd crash-report-categoriser
pip install -r requirements-dev.txt
```

## Usage

Process weekly files in order from a clean state:

```bash
# Clear any previous state
python -m categoriser reset

# Ingest weekly files one by one
python -m categoriser ingest path/to/reports-week1.txt
python -m categoriser ingest path/to/reports-week2.txt
python -m categoriser ingest path/to/reports-week3.txt
python -m categoriser ingest path/to/reports-week4.txt
```

Other commands:

```bash
# Re-display ranked issues (optional filters & formatting)
python -m categoriser issues --top 10 --compact
python -m categoriser issues --status quiet --compact

# View ingestion history
python -m categoriser runs

# Inspect one issue (release/device breakdown, merged signatures, trace, and all reports)
python -m categoriser show ISS-007
python -m categoriser show ISS-007 --limit 20 --traces

# Export interactive HTML dashboard (dark mode default, Midnight/Aurora/Paper themes, offline fallback)
python -m categoriser export --out report.html

# Use a separate SQLite state file (optional)
python -m categoriser ingest path/to/other-app-week1.txt --db other_app.db
python -m categoriser reset --db other_app.db
```

Terminal colors turn on automatically in interactive terminals and turn off automatically when piped (or with `--no-color`).

## Sample Output

```text
=== Processed reports-week4.txt (run #4) ===
Added: 6338 | Duplicates: 76 | Invalid: 19 (missing stack trace: 12, missing device: 3, malformed header line: 2, missing report id: 2) | New issues: 0

Issues: 43 total (new=0, ongoing=38, back=0, quiet=5)
------------------------------------------------------------------------------------------------
 1. [ISS-005] (ongoing) NullPointerException in FeedAdapter.bindEntry <- FeedAdapter.onBindViewHolder
    reports=3983  users=2757  score=2791.7 (this week: 1046 reports)  releases=[4.1.0, 4.2.0, 4.3.0, 4.4.0]
    first=2026-11-02T00:07:47Z  last=2026-11-29T23:46:03Z
```

```text
=== ISS-007: IllegalStateException in DraftStore.autosave <- EditorViewModel$onTextChanged.invokeSuspend ===
Status     : ongoing
Reports    : 967 (crashes: 0, caught: 967, this week: 247)
Users      : 868 | Priority score: 240.3
By release : 4.1.0: 109, 4.2.0: 242, 4.3.0: 249, 4.4.0: 367
Grouped signatures (2 merged):
  - DraftStore.autosave -> EditorViewModel$onTextChanged.invokeSuspend
  - DraftRepository.persistDraft -> EditorViewModel$onTextChanged.invokeSuspend
```

## Running Tests & Grouping Benchmark

```bash
python -m pytest -v
python scripts/evaluate.py path/to/labelled-sample.txt
```

## Assumptions

- Timestamps must be valid ISO-8601 strings with a timezone (`Z` or offset) and are normalized to UTC.
- Files are read with `utf-8-sig` (UTF-8 with or without BOM); stray blank lines right after a report header are tolerated. Duplicate header keys inside one report mark it invalid.
- Only **valid** reports whose ID has already been seen (in the same file or an earlier file) count as duplicates. Invalid reports are excluded from both issues and duplicate checks.
- Headers with a missing report ID (`=== report  ===` or `=== report ===`) start a new invalid block so they do not bleed into the previous report's trace.
- Blank lines inside a stack trace are ignored while preserving all non-empty trace lines.
- Reports missing the optional `user` field are valid and count toward `report_count`, not `user_count`.
- `crashed` must be `yes` or `no` (case-insensitive).
- `show` accepts case-insensitive issue IDs (e.g., `iss-007` or `ISS-007`).

## How I Used AI Tools

I used an AI coding assistant to speed up exploration and boilerplate:
- Checking `labelled-sample.txt` and `reports-week1..4.txt` for messy inputs, colliding frames, and cross-release renames.
- Drafting parts of the parser, grouping rules, SQLite queries, CLI, HTML report, tests, and docs.
- Catching edge cases during review (empty-ID report headers, `jdk.` stdlib frames, `Case 4` false merges, Python tracebacks, and retry-loop dampening).

I reviewed the code, ran the test suite and benchmark locally, and verified the final numbers myself before submitting.
