from collections import Counter, defaultdict
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import sqlite3

from categoriser.grouping import FRAME_RE, _is_app_frame, _short_frame, extract_fingerprint, is_fuzzy_match
from categoriser.parser import InvalidReport, iter_reports
from categoriser.ranking import IssueSummary, assign_status, rank_issues, score_issue

DEFAULT_DB = Path("state.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    added INTEGER NOT NULL,
    duplicates INTEGER NOT NULL,
    invalid INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS issues (
    issue_id TEXT PRIMARY KEY,
    seq INTEGER UNIQUE NOT NULL,
    title TEXT NOT NULL,
    root_exc TEXT NOT NULL,
    norm_msg TEXT NOT NULL,
    app_frames_json TEXT NOT NULL,
    fallback_frames_json TEXT NOT NULL DEFAULT '[]',
    example_trace TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    first_run INTEGER NOT NULL,
    last_run INTEGER NOT NULL,
    prev_run_seen INTEGER
);

CREATE TABLE IF NOT EXISTS signatures (
    sig_key TEXT PRIMARY KEY,
    issue_id TEXT NOT NULL REFERENCES issues(issue_id)
);

CREATE TABLE IF NOT EXISTS reports (
    report_id TEXT PRIMARY KEY,
    issue_id TEXT NOT NULL REFERENCES issues(issue_id),
    run_id INTEGER NOT NULL REFERENCES runs(run_id),
    timestamp TEXT NOT NULL,
    release TEXT NOT NULL,
    user_id TEXT,
    device TEXT NOT NULL,
    crashed INTEGER NOT NULL,
    raw_trace TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_reports_issue ON reports(issue_id);
CREATE INDEX IF NOT EXISTS idx_reports_run ON reports(run_id);
CREATE INDEX IF NOT EXISTS idx_reports_run_issue ON reports(run_id, issue_id);
CREATE INDEX IF NOT EXISTS idx_issues_exc ON issues(root_exc);
"""


@dataclass(frozen=True)
class IngestResult:
    run_id: int
    filename: str
    added: int
    duplicates: int
    invalid: int
    new_issues: int
    invalid_reasons: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class RunRow:
    run_id: int
    filename: str
    added: int
    duplicates: int
    invalid: int


@dataclass(frozen=True)
class ReportRow:
    report_id: str
    run_id: int
    timestamp: str
    release: str
    user_id: str | None
    device: str
    crashed: bool
    raw_trace: str


@dataclass(frozen=True)
class IssueDetail:
    summary: IssueSummary
    reports: list[ReportRow]
    release_counts: list[tuple[str, int]] = field(default_factory=list)
    top_devices: list[tuple[str, int]] = field(default_factory=list)
    signatures: list[str] = field(default_factory=list)


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.executescript(SCHEMA)
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(issues)")}
    if "fallback_frames_json" not in cols:
        conn.execute("ALTER TABLE issues ADD COLUMN fallback_frames_json TEXT NOT NULL DEFAULT '[]'")
    return conn


def _release_sort_key(release: str) -> list[int | str]:
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", release)]


def reset_db(db_path: Path = DEFAULT_DB) -> None:
    for suffix in ("", "-wal", "-shm"):
        p = Path(f"{db_path}{suffix}")
        if p.exists():
            try:
                p.unlink()
            except PermissionError as exc:
                raise RuntimeError(f"Could not delete {p}. Close any program using it and try again.") from exc


def ingest_file(file_path: Path, db_path: Path = DEFAULT_DB) -> IngestResult:
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO runs (filename, added, duplicates, invalid) VALUES (?, 0, 0, 0)",
            (file_path.name,),
        )
        run_id = int(cur.lastrowid)

        # Cache lookups in memory for the duration of this single-file import.
        seen_reports = {row["report_id"] for row in conn.execute("SELECT report_id FROM reports")}
        sig_map = {row["sig_key"]: row["issue_id"] for row in conn.execute("SELECT sig_key, issue_id FROM signatures")}
        issues_by_exc: dict[str, list[tuple[str, str, str, tuple[str, ...], tuple[str, ...]]]] = defaultdict(list)
        issue_state: dict[str, dict] = {}
        max_seq = 0

        for row in conn.execute("SELECT * FROM issues"):
            iid = row["issue_id"]
            frames = tuple(json.loads(row["app_frames_json"]))
            fallback = tuple(json.loads(row["fallback_frames_json"]))
            issues_by_exc[row["root_exc"]].append((iid, row["root_exc"], row["norm_msg"], frames, fallback))
            issue_state[iid] = {
                "first_seen": row["first_seen"],
                "last_seen": row["last_seen"],
                "last_run": row["last_run"],
                "prev_run_seen": row["prev_run_seen"],
                "dirty": False,
            }
            if row["seq"] > max_seq:
                max_seq = row["seq"]

        added = 0
        duplicates = 0
        invalid = 0
        invalid_reasons: Counter[str] = Counter()
        new_issues = 0
        report_batch: list[tuple] = []

        for item in iter_reports(file_path):
            if isinstance(item, InvalidReport):
                invalid += 1
                invalid_reasons[item.reason.split(":", 1)[0]] += 1
                continue

            # Spec: only valid reports with an already-seen ID count as duplicates.
            if item.report_id in seen_reports:
                duplicates += 1
                continue
            seen_reports.add(item.report_id)

            fp = extract_fingerprint(item.trace)
            issue_id = sig_map.get(fp.exact_key)

            if issue_id is None:
                for cand_id, exc, msg, frames, fallback in issues_by_exc[fp.root_exc]:
                    if is_fuzzy_match(fp, exc, msg, frames, fallback):
                        issue_id = cand_id
                        sig_map[fp.exact_key] = cand_id
                        conn.execute(
                            "INSERT OR IGNORE INTO signatures (sig_key, issue_id) VALUES (?, ?)",
                            (fp.exact_key, cand_id),
                        )
                        break

            if issue_id is None:
                max_seq += 1
                new_issues += 1
                issue_id = f"ISS-{max_seq:03d}"
                conn.execute(
                    """
                    INSERT INTO issues (
                        issue_id, seq, title, root_exc, norm_msg, app_frames_json, fallback_frames_json,
                        example_trace, first_seen, last_seen, first_run, last_run, prev_run_seen
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                    """,
                    (
                        issue_id,
                        max_seq,
                        fp.title,
                        fp.root_exc,
                        fp.norm_message,
                        json.dumps(list(fp.app_frames)),
                        json.dumps(list(fp.fallback_frames)),
                        item.raw_trace,
                        item.timestamp,
                        item.timestamp,
                        run_id,
                        run_id,
                    ),
                )
                conn.execute(
                    "INSERT INTO signatures (sig_key, issue_id) VALUES (?, ?)",
                    (fp.exact_key, issue_id),
                )
                sig_map[fp.exact_key] = issue_id
                issues_by_exc[fp.root_exc].append(
                    (issue_id, fp.root_exc, fp.norm_message, fp.app_frames, fp.fallback_frames)
                )
                issue_state[issue_id] = {
                    "first_seen": item.timestamp,
                    "last_seen": item.timestamp,
                    "last_run": run_id,
                    "prev_run_seen": None,
                    "dirty": False,
                }
            else:
                st = issue_state[issue_id]
                if item.timestamp < st["first_seen"]:
                    st["first_seen"] = item.timestamp
                if item.timestamp > st["last_seen"]:
                    st["last_seen"] = item.timestamp
                if st["last_run"] != run_id:
                    st["prev_run_seen"] = st["last_run"]
                    st["last_run"] = run_id
                st["dirty"] = True

            report_batch.append(
                (
                    item.report_id,
                    issue_id,
                    run_id,
                    item.timestamp,
                    item.release,
                    item.user_id,
                    item.device,
                    1 if item.crashed else 0,
                    item.raw_trace,
                )
            )
            added += 1

        if report_batch:
            conn.executemany(
                """
                INSERT INTO reports (
                    report_id, issue_id, run_id, timestamp, release, user_id, device, crashed, raw_trace
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                report_batch,
            )

        for iid, st in issue_state.items():
            if st["dirty"]:
                conn.execute(
                    """
                    UPDATE issues
                    SET first_seen = ?, last_seen = ?, last_run = ?, prev_run_seen = ?
                    WHERE issue_id = ?
                    """,
                    (st["first_seen"], st["last_seen"], st["last_run"], st["prev_run_seen"], iid),
                )

        conn.execute(
            "UPDATE runs SET added = ?, duplicates = ?, invalid = ? WHERE run_id = ?",
            (added, duplicates, invalid, run_id),
        )
        conn.commit()
        return IngestResult(
            run_id=run_id,
            filename=file_path.name,
            added=added,
            duplicates=duplicates,
            invalid=invalid,
            new_issues=new_issues,
            invalid_reasons=dict(invalid_reasons.most_common()),
        )
    finally:
        conn.close()


def _make_summary(
    row: sqlite3.Row,
    tot: sqlite3.Row,
    cur: sqlite3.Row | None,
    releases: list[str],
    current_run: int,
) -> IssueSummary:
    status = assign_status(row["first_run"], row["last_run"], row["prev_run_seen"], current_run)
    cur_reports = int(cur["cur_reports"] or 0) if cur else 0
    crash_users = int(cur["crash_users"] or 0) if cur else 0
    nonfatal_users = int(cur["nonfatal_users"] or 0) if cur else 0
    userless_crashes = int(cur["userless_crashes"] or 0) if cur else 0
    userless_nonfatals = int(cur["userless_nonfatals"] or 0) if cur else 0

    return IssueSummary(
        issue_id=row["issue_id"],
        title=row["title"],
        status=status,
        report_count=int(tot["report_count"]),
        crash_count=int(tot["crash_count"]),
        nonfatal_count=int(tot["nonfatal_count"]),
        user_count=int(tot["user_count"]),
        first_seen=row["first_seen"],
        last_seen=row["last_seen"],
        releases=releases,
        example_trace=row["example_trace"],
        current_run_reports=cur_reports,
        current_run_crash_users=crash_users,
        current_run_nonfatal_users=nonfatal_users,
        current_run_userless_crashes=userless_crashes,
        current_run_userless_nonfatals=userless_nonfatals,
        last_run=int(row["last_run"]),
        score=score_issue(status, crash_users, nonfatal_users, userless_crashes, userless_nonfatals),
    )


def _build_summaries(conn: sqlite3.Connection, current_run: int) -> list[IssueSummary]:
    if current_run == 0:
        return []

    totals = {
        row["issue_id"]: row
        for row in conn.execute(
            """
            SELECT
                issue_id,
                COUNT(*) AS report_count,
                SUM(CASE WHEN crashed = 1 THEN 1 ELSE 0 END) AS crash_count,
                SUM(CASE WHEN crashed = 0 THEN 1 ELSE 0 END) AS nonfatal_count,
                COUNT(DISTINCT user_id) AS user_count
            FROM reports
            GROUP BY issue_id
            """
        )
    }

    releases_map: dict[str, list[str]] = defaultdict(list)
    for row in conn.execute("SELECT DISTINCT issue_id, release FROM reports"):
        releases_map[row["issue_id"]].append(row["release"])
    for rels in releases_map.values():
        rels.sort(key=_release_sort_key)

    current_stats = {
        row["issue_id"]: row
        for row in conn.execute(
            """
            SELECT
                issue_id,
                SUM(rep_cnt) AS cur_reports,
                SUM(CASE WHEN user_id IS NOT NULL AND has_crash = 1 THEN 1 ELSE 0 END) AS crash_users,
                SUM(CASE WHEN user_id IS NOT NULL AND has_crash = 0 THEN 1 ELSE 0 END) AS nonfatal_users,
                SUM(CASE WHEN user_id IS NULL THEN crash_cnt ELSE 0 END) AS userless_crashes,
                SUM(CASE WHEN user_id IS NULL THEN nonfatal_cnt ELSE 0 END) AS userless_nonfatals
            FROM (
                -- One row per (issue, user) avoids double-counting mixed-severity users without a slow correlated subquery.
                SELECT
                    issue_id,
                    user_id,
                    COUNT(*) AS rep_cnt,
                    MAX(crashed) AS has_crash,
                    SUM(CASE WHEN crashed = 1 THEN 1 ELSE 0 END) AS crash_cnt,
                    SUM(CASE WHEN crashed = 0 THEN 1 ELSE 0 END) AS nonfatal_cnt
                FROM reports
                WHERE run_id = ?
                GROUP BY issue_id, user_id
            )
            GROUP BY issue_id
            """,
            (current_run,),
        )
    }

    summaries: list[IssueSummary] = []
    for row in conn.execute("SELECT * FROM issues"):
        iid = row["issue_id"]
        tot = totals.get(iid)
        if tot is None:
            continue
        summaries.append(_make_summary(row, tot, current_stats.get(iid), releases_map[iid], current_run))
    return rank_issues(summaries)


def get_latest_run_id(db_path: Path = DEFAULT_DB) -> int:
    if not db_path.exists():
        return 0
    conn = _connect(db_path)
    try:
        row = conn.execute("SELECT MAX(run_id) AS max_id FROM runs").fetchone()
        return int(row["max_id"]) if row and row["max_id"] is not None else 0
    finally:
        conn.close()


def list_issues(db_path: Path = DEFAULT_DB) -> tuple[int, list[IssueSummary]]:
    if not db_path.exists():
        return 0, []
    conn = _connect(db_path)
    try:
        row = conn.execute("SELECT MAX(run_id) AS max_id FROM runs").fetchone()
        current_run = int(row["max_id"]) if row and row["max_id"] is not None else 0
        return current_run, _build_summaries(conn, current_run)
    finally:
        conn.close()


def list_runs(db_path: Path = DEFAULT_DB) -> list[RunRow]:
    if not db_path.exists():
        return []
    conn = _connect(db_path)
    try:
        return [
            RunRow(
                run_id=int(r["run_id"]),
                filename=r["filename"],
                added=int(r["added"]),
                duplicates=int(r["duplicates"]),
                invalid=int(r["invalid"]),
            )
            for r in conn.execute("SELECT * FROM runs ORDER BY run_id ASC")
        ]
    finally:
        conn.close()


def _build_single_summary(conn: sqlite3.Connection, issue_id: str, current_run: int) -> IssueSummary | None:
    row = conn.execute("SELECT * FROM issues WHERE issue_id = ?", (issue_id,)).fetchone()
    if row is None:
        return None

    tot = conn.execute(
        """
        SELECT
            COUNT(*) AS report_count,
            SUM(CASE WHEN crashed = 1 THEN 1 ELSE 0 END) AS crash_count,
            SUM(CASE WHEN crashed = 0 THEN 1 ELSE 0 END) AS nonfatal_count,
            COUNT(DISTINCT user_id) AS user_count
        FROM reports
        WHERE issue_id = ?
        """,
        (issue_id,),
    ).fetchone()
    if tot is None or int(tot["report_count"]) == 0:
        return None

    cur = conn.execute(
        """
        SELECT
            SUM(rep_cnt) AS cur_reports,
            SUM(CASE WHEN user_id IS NOT NULL AND has_crash = 1 THEN 1 ELSE 0 END) AS crash_users,
            SUM(CASE WHEN user_id IS NOT NULL AND has_crash = 0 THEN 1 ELSE 0 END) AS nonfatal_users,
            SUM(CASE WHEN user_id IS NULL THEN crash_cnt ELSE 0 END) AS userless_crashes,
            SUM(CASE WHEN user_id IS NULL THEN nonfatal_cnt ELSE 0 END) AS userless_nonfatals
        FROM (
            SELECT
                user_id,
                COUNT(*) AS rep_cnt,
                MAX(crashed) AS has_crash,
                SUM(CASE WHEN crashed = 1 THEN 1 ELSE 0 END) AS crash_cnt,
                SUM(CASE WHEN crashed = 0 THEN 1 ELSE 0 END) AS nonfatal_cnt
            FROM reports
            WHERE issue_id = ? AND run_id = ?
            GROUP BY user_id
        )
        """,
        (issue_id, current_run),
    ).fetchone()

    releases = sorted(
        [r["release"] for r in conn.execute("SELECT DISTINCT release FROM reports WHERE issue_id = ?", (issue_id,))],
        key=_release_sort_key,
    )
    return _make_summary(row, tot, cur, releases, current_run)


def get_issue_detail(issue_id: str, db_path: Path = DEFAULT_DB, limit: int | None = None) -> IssueDetail | None:
    if not db_path.exists():
        return None
    conn = _connect(db_path)
    try:
        row = conn.execute("SELECT MAX(run_id) AS max_id FROM runs").fetchone()
        current_run = int(row["max_id"]) if row and row["max_id"] is not None else 0
        summary = _build_single_summary(conn, issue_id, current_run)
        if summary is None:
            return None

        release_counts = sorted(
            [
                (r["release"], int(r["cnt"]))
                for r in conn.execute(
                    "SELECT release, COUNT(*) AS cnt FROM reports WHERE issue_id = ? GROUP BY release",
                    (issue_id,),
                )
            ],
            key=lambda pair: _release_sort_key(pair[0]),
        )
        top_devices = [
            (r["device"], int(r["cnt"]))
            for r in conn.execute(
                """
                SELECT device, COUNT(*) AS cnt
                FROM reports
                WHERE issue_id = ?
                GROUP BY device
                ORDER BY cnt DESC, device ASC
                LIMIT 5
                """,
                (issue_id,),
            )
        ]
        signatures = [
            r["sig_key"]
            for r in conn.execute("SELECT sig_key FROM signatures WHERE issue_id = ? ORDER BY rowid ASC", (issue_id,))
        ]

        sql = "SELECT * FROM reports WHERE issue_id = ? ORDER BY timestamp DESC, report_id ASC"
        params: tuple = (issue_id,)
        if limit is not None:
            sql += " LIMIT ?"
            params = (issue_id, limit)

        reports = [
            ReportRow(
                report_id=r["report_id"],
                run_id=int(r["run_id"]),
                timestamp=r["timestamp"],
                release=r["release"],
                user_id=r["user_id"],
                device=r["device"],
                crashed=bool(r["crashed"]),
                raw_trace=r["raw_trace"],
            )
            for r in conn.execute(sql, params)
        ]
        return IssueDetail(
            summary=summary,
            reports=reports,
            release_counts=release_counts,
            top_devices=top_devices,
            signatures=signatures,
        )
    finally:
        conn.close()


def _format_sig_label(sig_key: str) -> str:
    if sig_key.startswith("fw|"):
        parts = sig_key.split("|", 3)
        if len(parts) == 4:
            exc = parts[1].rsplit(".", 1)[-1]
            frames = " -> ".join(parts[3].split(" > ")[:3])
            return f"{exc}: {parts[2][:40]} | {frames}" if frames else f"{exc}: {parts[2][:60]}"
        return sig_key
    parts = sig_key.split("|", 2)
    if len(parts) < 3:
        return sig_key
    frames = [_short_frame(f) for f in parts[2].split(" > ")]
    return " -> ".join(frames[:3])


def build_report_payload(db_path: Path = DEFAULT_DB, sample_limit: int = 20) -> dict:
    """Build a JSON-serializable snapshot of the current database for the HTML report."""
    if not db_path.exists():
        return {"runId": 0, "runs": [], "issues": [], "totalIssues": 0, "totalReports": 0, "totalDups": 0, "totalInvalid": 0, "statusCounts": {"new": 0, "ongoing": 0, "back": 0, "quiet": 0}}

    conn = _connect(db_path)
    try:
        row = conn.execute("SELECT MAX(run_id) AS max_id FROM runs").fetchone()
        current_run = int(row["max_id"]) if row and row["max_id"] is not None else 0
        runs = [
            {
                "id": int(r["run_id"]),
                "file": r["filename"],
                "added": int(r["added"]),
                "dup": int(r["duplicates"]),
                "invalid": int(r["invalid"]),
            }
            for r in conn.execute("SELECT * FROM runs ORDER BY run_id ASC")
        ]
        summaries = _build_summaries(conn, current_run)

        rel_counts_map: dict[str, list[tuple[str, int]]] = defaultdict(list)
        for r in conn.execute("SELECT issue_id, release, COUNT(*) AS cnt FROM reports GROUP BY issue_id, release"):
            rel_counts_map[r["issue_id"]].append((r["release"], int(r["cnt"])))
        for vals in rel_counts_map.values():
            vals.sort(key=lambda pair: _release_sort_key(pair[0]))

        dev_counts_map: dict[str, list[tuple[str, int]]] = defaultdict(list)
        for r in conn.execute("SELECT issue_id, device, COUNT(*) AS cnt FROM reports GROUP BY issue_id, device"):
            dev_counts_map[r["issue_id"]].append((r["device"], int(r["cnt"])))
        for vals in dev_counts_map.values():
            vals.sort(key=lambda pair: (-pair[1], pair[0]))

        sigs_map: dict[str, list[str]] = defaultdict(list)
        for r in conn.execute("SELECT issue_id, sig_key FROM signatures ORDER BY rowid ASC"):
            sigs_map[r["issue_id"]].append(_format_sig_label(r["sig_key"]))

        weekly_map: dict[str, dict[int, int]] = defaultdict(dict)
        for r in conn.execute("SELECT issue_id, run_id, COUNT(*) AS cnt FROM reports GROUP BY issue_id, run_id"):
            weekly_map[r["issue_id"]][int(r["run_id"])] = int(r["cnt"])
        all_run_ids = [r["id"] for r in runs]

        issues_out = []
        status_counts = {"new": 0, "ongoing": 0, "back": 0, "quiet": 0}
        for s in summaries:
            status_counts[s.status] = status_counts.get(s.status, 0) + 1
            trace_lines = []
            for line in s.example_trace.splitlines():
                m = FRAME_RE.match(line)
                trace_lines.append({"text": line, "app": bool(m and _is_app_frame(m.group(1)))})

            samples = [
                {
                    "id": r["report_id"],
                    "ts": r["timestamp"],
                    "rel": r["release"],
                    "user": r["user_id"] or "<no user>",
                    "dev": r["device"],
                    "crash": bool(r["crashed"]),
                }
                for r in conn.execute(
                    "SELECT report_id, timestamp, release, user_id, device, crashed FROM reports WHERE issue_id = ? ORDER BY timestamp DESC, report_id ASC LIMIT ?",
                    (s.issue_id, sample_limit),
                )
            ]

            issues_out.append(
                {
                    "id": s.issue_id,
                    "title": s.title,
                    "status": s.status,
                    "reports": s.report_count,
                    "crashes": s.crash_count,
                    "caught": s.nonfatal_count,
                    "users": s.user_count,
                    "score": round(s.score, 1),
                    "curReports": s.current_run_reports,
                    "firstSeen": s.first_seen,
                    "lastSeen": s.last_seen,
                    "releases": [[rel, cnt] for rel, cnt in rel_counts_map[s.issue_id]],
                    "devices": [[dev, cnt] for dev, cnt in dev_counts_map[s.issue_id][:5]],
                    "sigs": sigs_map[s.issue_id],
                    "weekly": [[rid, weekly_map[s.issue_id].get(rid, 0)] for rid in all_run_ids],
                    "trace": trace_lines,
                    "samples": samples,
                }
            )

        return {
            "runId": current_run,
            "runs": runs,
            "issues": issues_out,
            "totalIssues": len(issues_out),
            "totalReports": sum(r["added"] for r in runs),
            "totalDups": sum(r["dup"] for r in runs),
            "totalInvalid": sum(r["invalid"] for r in runs),
            "statusCounts": status_counts,
        }
    finally:
        conn.close()
