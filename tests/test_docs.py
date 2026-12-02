"""Keep the documentation honest: every rule and check in code is documented."""

from __future__ import annotations

import json
from pathlib import Path

from govkit.register.checks import CHECK_DESCRIPTIONS
from govkit.schemas import SCHEMAS
from govkit.tiering.rules import RULES

ROOT = Path(__file__).resolve().parent.parent


def test_methodology_lists_every_rule_and_check():
    text = (ROOT / "docs" / "tiering-methodology.md").read_text()
    for r in RULES:
        assert f"| {r.id} |" in text, f"{r.id} missing from docs/tiering-methodology.md"
    for check_id in CHECK_DESCRIPTIONS:
        assert check_id in text


def test_committed_json_schemas_are_current():
    for name, model in SCHEMAS.items():
        committed = json.loads((ROOT / "docs" / "schemas" / name).read_text())
        assert committed == model.model_json_schema(by_alias=True), (
            f"docs/schemas/{name} is stale: run `gov schemas`"
        )


def test_tabletop_scenarios_have_required_sections():
    scenarios = sorted((ROOT / "tabletop" / "scenarios").glob("*.md"))
    assert len(scenarios) == 6
    for p in scenarios:
        text = p.read_text()
        for heading in (
            "## Setup",
            "## Injects",
            "### Board",
            "### C-suite",
            "### IT / security",
            "## What good looks like",
            "## Related controls",
            "**T+0**",
        ):
            assert heading in text, f"{p.name} missing {heading}"


def test_control_ids_used_in_tabletops_exist_in_catalogue():
    import re

    catalogue = (ROOT / "docs" / "control-catalogue.md").read_text()
    known = set(re.findall(r"\| (CTL-[A-Z]+-\d+) \|", catalogue))
    for p in (ROOT / "tabletop").rglob("*.md"):
        for ctl in set(re.findall(r"CTL-[A-Z]+-\d+", p.read_text())):
            assert ctl in known, f"{ctl} in {p.name} is not in the control catalogue"
