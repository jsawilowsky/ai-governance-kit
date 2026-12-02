"""`gov demo`: the full kit on bundled fictional data, offline, in seconds."""

from __future__ import annotations

import time
from collections.abc import Callable
from importlib.resources import as_file, files
from pathlib import Path

from .boardpack.build import build_boardpack, write_boardpack
from .boardpack.inputs import load_controls, load_incidents, load_roi
from .gate.golden import load_golden
from .gate.runner import run_gate, write_outputs
from .gate.thresholds import load_policy
from .register.checks import run_checks
from .register.io import load_register


def demo_data_dir():
    return files("govkit") / "data" / "demo"


def run_demo(
    out: Path, echo: Callable[[str], None] = print, print_gate: Callable | None = None
) -> dict[str, Path]:
    t0 = time.perf_counter()
    out = Path(out)
    with as_file(demo_data_dir()) as d:
        d = Path(d)
        echo(f"ai-governance-kit demo · bundled data in {d}")
        echo("All organisations, people, vendors, models and figures are fictional.\n")

        reg = load_register(d / "register.yaml")
        prev = load_register(d / "register_prev.yaml")
        findings = run_checks(reg)
        echo(
            f"[1/3] Register: {len(reg.use_cases)} use cases, {len(findings)} hygiene findings "
            f"({sum(f.severity == 'critical' for f in findings)} critical)"
        )

        pack = build_boardpack(
            reg,
            prev,
            load_controls(d / "controls_summary.json"),
            load_roi(d / "roi_summary.json"),
            load_incidents(d / "incidents.csv"),
        )
        html, md = write_boardpack(pack, out / "boardpack")
        echo(f"[2/3] Board pack: {pack.period}, {len(pack.decisions)} decisions requested → {html}")

        result = run_gate(load_golden(d / "golden_set.yaml"), load_policy(d / "gate_policy.yaml"))
        g_html, g_json = write_outputs(result, out / "gate")
        echo(f"[3/3] Model-upgrade gate: {result.verdict} → {g_html}")
        if print_gate:
            print_gate(result)
        echo("      (The demo candidate is built to fail: it leaks a Social Security number.)")

    echo(f"\nDone in {time.perf_counter() - t0:.1f}s. Open {html} in a browser and print to PDF.")
    return {"boardpack_html": html, "boardpack_md": md, "gate_html": g_html, "gate_json": g_json}
