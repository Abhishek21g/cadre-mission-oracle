"""Plan summary before validation."""

from __future__ import annotations

from cadre_oracle.mission import MissionPlan


def build_plan(plan: MissionPlan) -> str:
    midday = plan.midday_window()
    lines = [
        f"mission: {plan.name}",
        f"rovers: {len(plan.rover_ids)} ({', '.join(plan.rover_ids) or 'none'})",
        f"sync_tasks: {len(plan.sync_tasks)}",
        f"leader_terms: {len(plan.leaders)}",
        f"thermal_midday_blackout: {midday[0]}–{midday[1]}h lunar day",
        f"power_budget: {plan.max_power_wh():.0f} Wh/rover",
        f"min_sleep: {plan.min_sleep_hours()}h/rover",
        "",
        "checks: leader election, thermal midday, power budget, GPR formation, sleep",
    ]
    if plan.sync_tasks:
        lines.append("")
        lines.append("sync_tasks:")
        for t in plan.sync_tasks:
            lines.append(
                f"  - {t.task_id} ({t.task_type}) @ {t.start_hour}h "
                f"rovers={t.rovers} leader={t.leader}"
            )
    return "\n".join(lines)
