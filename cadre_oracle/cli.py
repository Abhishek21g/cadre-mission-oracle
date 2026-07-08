"""CADRE Mission Oracle CLI."""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

from cadre_oracle.doctor import render_doctor
from cadre_oracle.mission import load_mission
from cadre_oracle.planner import build_plan
from cadre_oracle.receipt import MissionReceipt
from cadre_oracle.validate import is_mission_ready, validate_mission

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "site" / "index.html"
SAMPLE_RECEIPT = ROOT / "site" / "sample_receipt.json"
DEMO_BROKEN = ROOT / "examples" / "demo" / "broken-thermal-midday.yaml"
DEMO_GOOD = ROOT / "examples" / "demo" / "ref-lunar-day.yaml"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cadre-oracle",
        description="Preflight CADRE-style multi-agent lunar rover mission plans.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    plan_p = sub.add_parser("plan", help="Show mission plan and checks")
    plan_p.add_argument("mission", type=Path, nargs="?", default=DEMO_GOOD)
    plan_p.set_defaults(handler=_cmd_plan)

    run_p = sub.add_parser("run", help="Validate mission and write receipt JSON")
    run_p.add_argument("mission", type=Path, nargs="?", default=DEMO_BROKEN)
    run_p.add_argument("-o", "--output", type=Path, default=Path("out/receipts/latest.json"))
    run_p.set_defaults(handler=_cmd_run)

    doc_p = sub.add_parser("doctor", help="Summarize a receipt")
    doc_p.add_argument("receipt", type=Path, nargs="?", default=SAMPLE_RECEIPT)
    doc_p.add_argument("--json", action="store_true")
    doc_p.set_defaults(handler=_cmd_doctor)

    rep_p = sub.add_parser("report", help="Write markdown report from receipt")
    rep_p.add_argument("receipt", type=Path)
    rep_p.add_argument("-o", "--output", type=Path, default=Path("out/report.md"))
    rep_p.set_defaults(handler=_cmd_report)

    demo_p = sub.add_parser("demo", help="Open polished site with sample receipt")
    demo_p.add_argument("--receipt", type=Path, default=None)
    demo_p.add_argument("--no-open", action="store_true")
    demo_p.set_defaults(handler=_cmd_demo)

    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _cmd_plan(args) -> int:
    plan = load_mission(args.mission)
    print(build_plan(plan))
    return 0


def _cmd_run(args) -> int:
    plan = load_mission(args.mission)
    findings = validate_mission(plan)
    summary: dict[str, int] = {}
    for f in findings:
        summary[f.severity] = summary.get(f.severity, 0) + 1

    receipt = MissionReceipt(
        mission_name=plan.name,
        mission_path=str(args.mission),
        ready=is_mission_ready(findings),
        findings=findings,
        summary=summary,
        notes=[plan.description] if plan.description else [],
    )
    receipt.save(args.output)
    print(render_doctor(receipt))
    print(f"\nWrote {args.output}")
    return 0 if receipt.ready else 2


def _cmd_doctor(args) -> int:
    receipt = MissionReceipt.load(args.receipt)
    print(render_doctor(receipt, as_json=args.json))
    return 0 if receipt.ready else 2


def _cmd_report(args) -> int:
    receipt = MissionReceipt.load(args.receipt)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# CADRE Mission Oracle — {receipt.mission_name}",
        "",
        f"- **Ready:** {'yes' if receipt.ready else 'no'}",
        f"- **Generated:** {receipt.generated_at}",
        f"- **Mission:** `{receipt.mission_path}`",
        "",
        "## Findings",
        "",
    ]
    if not receipt.findings:
        lines.append("_No issues._")
    else:
        for f in receipt.findings:
            lines.append(f"- **{f.severity}** `{f.code}`: {f.message}")
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


def _cmd_demo(args) -> int:
    if args.receipt:
        import shutil

        shutil.copy(args.receipt, SAMPLE_RECEIPT)
    if not DASHBOARD.exists():
        print(f"error: dashboard missing at {DASHBOARD}", file=sys.stderr)
        return 1
    url = DASHBOARD.resolve().as_uri()
    print(f"Dashboard: {url}")
    if not args.no_open:
        webbrowser.open(url)
    return 0
