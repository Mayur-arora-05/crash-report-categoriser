from categoriser.parser import InvalidReport, Report, iter_reports


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_valid_report_and_optional_user(tmp_path):
    p = _write(
        tmp_path,
        "w1.txt",
        """=== report r_1 ===
time: 2026-11-02T09:23:00Z
release: 1.0.0
user: u_1
device: Pixel 8 (Android 15)
crashed: yes

java.lang.NullPointerException: boom
\tat com.acme.app.Home.load(Home.kt:12)

=== report r_2 ===
time: 2026-11-02T10:00:00Z
release: 1.0.0
device: Pixel 7 (Android 14)
crashed: no

java.lang.IllegalStateException: bad state
\tat com.acme.app.Home.save(Home.kt:30)
""",
    )
    items = list(iter_reports(p))
    assert len(items) == 2
    assert isinstance(items[0], Report)
    assert items[0].user_id == "u_1"
    assert items[0].crashed is True
    assert isinstance(items[1], Report)
    assert items[1].user_id is None
    assert items[1].crashed is False


def test_invalid_reports_are_rejected_without_crashing(tmp_path):
    p = _write(
        tmp_path,
        "messy.txt",
        """stray preamble line

=== report bad_time ===
time: yesterday
release: 1.0.0
device: Pixel 8
crashed: yes

java.lang.RuntimeException: oops
\tat com.acme.app.Main.run(Main.kt:10)

=== report trunc_time ===
time: 2026-11-02T09:
release: 1.0.0
device: Pixel 8
crashed: yes

java.lang.RuntimeException: oops
\tat com.acme.app.Main.run(Main.kt:10)

=== report bad_header ===
time: 2026-11-02T09:23:00Z
devic

java.lang.RuntimeException: oops

=== report no_trace ===
time: 2026-11-02T09:23:00Z
release: 1.0.0
device: Pixel 8
crashed: yes

=== report bad_crashed ===
time: 2026-11-02T09:23:00Z
release: 1.0.0
device: Pixel 8
crashed: maybe

java.lang.RuntimeException: oops
""",
    )
    items = list(iter_reports(p))
    assert all(isinstance(x, InvalidReport) for x in items)
    assert [x.report_id for x in items] == [
        "bad_time",
        "trunc_time",
        "bad_header",
        "no_trace",
        "bad_crashed",
    ]


def test_blank_line_inside_stack_trace_is_preserved(tmp_path):
    p = _write(
        tmp_path,
        "blank.txt",
        """=== report r_blank ===
time: 2026-11-02T09:23:00Z
release: 1.0.0
device: Pixel 8
crashed: yes

java.lang.RuntimeException: outer
\tat com.acme.app.A.run(A.kt:1)

Caused by: java.lang.NullPointerException: inner
\tat com.acme.app.B.go(B.kt:9)
""",
    )
    items = list(iter_reports(p))
    assert len(items) == 1
    assert isinstance(items[0], Report)
    assert any("Caused by:" in line for line in items[0].trace)
    assert len(items[0].trace) == 4


def test_empty_report_id_header_does_not_bleed_into_previous_report(tmp_path):
    p = _write(
        tmp_path,
        "empty_id.txt",
        """=== report r_ok ===
time: 2026-11-02T09:23:00Z
release: 1.0.0
device: Pixel 8
crashed: yes

java.lang.NullPointerException: real
\tat com.acme.app.A.run(A.kt:1)
=== report  ===
time: 2026-11-02T10:00:00Z
release: 1.0.0
device: Pixel 8
crashed: yes

java.lang.RuntimeException: leaked
\tat com.acme.app.B.run(B.kt:2)
=== report ===
time: 2026-11-02T11:00:00Z
release: 1.0.0
device: Pixel 8
crashed: yes

java.lang.RuntimeException: also leaked
\tat com.acme.app.C.run(C.kt:3)
""",
    )
    items = list(iter_reports(p))
    assert len(items) == 3
    assert isinstance(items[0], Report)
    assert len(items[0].trace) == 2
    assert isinstance(items[1], InvalidReport)
    assert items[1].reason == "missing report id"
    assert isinstance(items[2], InvalidReport)
    assert items[2].reason == "missing report id"


def test_lowercase_z_and_timezone_offset_normalize_to_utc(tmp_path):
    p = _write(
        tmp_path,
        "tz.txt",
        """=== report r_1 ===
time: 2026-11-02T09:23:00z
release: 1.0.0
device: Pixel 8
crashed: yes

java.lang.RuntimeException: boom
\tat com.acme.app.A.run(A.kt:1)

=== report r_2 ===
time: 2026-11-02T14:53:00+05:30
release: 1.0.0
device: Pixel 8
crashed: yes

java.lang.RuntimeException: boom
\tat com.acme.app.A.run(A.kt:1)
""",
    )
    items = list(iter_reports(p))
    assert all(isinstance(x, Report) for x in items)
    assert items[0].timestamp == "2026-11-02T09:23:00Z"
    assert items[1].timestamp == "2026-11-02T09:23:00Z"


