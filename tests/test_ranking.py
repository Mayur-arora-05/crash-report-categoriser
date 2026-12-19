from categoriser.ranking import IssueSummary, assign_status, rank_issues, score_issue


def _make(issue_id, status, crash_users, nonfatal_users, userless_crashes=0, cur_reports=10, last_run=2):
    return IssueSummary(
        issue_id=issue_id,
        title=issue_id,
        status=status,
        report_count=cur_reports,
        crash_count=cur_reports,
        nonfatal_count=0,
        user_count=crash_users + nonfatal_users,
        first_seen="2026-11-01T00:00:00Z",
        last_seen="2026-11-08T00:00:00Z",
        releases=["1.0"],
        example_trace="trace",
        current_run_reports=cur_reports,
        current_run_crash_users=crash_users,
        current_run_nonfatal_users=nonfatal_users,
        current_run_userless_crashes=userless_crashes,
        current_run_userless_nonfatals=0,
        last_run=last_run,
        score=score_issue(status, crash_users, nonfatal_users, userless_crashes, 0),
    )


def test_assign_status_covers_all_states():
    assert assign_status(first_run=3, last_run=3, prev_run_seen=None, current_run=3) == "new"
    assert assign_status(first_run=1, last_run=3, prev_run_seen=2, current_run=3) == "ongoing"
    assert assign_status(first_run=1, last_run=3, prev_run_seen=1, current_run=3) == "back"
    assert assign_status(first_run=1, last_run=2, prev_run_seen=1, current_run=3) == "quiet"


def test_active_issues_rank_before_quiet_and_crashes_outweigh_caught():
    quiet_huge = _make("ISS-001", "quiet", crash_users=500, nonfatal_users=0, cur_reports=0, last_run=1)
    caught_many = _make("ISS-002", "ongoing", crash_users=0, nonfatal_users=20, cur_reports=25)
    crash_ten = _make("ISS-003", "new", crash_users=10, nonfatal_users=0, cur_reports=10)
    crash_tie = _make("ISS-004", "ongoing", crash_users=10, nonfatal_users=0, cur_reports=10)

    ranked = rank_issues([quiet_huge, caught_many, crash_tie, crash_ten])
    assert [i.issue_id for i in ranked] == ["ISS-003", "ISS-004", "ISS-002", "ISS-001"]


def test_userless_retry_loop_is_dampened():
    # 100 anonymous crashes score sqrt(100) * 0.5 = 5.0, losing to 5 real crashing users (15.0).
    anon_loop = _make("ISS-001", "ongoing", crash_users=0, nonfatal_users=0, userless_crashes=100, cur_reports=100)
    real_users = _make("ISS-002", "ongoing", crash_users=5, nonfatal_users=0, cur_reports=5)
    assert anon_loop.score < real_users.score
    assert [i.issue_id for i in rank_issues([anon_loop, real_users])] == ["ISS-002", "ISS-001"]


def test_numeric_issue_id_tie_break():
    i9 = _make("ISS-9", "ongoing", crash_users=5, nonfatal_users=0, cur_reports=5)
    i10 = _make("ISS-10", "ongoing", crash_users=5, nonfatal_users=0, cur_reports=5)
    i999 = _make("ISS-999", "ongoing", crash_users=5, nonfatal_users=0, cur_reports=5)
    i1000 = _make("ISS-1000", "ongoing", crash_users=5, nonfatal_users=0, cur_reports=5)
    assert [i.issue_id for i in rank_issues([i1000, i10, i999, i9])] == ["ISS-9", "ISS-10", "ISS-999", "ISS-1000"]

