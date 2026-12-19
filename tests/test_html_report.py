from categoriser.cli import _color, main as cli_main
from categoriser.html_report import _safe_json_for_script, write_html_report
from categoriser.store import build_report_payload, ingest_file


def test_export_creates_self_contained_dark_default_html(tmp_path, capsys):
    db = tmp_path / "state.db"
    w1 = tmp_path / "w1.txt"
    out = tmp_path / "report.html"
    w1.write_text(
        "=== report r_1 ===\n"
        "time: 2026-12-01T10:00:00Z\n"
        "release: 1.0.0\n"
        "user: u_1\n"
        "device: Pixel 8 (Android 15)\n"
        "crashed: yes\n\n"
        "java.lang.IllegalStateException: boom </script><img src=x onerror=alert(1)>\n"
        "\tat com.acme.app.Home.load(Home.kt:12)\n"
    )
    ingest_file(w1, db)
    assert cli_main(["export", "--db", str(db), "--out", str(out)]) == 0
    assert "Exported 1 issues" in capsys.readouterr().out

    html = out.read_text(encoding="utf-8")
    assert 'data-theme="dark"' in html
    assert 'id="themeBtn"' in html
    assert "ISS-001" in html
    # Raw closing script tag must never appear unescaped inside embedded JSON.
    assert "</script><img" not in html
    assert "<\\/script>" in html


def test_export_empty_db_renders_gracefully(tmp_path):
    db = tmp_path / "missing.db"
    out = tmp_path / "empty.html"
    payload = build_report_payload(db)
    assert payload["totalIssues"] == 0
    size = write_html_report(payload, out)
    assert size > 0
    assert out.exists()


def test_safe_json_escapes_script_and_line_separators():
    encoded = _safe_json_for_script({"msg": "</script>\u2028\u2029"})
    assert "</script>" not in encoded
    assert "\\u2028" in encoded
    assert "\\u2029" in encoded


def test_color_helper_respects_enabled_flag():
    assert _color("new", "green", False) == "new"
    assert "\033[32m" in _color("new", "green", True)


def test_export_missing_directory_returns_error(tmp_path, capsys):
    db = tmp_path / "missing.db"
    out = tmp_path / "no_such_dir" / "report.html"
    assert cli_main(["export", "--db", str(db), "--out", str(out)]) == 1
    assert "could not write report" in capsys.readouterr().err

