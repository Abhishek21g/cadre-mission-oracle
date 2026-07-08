"""Human-readable doctor output."""

from __future__ import annotations

from cadre_oracle.receipt import MissionReceipt


def render_doctor(receipt: MissionReceipt, as_json: bool = False) -> str:
    if as_json:
        import json

        return json.dumps(receipt.to_dict(), indent=2)

    lines = [
        f"CADRE Mission Oracle — {receipt.mission_name}",
        f"ready: {'YES' if receipt.ready else 'NO'}",
        f"findings: {len(receipt.findings)} "
        f"(critical={receipt.summary.get('critical', 0)}, "
        f"warning={receipt.summary.get('warning', 0)})",
        "",
    ]
    if not receipt.findings:
        lines.append("All constraints satisfied. Mission plan ready for sim preflight.")
        return "\n".join(lines)

    for f in receipt.findings:
        where = ""
        if f.rover:
            where = f" [{f.rover}]"
        elif f.task:
            where = f" [{f.task}]"
        lines.append(f"  {f.severity.upper()} {f.code}{where}: {f.message}")
    return "\n".join(lines)
