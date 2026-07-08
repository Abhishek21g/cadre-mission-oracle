"""Mission plan model and YAML loader."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

# CADRE published operational envelope (ai.jpl.nasa.gov/cadre).
DEFAULT_MIDDAY_START = 4.0
DEFAULT_MIDDAY_END = 6.0
DEFAULT_MAX_POWER_WH = 200
DEFAULT_MIN_SLEEP_HOURS = 2.0
HIGH_POWER_TYPES = frozenset({"drive", "gpr_measurement", "map_merge", "perception"})


@dataclass
class Activity:
    hour: float
    activity_type: str
    power_wh: float = 0.0
    duration_hours: float = 0.5


@dataclass
class RoverSchedule:
    rover_id: str
    activities: list[Activity] = field(default_factory=list)
    sleep_hours: float = 0.0


@dataclass
class LeaderTerm:
    rover_id: str
    start_hour: float
    end_hour: float


@dataclass
class SyncTask:
    task_id: str
    task_type: str
    rovers: list[str]
    start_hour: float
    duration_hours: float
    leader: str | None = None


@dataclass
class MissionPlan:
    name: str
    description: str = ""
    rover_ids: list[str] = field(default_factory=list)
    leaders: list[LeaderTerm] = field(default_factory=list)
    sync_tasks: list[SyncTask] = field(default_factory=list)
    schedules: list[RoverSchedule] = field(default_factory=list)
    constants: dict[str, float] = field(default_factory=dict)

    def midday_window(self) -> tuple[float, float]:
        return (
            self.constants.get("midday_start", DEFAULT_MIDDAY_START),
            self.constants.get("midday_end", DEFAULT_MIDDAY_END),
        )

    def max_power_wh(self) -> float:
        return self.constants.get("max_power_wh", DEFAULT_MAX_POWER_WH)

    def min_sleep_hours(self) -> float:
        return self.constants.get("min_sleep_hours", DEFAULT_MIN_SLEEP_HOURS)


def load_mission(path: Path) -> MissionPlan:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("mission file must be a YAML mapping")
    return mission_from_dict(data)


def mission_from_dict(data: dict[str, Any]) -> MissionPlan:
    name = str(data.get("name", "unnamed"))
    description = str(data.get("description", ""))
    constants = {str(k): float(v) for k, v in dict(data.get("constants", {})).items()}

    rover_ids = [str(r["id"]) for r in data.get("rovers", []) if isinstance(r, dict) and "id" in r]

    leaders: list[LeaderTerm] = []
    for raw in data.get("leaders", []):
        if not isinstance(raw, dict):
            continue
        leaders.append(
            LeaderTerm(
                rover_id=str(raw["rover"]),
                start_hour=float(raw.get("start_hour", 0)),
                end_hour=float(raw.get("end_hour", 10)),
            )
        )

    sync_tasks: list[SyncTask] = []
    for raw in data.get("sync_tasks", []):
        if not isinstance(raw, dict):
            continue
        sync_tasks.append(
            SyncTask(
                task_id=str(raw["id"]),
                task_type=str(raw.get("type", "gpr_measurement")),
                rovers=[str(r) for r in raw.get("rovers", [])],
                start_hour=float(raw["start_hour"]),
                duration_hours=float(raw.get("duration_hours", 1)),
                leader=str(raw["leader"]) if raw.get("leader") else None,
            )
        )

    schedules: list[RoverSchedule] = []
    for raw in data.get("schedules", []):
        if not isinstance(raw, dict):
            continue
        acts: list[Activity] = []
        for act in raw.get("activities", []):
            if not isinstance(act, dict):
                continue
            acts.append(
                Activity(
                    hour=float(act["hour"]),
                    activity_type=str(act.get("type", "idle")),
                    power_wh=float(act.get("power_wh", 0)),
                    duration_hours=float(act.get("duration_hours", 0.5)),
                )
            )
        schedules.append(
            RoverSchedule(
                rover_id=str(raw["rover"]),
                activities=acts,
                sleep_hours=float(raw.get("sleep_hours", 0)),
            )
        )

    return MissionPlan(
        name=name,
        description=description,
        rover_ids=rover_ids,
        leaders=leaders,
        sync_tasks=sync_tasks,
        schedules=schedules,
        constants=constants,
    )
