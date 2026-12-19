import argparse
from collections import Counter
from pathlib import Path
import sys

from categoriser.html_report import write_html_report
from categoriser.ranking import IssueSummary
from categoriser.store import (
    DEFAULT_DB,
    _format_sig_label,
    build_report_payload,
    get_issue_detail,
    ingest_file,
    list_issues,
    list_runs,
    reset_db,
)

_ANSI = {
    "bold": "\033[1m",
    "dim": "\033[2m",
    "green": "\033[32m",
    "cyan": "\033[36m",
    "yellow": "\033[33m",
    "red": "\033[31m",
    "reset": "\033[0m",
}
_STATUS_COLOR = {"new": "green", "ongoing": "cyan", "back": "yellow", "quiet": "dim"}


def _color(text: str, style: str, enabled: bool) -> str:
    if not enabled or style not in _ANSI:
        return text
    return f"{_ANSI[style]}{text}{_ANSI['reset']}"


def _use_color(args: argparse.Namespace) -> bool:
    return (not getattr(args, "no_color", False)) and sys.stdout.isatty()


def _print_issues(
    issues: list[IssueSummary],
    top: int | None = None,
    show_traces: bool = True,
    color: bool = False,
) -> None:
    if not issues:
        print("No issues recorded yet.")
        return

    status_counts = Counter(i.status for i in issues)
    print(
        f"Issues: {len(issues)} total "
        f"(new={_color(str(status_counts['new']), 'green', color)}, "
        f"ongoing={_color(str(status_counts['ongoing']), 'cyan', color)}, "
        f"back={_color(str(status_counts['back']), 'yellow', color)}, "
        f"quiet={_color(str(status_counts['quiet']), 'dim', color)})"
    )
    print("-" * 96)

    shown = issues[:top] if top else issues
    for rank, issue in enumerate(shown, start=1):
        releases = ", ".join(issue.releases)
        tag = _color(f"{issue.status:<7}", _STATUS_COLOR.get(issue.status, ""), color)
        iid = _color(f"[{issue.issue_id}]", "bold", color)
        print(f"{rank:>2}. {iid} ({tag}) {issue.title}")
        print(
            f"    reports={issue.report_count}  users={issue.user_count}  "
            f"score={issue.score:.1f} (this week: {issue.current_run_reports} reports)  "
            f"releases=[{releases}]"
        )
        print(f"    first={issue.first_seen}  last={issue.last_seen}")
        if show_traces:
            preview = issue.example_trace.splitlines()[:2]
            for line in preview:
                print(_color(f"    | {line.strip()[:110]}", "dim", color))

    if top and len(issues) > top:
        print(f"\n... showing top {top} of {len(issues)} issues (use --top 0 or 'issues' to see all).")


def _cmd_ingest(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.is_file():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 1

    color = _use_color(args)
    db = Path(args.db)
    result = ingest_file(path, db)
    print(_color(f"=== Processed {result.filename} (run #{result.run_id}) ===", "bold", color))
    invalid_part = f"Invalid: {result.invalid}"
    if result.invalid_reasons:
        details = ", ".join(f"{k}: {v}" for k, v in result.invalid_reasons.items())
        invalid_part += f" ({details})"
    if result.invalid > 0:
        invalid_part = _color(invalid_part, "yellow", color)
    print(
        f"Added: {result.added} | Duplicates: {result.duplicates} | "
        f"{invalid_part} | New issues: {result.new_issues}\n"
    )
    if result.added == 0 and result.duplicates > 0:
        print(
            "Warning: no new reports were added (all valid reports were duplicates). "
            "Existing issues are now marked 'quiet' for this run.",
            file=sys.stderr,
        )
    _, issues = list_issues(db)
    top = args.top if args.top and args.top > 0 else None
    _print_issues(issues, top=top, show_traces=not args.compact, color=color)
    return 0


def _cmd_issues(args: argparse.Namespace) -> int:
    color = _use_color(args)
    run_id, issues = list_issues(Path(args.db))
    if run_id == 0:
        print("No files ingested yet. Run: python -m categoriser ingest <file>")
        return 0
    if args.status:
        issues = [i for i in issues if i.status == args.status]
        print(_color(f"=== Issue list after run #{run_id} (status={args.status}) ===", "bold", color))
    else:
        print(_color(f"=== Issue list after run #{run_id} ===", "bold", color))
    top = args.top if args.top and args.top > 0 else None
    _print_issues(issues, top=top, show_traces=not args.compact, color=color)
    return 0


def _cmd_runs(args: argparse.Namespace) -> int:
    runs = list_runs(Path(args.db))
    if not runs:
        print("No files ingested yet.")
        return 0
    print("=== Ingestion history ===")
    for r in runs:
        print(f"  run #{r.run_id:<2} | {r.filename:<24} | added={r.added:<5} dup={r.duplicates:<4} invalid={r.invalid}")
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    payload = build_report_payload(Path(args.db), sample_limit=args.samples)
    out_path = Path(args.out)
    try:
        size_bytes = write_html_report(payload, out_path)
    except OSError as exc:
        print(f"Error: could not write report to {out_path}: {exc}", file=sys.stderr)
        return 1
    print(f"Exported {payload['totalIssues']} issues to {out_path} ({size_bytes / 1024:.1f} KB).")
    return 0


def _cmd_show(args: argparse.Namespace) -> int:
    limit = args.limit if args.limit and args.limit > 0 else None
    issue_id = args.issue_id.upper()
    detail = get_issue_detail(issue_id, Path(args.db), limit=limit)
    if detail is None:
        print(f"Error: issue not found: {args.issue_id}", file=sys.stderr)
        return 1

    s = detail.summary
    print(f"=== {s.issue_id}: {s.title} ===")
    print(f"Status     : {s.status}")
    print(f"Reports    : {s.report_count} (crashes: {s.crash_count}, caught: {s.nonfatal_count}, this week: {s.current_run_reports})")
    print(f"Users      : {s.user_count} | Priority score: {s.score:.1f}")
    print(f"First seen : {s.first_seen}")
    print(f"Last seen  : {s.last_seen}")
    if detail.release_counts:
        rel_text = ", ".join(f"{rel}: {cnt}" for rel, cnt in detail.release_counts)
        print(f"By release : {rel_text}")
    if detail.top_devices:
        dev_text = ", ".join(f"{dev} ({cnt})" for dev, cnt in detail.top_devices)
        print(f"Top devices: {dev_text}")
    if len(detail.signatures) > 1:
        print(f"Grouped signatures ({len(detail.signatures)} merged):")
        for sig in detail.signatures:
            print(f"  - {_format_sig_label(sig)}")
    print("\nExample stack trace:")
    print(s.example_trace)

    print(f"\nAssociated reports ({len(detail.reports)} shown of {s.report_count}):")
    print("-" * 96)
    for r in detail.reports:
        user = r.user_id or "<no user>"
        crash = "crash" if r.crashed else "caught"
        print(f"  {r.report_id} | run={r.run_id} | {r.timestamp} | {r.release} | {user} | {r.device} | {crash}")
        if args.traces:
            for line in r.raw_trace.splitlines():
                print(f"    {line}")
    return 0


def _cmd_reset(args: argparse.Namespace) -> int:
    try:
        reset_db(Path(args.db))
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"State cleared ({args.db}).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="categoriser",
        description="Group mobile crash reports into issues and track them across weekly files.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Process a weekly report file and display issues.")
    p_ingest.add_argument("file", help="Path to weekly crash report file.")
    p_ingest.add_argument("--db", default=str(DEFAULT_DB), help="SQLite state file path (default: state.db).")
    p_ingest.add_argument("--top", type=int, default=0, help="Show only the top N issues (0 = all).")
    p_ingest.add_argument("--compact", action="store_true", help="Hide example stack trace previews.")
    p_ingest.add_argument("--no-color", action="store_true", help="Disable ANSI terminal colors.")
    p_ingest.set_defaults(func=_cmd_ingest)

    p_issues = sub.add_parser("issues", help="Show the current ranked issue list.")
    p_issues.add_argument("--db", default=str(DEFAULT_DB), help="SQLite state file path (default: state.db).")
    p_issues.add_argument("--status", choices=("new", "ongoing", "back", "quiet"), help="Filter by issue status.")
    p_issues.add_argument("--top", type=int, default=0, help="Show only the top N issues (0 = all).")
    p_issues.add_argument("--compact", action="store_true", help="Hide example stack trace previews.")
    p_issues.add_argument("--no-color", action="store_true", help="Disable ANSI terminal colors.")
    p_issues.set_defaults(func=_cmd_issues)

    p_runs = sub.add_parser("runs", help="Show history of ingested weekly files.")
    p_runs.add_argument("--db", default=str(DEFAULT_DB), help="SQLite state file path (default: state.db).")
    p_runs.set_defaults(func=_cmd_runs)

    p_export = sub.add_parser("export", help="Export an offline interactive HTML dashboard.")
    p_export.add_argument("--db", default=str(DEFAULT_DB), help="SQLite state file path (default: state.db).")
    p_export.add_argument("--out", default="report.html", help="Output HTML file path (default: report.html).")
    p_export.add_argument("--samples", type=int, default=20, help="Recent reports embedded per issue.")
    p_export.set_defaults(func=_cmd_export)

    p_show = sub.add_parser("show", help="Show full details and all reports for one issue.")
    p_show.add_argument("issue_id", help="Issue ID (e.g. ISS-001).")
    p_show.add_argument("--db", default=str(DEFAULT_DB), help="SQLite state file path (default: state.db).")
    p_show.add_argument("--limit", type=int, default=0, help="Limit number of reports printed (0 = all).")
    p_show.add_argument("--traces", action="store_true", help="Include the full stack trace of each report.")
    p_show.set_defaults(func=_cmd_show)

    p_reset = sub.add_parser("reset", help="Clear all stored state and start fresh.")
    p_reset.add_argument("--db", default=str(DEFAULT_DB), help="SQLite state file path (default: state.db).")
    p_reset.set_defaults(func=_cmd_reset)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
