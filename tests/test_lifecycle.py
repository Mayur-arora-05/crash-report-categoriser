from categoriser.store import get_issue_detail, ingest_file, list_issues, reset_db


def _report(rid, ts, release, user, trace, crashed="yes"):
    user_line = f"user: {user}\n" if user else ""
    return (
        f"=== report {rid} ===\n"
        f"time: {ts}\n"
        f"release: {release}\n"
        f"{user_line}"
        f"device: Pixel 8 (Android 15)\n"
        f"crashed: {crashed}\n\n"
        f"{trace}\n\n"
    )


TRACE_A = (
    "java.lang.IllegalArgumentException: Cannot round NaN value.\n"
    "\tat com.acme.app.MoodChart.drawAverage(MoodChart.kt:102)"
)
TRACE_B = (
    "java.net.SocketTimeoutException: timeout\n"
    "\tat com.acme.app.SyncClient.push(SyncClient.kt:88)"
)


def _statuses(db):
    _, issues = list_issues(db)
    return {i.issue_id: i.status for i in issues}


def test_appendix_lifecycle_and_stable_ids(tmp_path):
    db = tmp_path / "state.db"
    w1 = tmp_path / "w1.txt"
    w2 = tmp_path / "w2.txt"
    w3 = tmp_path / "w3.txt"
    w4 = tmp_path / "w4.txt"

    w1.write_text(_report("r_01", "2026-11-01T10:00:00Z", "1.0", "u_1", TRACE_A))
    w2.write_text(
        _report("r_02", "2026-11-08T10:00:00Z", "1.1", "u_2", TRACE_A)
        + _report("r_03", "2026-11-09T10:00:00Z", "1.1", "u_3", TRACE_B)
    )
    w3.write_text(_report("r_04", "2026-11-15T10:00:00Z", "1.2", "u_3", TRACE_B))
    w4.write_text(_report("r_05", "2026-11-22T10:00:00Z", "1.2", None, TRACE_A))

    ingest_file(w1, db)
    assert _statuses(db) == {"ISS-001": "new"}

    ingest_file(w2, db)
    assert _statuses(db) == {"ISS-001": "ongoing", "ISS-002": "new"}

    ingest_file(w3, db)
    assert _statuses(db) == {"ISS-001": "quiet", "ISS-002": "ongoing"}

    ingest_file(w4, db)
    assert _statuses(db) == {"ISS-001": "back", "ISS-002": "quiet"}

    # Cumulative stats check: r_05 has no user, so reports=3 and users=2 (u_1, u_2).
    detail = get_issue_detail("ISS-001", db)
    assert detail is not None
    assert detail.summary.report_count == 3
    assert detail.summary.user_count == 2
    assert detail.summary.first_seen == "2026-11-01T10:00:00Z"
    assert detail.summary.last_seen == "2026-11-22T10:00:00Z"
    assert detail.summary.releases == ["1.0", "1.1", "1.2"]
    assert [r.report_id for r in detail.reports] == ["r_05", "r_02", "r_01"]


def test_duplicates_and_invalid_reports_do_not_corrupt_counts(tmp_path):
    db = tmp_path / "state.db"
    w1 = tmp_path / "w1.txt"
    w2 = tmp_path / "w2.txt"

    invalid_block = (
        "=== report r_inv ===\n"
        "time: not-a-date\n"
        "release: 1.0\n"
        "device: Pixel 8\n"
        "crashed: yes\n\n"
        f"{TRACE_A}\n\n"
    )
    w1.write_text(
        invalid_block
        + _report("r_01", "2026-11-01T10:00:00Z", "1.0", "u_1", TRACE_A)
        + _report("r_01", "2026-11-01T10:00:00Z", "1.0", "u_1", TRACE_A)
    )
    res1 = ingest_file(w1, db)
    assert res1.added == 1
    assert res1.duplicates == 1
    assert res1.invalid == 1

    # r_inv was invalid in w1, so a valid r_inv in w2 should be added (not treated as a duplicate).
    w2.write_text(
        _report("r_01", "2026-11-08T10:00:00Z", "1.0", "u_1", TRACE_A)
        + _report("r_inv", "2026-11-08T11:00:00Z", "1.0", "u_2", TRACE_A)
    )
    res2 = ingest_file(w2, db)
    assert res2.added == 1
    assert res2.duplicates == 1
    assert res2.invalid == 0


def test_reset_clears_state(tmp_path):
    db = tmp_path / "state.db"
    w1 = tmp_path / "w1.txt"
    w1.write_text(_report("r_01", "2026-11-01T10:00:00Z", "1.0", "u_1", TRACE_A))

    ingest_file(w1, db)
    assert list_issues(db)[0] == 1

    reset_db(db)
    run_id, issues = list_issues(db)
    assert run_id == 0
    assert issues == []

    # After reset, r_01 is accepted again as a fresh report.
    res = ingest_file(w1, db)
    assert res.added == 1
    assert res.duplicates == 0


def test_releases_sort_naturally(tmp_path):
    db = tmp_path / "state.db"
    w1 = tmp_path / "w1.txt"
    w1.write_text(
        _report("r_1", "2026-11-01T10:00:00Z", "4.10.0", "u_1", TRACE_A)
        + _report("r_2", "2026-11-01T11:00:00Z", "4.2.0", "u_2", TRACE_A)
        + _report("r_3", "2026-11-01T12:00:00Z", "4.1.0", "u_3", TRACE_A)
    )
    ingest_file(w1, db)
    _, issues = list_issues(db)
    assert issues[0].releases == ["4.1.0", "4.2.0", "4.10.0"]


def test_mixed_severity_same_user_is_not_double_counted(tmp_path):
    db = tmp_path / "mixed.db"
    w1 = tmp_path / "w1.txt"
    w1.write_text(
        _report("r_crash", "2026-11-01T10:00:00Z", "1.0", "u_1", TRACE_A, crashed="yes")
        + _report("r_caught", "2026-11-01T11:00:00Z", "1.0", "u_1", TRACE_A, crashed="no")
    )
    ingest_file(w1, db)
    _, issues = list_issues(db)
    assert issues[0].user_count == 1
    assert issues[0].score == 3.0


