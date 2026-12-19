from dataclasses import dataclass
import math
import re

_ISSUE_NUM_RE = re.compile(r"^ISS-(\d+)$")

# Fatal crashes hurt users more than caught errors.
CRASH_USER_WEIGHT = 3.0
NONFATAL_USER_WEIGHT = 1.0
USERLESS_CRASH_WEIGHT = 0.5
USERLESS_NONFATAL_WEIGHT = 0.2


@dataclass(frozen=True)
class IssueSummary:
    issue_id: str
    title: str
    status: str
    report_count: int
    crash_count: int
    nonfatal_count: int
    user_count: int
    first_seen: str
    last_seen: str
    releases: list[str]
    example_trace: str
    current_run_reports: int
    current_run_crash_users: int
    current_run_nonfatal_users: int
    current_run_userless_crashes: int
    current_run_userless_nonfatals: int
    last_run: int
    score: float


def assign_status(first_run: int, last_run: int, prev_run_seen: int | None, current_run: int) -> str:
    if last_run < current_run:
        return "quiet"
    if first_run == current_run:
        return "new"
    if prev_run_seen == current_run - 1:
        return "ongoing"
    return "back"


def score_issue(
    status: str,
    crash_users: int,
    nonfatal_users: int,
    userless_crashes: int,
    userless_nonfatals: int,
) -> float:
    if status == "quiet":
        return 0.0
    # Dampen anonymous reports so a single retry-looping device missing user IDs cannot outweigh real users.
    return (
        crash_users * CRASH_USER_WEIGHT
        + nonfatal_users * NONFATAL_USER_WEIGHT
        + math.sqrt(userless_crashes) * USERLESS_CRASH_WEIGHT
        + math.sqrt(userless_nonfatals) * USERLESS_NONFATAL_WEIGHT
    )


def _issue_sort_key(issue_id: str) -> tuple[int, int, str]:
    m = _ISSUE_NUM_RE.match(issue_id)
    if m:
        return (0, -int(m.group(1)), "")
    return (1, 0, issue_id)


def rank_issues(issues: list[IssueSummary]) -> list[IssueSummary]:
    """Order active issues hurting the most people right now ahead of quiet issues."""
    return sorted(
        issues,
        key=lambda x: (
            x.status != "quiet",
            x.score,
            x.current_run_reports,
            x.last_run,
            x.user_count,
            x.report_count,
            # Tie-break numerically ascending by issue_id so ISS-999 comes before ISS-1000.
            _issue_sort_key(x.issue_id),
        ),
        reverse=True,
    )
