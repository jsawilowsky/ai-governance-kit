from __future__ import annotations

import time

from typer.testing import CliRunner

from govkit.cli import app

runner = CliRunner()


def test_version():
    r = runner.invoke(app, ["--version"])
    assert r.exit_code == 0 and "ai-governance-kit" in r.output


def test_validate_demo_register_exits_1_on_high_findings(demo_dir):
    r = runner.invoke(app, ["register", "validate", str(demo_dir / "register.yaml")])
    assert r.exit_code == 1
    assert "schema valid" in r.output and "GOV-005" in r.output


def test_validate_bad_register(tmp_path):
    p = tmp_path / "r.yaml"
    p.write_text("firm: x\nas_of: 2026-01-01\nuse_cases: [{id: nope}]\n")
    r = runner.invoke(app, ["register", "validate", str(p)])
    assert r.exit_code == 2


def test_tier_json(demo_dir):
    r = runner.invoke(
        app,
        ["register", "tier", str(demo_dir / "register.yaml"), "--id", "UC-006", "--format", "json"],
    )
    assert r.exit_code == 0
    assert '"tier": 4' in r.output and "R401" in r.output


def test_boardpack_register_only(demo_dir, tmp_path):
    r = runner.invoke(
        app, ["boardpack", "--register", str(demo_dir / "register.yaml"), "--out", str(tmp_path)]
    )
    assert r.exit_code == 0, r.output
    assert (tmp_path / "boardpack.html").exists() and (tmp_path / "boardpack.md").exists()


def test_boardpack_all_inputs(demo_dir, tmp_path):
    d = demo_dir
    r = runner.invoke(
        app,
        [
            "boardpack",
            "--register",
            str(d / "register.yaml"),
            "--previous",
            str(d / "register_prev.yaml"),
            "--controls",
            str(d / "controls_summary.json"),
            "--roi",
            str(d / "roi_summary.json"),
            "--incidents",
            str(d / "incidents.csv"),
            "--out",
            str(tmp_path),
        ],
    )
    assert r.exit_code == 0, r.output
    assert "Decisions requested: 5" in r.output


def test_boardpack_missing_optional_file_fails_cleanly(demo_dir, tmp_path):
    r = runner.invoke(
        app,
        [
            "boardpack",
            "--register",
            str(demo_dir / "register.yaml"),
            "--roi",
            str(tmp_path / "missing.json"),
        ],
    )
    assert r.exit_code == 2


def test_gate_run_exit_code(demo_dir, tmp_path):
    r = runner.invoke(
        app,
        [
            "gate",
            "run",
            "--golden",
            str(demo_dir / "golden_set.yaml"),
            "--policy",
            str(demo_dir / "gate_policy.yaml"),
            "--out",
            str(tmp_path),
        ],
    )
    assert r.exit_code == 1
    assert "Gate FAIL" in r.output and "pii_handling" in r.output
    assert (tmp_path / "gate_report.html").exists()


def test_demo_runs_fast_and_offline(tmp_path, monkeypatch):
    for var in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    start = time.perf_counter()
    r = runner.invoke(app, ["demo", "--out", str(tmp_path)])
    assert r.exit_code == 0, r.output
    assert time.perf_counter() - start < 120
    assert (tmp_path / "boardpack" / "boardpack.html").exists()
    assert (tmp_path / "gate" / "gate_report.html").exists()


def test_intake_appends_use_case(tmp_path):
    p = tmp_path / "reg.yaml"
    answers = [
        "Claims triage helper",
        "Summarises claims",
        "Head of Claims",
        "Claims IT Lead",
        "Claims",
        "Acme LLM Co",
        "acme-large-2",
        "pilot",
        "90",
        "y",
        "2",  # deployment: rag
        "3",  # data: confidential
        "1",  # audience: internal
        "40",  # users
        "2",  # decision impact: assistive
        "1",  # autonomy: human decides
        "2",  # access: insurance
        "n",
        "y",
        "y",
        "n",
        "n",
        "n",
        "y",  # confirm save
    ]
    r = runner.invoke(
        app,
        ["register", "intake", str(p), "--firm", "Test (fictional)"],
        input="\n".join(answers) + "\n",
    )
    assert r.exit_code == 0, r.output
    assert "Tier 3" in r.output and "R301" in r.output
    from govkit.register.io import load_register

    reg = load_register(p)
    assert reg.use_cases[0].id == "UC-001"
    assert reg.use_cases[0].risk_profile.affects_individuals_access_to[0].value == "insurance"


def test_schemas_export(tmp_path):
    r = runner.invoke(app, ["schemas", "--out", str(tmp_path)])
    assert r.exit_code == 0
    assert (tmp_path / "register.schema.json").exists()
