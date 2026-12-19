# Design Notes

## 1. Same issue

**Choice:** Two-stage matching over a normalized root-cause fingerprint:

1. **Unwrap `Caused by:`** and pick the deepest section containing app code (falling back to the innermost cause if none exist). Ignore Java `Suppressed:` blocks so cleanup errors do not pollute the crash path.
2. **Filter framework/library frames by prefix** (`java.`, `jdk.`, `kotlin.`, `kotlinx.`, `android.`, `androidx.`, `okhttp3.`, `retrofit2.`, `com.squareup.`, Glide, Coil, Jackson, Gson, etc.) rather than hardcoding an app package name.
3. **Normalize volatile noise:** strip line numbers, Kotlin lambda counters (`$1` -> `$2`), R8/D8 synthetic lambda numbers (`$$ExternalSyntheticLambda3`), UUIDs, dates, hex values, numbers/units (`30s`, `10MB`), URL query strings (leaving prose `?` intact), JSON indices (`[*]`), and JVM/Android identity hashes (`@9f82c9b`, `{b1ecd7c`, `#7f0a01b3`). Also handles Python bottom-exception tracebacks (`Traceback ...`), JS (`node_modules/`), Dart (`dart:`), Swift (`0x...`, `+ offset`), and Android NDK/ANR (`pc <addr>`, `+<off>`) fallback lines.
4. **Stage 1 (`O(1)` lookup):** exact key `(root_exc, top 8 app frames)` (or `(root_exc, normalized_message, top 4 non-library frames)` when no app frames exist).
5. **Stage 2 (fuzzy match within same `root_exc`):** merge when (a) same top class, >= 2 shared callers, and Jaccard >= 0.5; (b) >= 1 shared caller + anchored message (`<uuid>`, `<n>`, `<hex>`) or >= 2 shared callers or same top class; (c) Jaccard >= 0.66 + identical normalized message; or (d) same short `Class.method` moved to a *different* subpackage with >= 2 shared callers, same immediate caller, or >= 1 shared caller + same message. Framework-only traces require both identical message and top fallback frame. Merged signatures become aliases for `O(1)` hits later.

**Rejected & why:**
- **Raw trace hashing:** breaks on line shifts, UUIDs, and view hashes (in `labelled-sample.txt`, `issue-28` split into 20 issues before hash normalization).
- **`(exception, top app frame)`:** merges distinct bugs sharing helpers (`BaseFragment.getBinding`, `ApiException.from`, `Dates.parseInstant`).
- **ML embeddings:** slower, harder to explain, and unnecessary for structured traces.

**Evidence:** On `labelled-sample.txt` (500 reports, 37 true issues), `scripts/evaluate.py` reports **39 predicted issues**, **precision `1.0000`**, **recall `0.9824`**, and **F1 `0.9911`** (0 false merges, 2 splits: `issue-14` `SQLiteDatabaseLockedException` and `issue-37` `ConcurrentModificationException`, each from distinct callers).

## 2. Importance

**Choice:** Active issues (`new`, `ongoing`, `back`) always rank ahead of `quiet`. Score active issues strictly by **current-week unique users**, weighting fatal crashes 3x caught errors and dampening anonymous (`user`-less) reports with `sqrt`:

```text
score = crash_users * 3.0 + nonfatal_users * 1.0
      + sqrt(userless_crashes) * 0.5 + sqrt(userless_nonfatals) * 0.2
```

Ties break by current-week reports, last run, cumulative users, cumulative reports, and `issue_id` ascending.

**Rejected & why:**
- **Cumulative report count:** keeps fixed bugs on top and lets retry loops dominate.
- **Unweighted users:** lets caught network errors outrank fatal crashes (`SocketException` with 522 caught users ranks below 199 crashing users).
- **Linear userless weight:** let 16 anonymous retry-loop reports score `8.0` vs `6.0` for 2 real users; `sqrt` prevents spam while preserving tie-break signal.

**Evidence:** In week 4, top active crashes surface first (`ISS-005`: `2791.7`, `ISS-004`: `1825.3`, `ISS-018`: `922.0`), new regression `ISS-043` (`4.4.0`, 204 users) hits rank #8, and `ISS-009` (**3,014 reports from only 2 users**, 16 anonymous in week 4) drops to **#37 of 38 active issues** (`score = 8.0`).

## 3. Identity

**Choice:** Assign permanent sequential IDs (`ISS-001`, ...) stored in SQLite (`issues`). A separate `signatures` table maps **many normalized signatures (aliases) -> one `issue_id`**. When a release moves or renames code, Stage 2 attaches the report to the original `issue_id` and records the new alias (`show` prints merged signatures transparently).

**Rejected & why:**
- **Frame-hash IDs:** break as soon as a class/method is renamed.
- **Multi-hop alias chaining (`v1 -> v2 -> v3`):** matching against every learned alias risks single-linkage drift; comparing only against the issue's original prototype keeps merges conservative.
- **Full weekly re-clustering:** risks reshuffling issue IDs across runs.

**Evidence:** Across weeks 1–4 (24,410 valid reports -> 43 issues): `ISS-007` links `DraftStore.autosave` (`4.1.0`/`4.2.0`) and `DraftRepository.persistDraft` (`4.3.0`/`4.4.0`), `ISS-005` links `FeedAdapter.bindEntry` and `bindAuthor`, and `ISS-022` returned after going quiet with its original ID and status `back`.

## 4. Scale (1,000x: ~6.3M reports / week, ~12 GB / week)

**What breaks first:**
1. **In-memory dedup & table scans:** `store.py` loads all prior `report_id`s into a Python `set` on every `ingest` and aggregates `reports` (with inline raw traces) on every `issues` call.
2. **SQLite single-writer lock** and **linear fuzzy scan** inside a large `root_exc` bucket (e.g., thousands of `NullPointerException` issues).
3. **Stdout rendering** for thousands of issues or huge `show` dumps.

**First changes:** pre-aggregate per-issue/per-run counters (HyperLogLog for unique users); move raw traces to object storage and keep metadata + trace pointers in Postgres/ClickHouse; replace the in-memory dedup set with indexed DB lookups or a Bloom filter + PK check; add an inverted index on caller frames for fuzzy matching; parallelize parsing/fingerprinting.
