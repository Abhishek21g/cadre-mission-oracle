"""Constraint oracle for CADRE-style mission plans."""

from __future__ import annotations

from dataclasses import dataclass

from cadre_oracle.mission import HIGH_POWER_TYPES, MissionPlan


@dataclass
class Finding:
    code: str
    severity: str  # critical | warning | info
    message: str
    rover: str | None = None
    task: str | None = None

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "rover": self.rover,
            "task": self.task,
        }


def _leader_at_hour(plan: MissionPlan, hour: float) -> str | None:
    for term in plan.leaders:
        if term.start_hour <= hour < term.end_hour:
            return term.rover_id
    return None


def _overlaps_midday(plan: MissionPlan, start: float, duration: float) -> bool:
    midday_start, midday_end = plan.midday_window()
    end = start + duration
    return start < midday_end and end > midday_start


def validate_mission(plan: MissionPlan) -> list[Finding]:
    findings: list[Finding] = []
    known_rovers = set(plan.rover_ids)

    # Leader term overlaps
    for i, a in enumerate(plan.leaders):
        if a.rover_id not in known_rovers:
            findings.append(
                Finding(
                    code="unknown_rover",
                    severity="critical",
                    message=f"leader term references unknown rover {a.rover_id!r}",
                    rover=a.rover_id,
                )
            )
        for b in plan.leaders[i + 1 :]:
            if a.start_hour < b.end_hour and b.start_hour < a.end_hour:
                findings.append(
                    Finding(
                        code="leader_term_overlap",
                        severity="critical",
                        message=(
                            f"overlapping leader terms: {a.rover_id} "
                            f"[{a.start_hour},{a.end_hour}) vs {b.rover_id} "
                            f"[{b.start_hour},{b.end_hour})"
                        ),
                    )
                )

    # Sync task validation
    for task in plan.sync_tasks:
        if task.task_type == "gpr_measurement" and len(task.rovers) < 2:
            findings.append(
                Finding(
                    code="gpr_requires_formation",
                    severity="critical",
                    message="GPR sync task requires at least 2 rovers for formation measurement",
                    task=task.task_id,
                )
            )
        missing = [r for r in task.rovers if r not in known_rovers]
        if missing:
            findings.append(
                Finding(
                    code="unknown_rover",
                    severity="critical",
                    message=f"sync task {task.task_id!r} references unknown rovers: {missing}",
                    task=task.task_id,
                )
            )
        if task.leader:
            active = _leader_at_hour(plan, task.start_hour)
            if active != task.leader:
                findings.append(
                    Finding(
                        code="leader_mismatch",
                        severity="critical",
                        message=(
                            f"sync task {task.task_id!r} expects leader {task.leader!r} "
                            f"at hour {task.start_hour}, but elected leader is {active!r}"
                        ),
                        task=task.task_id,
                        rover=task.leader,
                    )
                )
        if _overlaps_midday(plan, task.start_hour, task.duration_hours):
            if task.task_type in HIGH_POWER_TYPES:
                findings.append(
                    Finding(
                        code="thermal_midday_violation",
                        severity="critical",
                        message=(
                            f"sync task {task.task_id!r} scheduled during lunar midday "
                            f"({plan.midday_window()[0]}–{plan.midday_window()[1]}h) — "
                            "electronics overheat risk per CADRE thermal envelope"
                        ),
                        task=task.task_id,
                    )
                )

    # Per-rover schedule validation
    for sched in plan.schedules:
        if sched.rover_id not in known_rovers:
            findings.append(
                Finding(
                    code="unknown_rover",
                    severity="critical",
                    message=f"schedule references unknown rover {sched.rover_id!r}",
                    rover=sched.rover_id,
                )
            )
        total_power = sum(a.power_wh for a in sched.activities)
        if total_power > plan.max_power_wh():
            findings.append(
                Finding(
                    code="power_budget_exceeded",
                    severity="critical",
                    message=(
                        f"rover {sched.rover_id} planned {total_power:.0f} Wh "
                        f"> budget {plan.max_power_wh():.0f} Wh"
                    ),
                    rover=sched.rover_id,
                )
            )
        if sched.sleep_hours < plan.min_sleep_hours():
            findings.append(
                Finding(
                    code="insufficient_sleep",
                    severity="critical",
                    message=(
                        f"rover {sched.rover_id} sleep {sched.sleep_hours}h "
                        f"< required {plan.min_sleep_hours()}h for thermal recharge"
                    ),
                    rover=sched.rover_id,
                )
            )
        for act in sched.activities:
            if act.activity_type in HIGH_POWER_TYPES and _overlaps_midday(
                plan, act.hour, act.duration_hours
            ):
                findings.append(
                    Finding(
                        code="thermal_midday_violation",
                        severity="critical",
                        message=(
                            f"rover {sched.rover_id} {act.activity_type} at hour {act.hour} "
                            "falls in lunar midday thermal blackout window"
                        ),
                        rover=sched.rover_id,
                    )
                )

    if not plan.leaders:
        findings.append(
            Finding(
                code="no_leader_elected",
                severity="warning",
                message="no leader election term defined — multi-agent coordination unverified",
            )
        )

    return findings


def is_mission_ready(findings: list[Finding]) -> bool:
    return not any(f.severity == "critical" for f in findings)
