from __future__ import annotations

import json

import pytest

from govkit.boardpack.build import build_boardpack, quarter_of, render_html, write_boardpack
from govkit.boardpack.inputs import (
    InputError,
    load_controls,
    load_decisions,
    load_incidents,
    load_roi,
)
from govkit.register.io import load_register


@pytest.fixture
def demo(demo_dir):
    return {
        "register": load_register(demo_dir / "register.yaml"),
        "previous": load_register(demo_dir / "register_prev.yaml"),
        "controls": load_controls(demo_dir / "controls_summary.json"),
        "roi": load_roi(demo_dir / "roi_summary.json"),
        "incidents": load_incidents(demo_dir / "incidents.csv"),
    }


def test_full_pack(demo, tmp_path):
    pack = build_boardpack(**demo, generated="2026-10-01 09:00")
    assert pack.period == "Q3 2026"
    html, md = write_boardpack(pack, tmp_path)
    text = html.read_text()
    assert "Decisions requested from the board" in text
    assert "Quillfeather Financial Group (fictional)" in text
    assert "SEC-2026-031" in text  # controls finding surfaced
    assert "INC-2026-007" in text  # incident surfaced
    assert "USD 528k" in text  # waste total
    assert "Not provided" not in text
    assert "Decisions requested from the board" in md.read_text()


def test_html_is_self_contained(demo):
    html = render_html(build_boardpack(**demo))
    for forbidden in ("<script src", "<link ", "http://", "https://", "@import"):
        assert forbidden not in html


def test_register_only_pack_works(demo):
    pack = build_boardpack(demo["register"])
    html = render_html(pack)
    assert html.count("Not provided") >= 3
    assert "Controls assessment not provided" in html or "controls assessment not provided" in html
    assert pack.controls is None and pack.roi is None and pack.incidents_quarter is None
    assert not pack.diff.available
    # register checks still produce findings and decisions
    assert pack.findings
    assert any("Tier 4" in d.title for d in pack.decisions)


@pytest.mark.parametrize("only", ["previous", "controls", "roi", "incidents"])
def test_each_optional_input_alone(demo, only):
    pack = build_boardpack(demo["register"], **{only: demo[only]})
    html = render_html(pack)
    assert "Decisions requested from the board" in html
    assert pack.inputs[
        {
            "previous": "previous register",
            "controls": "controls assessment",
            "roi": "ROI / spend audit",
            "incidents": "incident log",
        }[only]
    ]


def test_inventory_counts_match_register(demo):
    pack = build_boardpack(demo["register"])
    assert sum(r["total"] for r in pack.inventory) == len(demo["register"].use_cases)
    t4 = next(r for r in pack.inventory if r["tier"] == 4)
    assert t4["counts"]["production"] == 1 and t4["counts"]["pilot"] == 1


def test_changes_since_last_quarter(demo):
    pack = build_boardpack(demo["register"], previous=demo["previous"])
    kinds = {(c.kind, c.use_case_id) for c in pack.diff.changes}
    assert ("added", "UC-013") in kinds
    assert ("retired", "UC-014") in kinds
    assert ("tier", "UC-003") in kinds
    assert ("status", "UC-004") in kinds


def test_decisions_derived(demo):
    pack = build_boardpack(**demo)
    titles = " | ".join(d.title for d in pack.decisions)
    assert "UC-004" in titles and "UC-006" in titles
    assert "Approval to pilot" in titles
    assert "spend reduction" in titles
    assert "INC-2026-007" in titles


def test_manual_decisions_come_first(demo, tmp_path):
    p = tmp_path / "decisions.yaml"
    p.write_text("decisions:\n  - title: Approve the AI policy refresh\n    rationale: Annual.\n")
    pack = build_boardpack(demo["register"], extra_decisions=load_decisions(p))
    assert pack.decisions[0].title == "Approve the AI policy refresh"


def test_incidents_filtered_to_quarter(demo, tmp_path):
    p = tmp_path / "inc.csv"
    p.write_text(
        "id,date,use_case_id,severity,category,summary,status,regulator_notified,lessons_learned\n"
        "INC-1,2026-03-01,UC-001,low,quality,old one,closed,no,\n"
        "INC-2,2026-08-01,,HIGH,shadow-ai,new one,open,no,\n"
    )
    pack = build_boardpack(demo["register"], incidents=load_incidents(p))
    assert [i.id for i in pack.incidents_quarter] == ["INC-2"]
    assert pack.incidents_quarter[0].use_case_id is None


def test_lenient_inputs_ignore_unknown_fields(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(
        json.dumps(
            {
                "assessed_at": "2026-09-01",
                "new_field": 1,
                "findings": [
                    {"id": "X", "title": "t", "severity": "high", "status": "open", "extra": True}
                ],
            }
        )
    )
    assert load_controls(p).findings[0].id == "X"


@pytest.mark.parametrize(
    ("loader", "content", "match"),
    [
        (load_controls, "{not json", "invalid JSON"),
        (load_controls, json.dumps({"findings": []}), "assessed_at"),
        (load_roi, json.dumps({"period": "Q3"}), "total_spend"),
    ],
)
def test_bad_inputs_raise_readable_errors(tmp_path, loader, content, match):
    p = tmp_path / "x.json"
    p.write_text(content)
    with pytest.raises(InputError, match=match):
        loader(p)


def test_bad_incident_row_reports_line(tmp_path):
    p = tmp_path / "inc.csv"
    p.write_text("id,date,severity,summary\nINC-1,2026-08-01,severe,oops\n")
    with pytest.raises(InputError, match="line 2"):
        load_incidents(p)


def test_missing_optional_file_is_an_error_not_silent(tmp_path):
    with pytest.raises(InputError, match="not found"):
        load_roi(tmp_path / "nope.json")


@pytest.mark.parametrize(
    ("d", "label"),
    [("2026-01-01", "Q1 2026"), ("2026-06-30", "Q2 2026"), ("2026-12-31", "Q4 2026")],
)
def test_quarter_of(d, label):
    from datetime import date

    assert quarter_of(date.fromisoformat(d))[0] == label
