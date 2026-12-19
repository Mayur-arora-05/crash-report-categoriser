from categoriser.cli import main as cli_main
from categoriser.parser import InvalidReport, Report, iter_reports
from categoriser.store import get_issue_detail, ingest_file, list_issues


def _block(rid, ts, release, user, trace, crashed="yes"):
    user_line = f"user: {user}\n" if user else ""
    return (
        f"=== report {rid} ===\n"
        f"time: {ts}\n"
        f"release: {release}\n"
        f"{user_line}"
        f"device: Galaxy S24 (Android 15)\n"
        f"crashed: {crashed}\n\n"
        f"{trace}\n\n"
    )


def test_bom_crlf_leading_blank_and_duplicate_header(tmp_path):
    p = tmp_path / "bom.txt"
    content = (
        "\ufeff=== report r_1 ===\r\n"
        "\r\n"
        "time: 2026-12-01T10:00:00Z\r\n"
        "release: 2.0.0\r\n"
        "device: Pixel 8\r\n"
        "crashed: yes\r\n"
        "\r\n"
        "java.lang.NullPointerException: boom\r\n"
        "\tat com.acme.shop.Cart.add(Cart.kt:12)\r\n"
        "\r\n"
        "=== report r_dup_hdr ===\r\n"
        "time: 2026-12-01T10:00:00Z\r\n"
        "time: 2026-12-01T11:00:00Z\r\n"
        "release: 2.0.0\r\n"
        "device: Pixel 8\r\n"
        "crashed: yes\r\n"
        "\r\n"
        "java.lang.NullPointerException: boom\r\n"
    )
    p.write_bytes(content.encode("utf-8"))
    items = list(iter_reports(p))
    assert len(items) == 2
    assert isinstance(items[0], Report) and items[0].report_id == "r_1"
    assert isinstance(items[1], InvalidReport) and "duplicate header" in items[1].reason


def test_other_app_end_to_end_lifecycle_and_moved_package(tmp_path, capsys):
    db = tmp_path / "shop.db"

    nested_v1 = (
        "java.lang.RuntimeException: checkout failed\n"
        "\tat com.acme.shop.ui.CheckoutActivity.pay(CheckoutActivity.kt:80)\n"
        "Caused by: java.lang.IllegalStateException: tax error\n"
        "\tat com.acme.shop.old.TaxCalc.compute(TaxCalc.kt:21)\n"
        "\tat com.acme.shop.cart.CheckoutService.submit(CheckoutService.kt:55)\n"
        "Caused by: java.lang.NullPointerException\n"
        "\tat com.acme.shop.old.TaxCalc.compute(TaxCalc.kt:19)\n"
        "\tat com.acme.shop.cart.CheckoutService.submit(CheckoutService.kt:55)"
    )
    # Same class.method moved from com.acme.shop.old -> com.acme.shop.pricing with empty NPE message.
    nested_v2 = (
        "java.lang.NullPointerException\n"
        "\tat com.acme.shop.pricing.TaxCalc.compute(TaxCalc.kt:25)\n"
        "\tat com.acme.shop.cart.CheckoutService.submit(CheckoutService.kt:60)"
    )

    w1 = tmp_path / "w1.txt"
    w2 = tmp_path / "w2_empty.txt"
    w3 = tmp_path / "w3.txt"

    w1.write_text(_block("s_1", "2026-12-01T10:00:00Z", "1.0.0", "u_1", nested_v1))
    w2.write_text("")
    w3.write_text(
        _block("s_1", "2026-12-15T10:00:00Z", "1.0.0", "u_1", nested_v1)  # cross-file dup
        + _block("s_2", "2026-12-15T11:00:00Z", "1.1.0", "u_2", nested_v2)
        + _block("s_3", "2026-12-15T12:00:00Z", "1.1.0", "u_3", nested_v2, crashed="no")
    )

    assert ingest_file(w1, db).added == 1
    assert list_issues(db)[1][0].status == "new"

    # Empty file still advances the run so prior issues become quiet.
    r2 = ingest_file(w2, db)
    assert (r2.added, r2.duplicates, r2.invalid) == (0, 0, 0)
    assert list_issues(db)[1][0].status == "quiet"

    r3 = ingest_file(w3, db)
    assert (r3.added, r3.duplicates, r3.invalid, r3.new_issues) == (2, 1, 0, 0)
    _, issues = list_issues(db)
    assert len(issues) == 1
    assert issues[0].issue_id == "ISS-001"
    assert issues[0].status == "back"
    assert issues[0].report_count == 3
    assert issues[0].crash_count == 2
    assert issues[0].nonfatal_count == 1
    assert issues[0].user_count == 3

    # Lowercase ID lookup works cleanly via CLI and shows debugging context.
    assert cli_main(["show", "iss-001", "--db", str(db)]) == 0
    out = capsys.readouterr().out
    assert "crashes: 2, caught: 1" in out
    assert "By release : 1.0.0: 1, 1.1.0: 2" in out
    assert "Top devices: Galaxy S24 (Android 15) (3)" in out
    assert "Grouped signatures (2 merged):" in out
    assert get_issue_detail("ISS-001", db) is not None

    # runs command lists all ingested files in order.
    assert cli_main(["runs", "--db", str(db)]) == 0
    runs_out = capsys.readouterr().out
    assert "w1.txt" in runs_out and "w2_empty.txt" in runs_out and "w3.txt" in runs_out

    # --status filter narrows the issue list accurately.
    assert cli_main(["issues", "--db", str(db), "--status", "back", "--compact"]) == 0
    back_out = capsys.readouterr().out
    assert "ISS-001" in back_out
    assert cli_main(["issues", "--db", str(db), "--status", "quiet", "--compact"]) == 0
    assert "No issues recorded yet." in capsys.readouterr().out


def test_ingest_prints_invalid_reason_breakdown(tmp_path, capsys):
    db = tmp_path / "inv.db"
    p = tmp_path / "bad.txt"
    p.write_text(
        "=== report b1 ===\ntime: yesterday\nrelease: 1.0\ndevice: Pixel 8\ncrashed: yes\n\nError\n\n"
        "=== report b2 ===\ntime: 2026-12-01T10:00:00Z\nrelease: 1.0\ndevice: Pixel 8\ncrashed: yes\n\n"
    )
    assert cli_main(["ingest", str(p), "--db", str(db)]) == 0
    out = capsys.readouterr().out
    assert "Invalid: 2 (" in out
    assert "invalid time: 1" in out
    assert "missing stack trace: 1" in out

