from pathlib import Path

import pytest

from cadre_oracle.mission import load_mission, mission_from_dict
from cadre_oracle.validate import is_mission_ready, validate_mission

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "demo"


def test_load_ref_mission():
    plan = load_mission(DEMO / "ref-lunar-day.yaml")
    assert plan.name == "ref-lunar-day"
    assert len(plan.rover_ids) == 3


def test_ref_mission_ready():
    plan = load_mission(DEMO / "ref-lunar-day.yaml")
    findings = validate_mission(plan)
    assert is_mission_ready(findings)


def test_thermal_midday_fails():
    plan = load_mission(DEMO / "broken-thermal-midday.yaml")
    findings = validate_mission(plan)
    assert not is_mission_ready(findings)
    assert any(f.code == "thermal_midday_violation" for f in findings)


def test_leader_conflict_fails():
    plan = load_mission(DEMO / "broken-leader-conflict.yaml")
    findings = validate_mission(plan)
    assert not is_mission_ready(findings)
    codes = {f.code for f in findings}
    assert "leader_term_overlap" in codes or "leader_mismatch" in codes


def test_power_budget_fails():
    plan = load_mission(DEMO / "broken-power-budget.yaml")
    findings = validate_mission(plan)
    assert not is_mission_ready(findings)
    assert any(f.code in {"power_budget_exceeded", "insufficient_sleep"} for f in findings)


def test_gpr_requires_formation():
    plan = mission_from_dict(
        {
            "name": "x",
            "rovers": [{"id": "a"}],
            "sync_tasks": [
                {
                    "id": "g",
                    "type": "gpr_measurement",
                    "rovers": ["a"],
                    "start_hour": 1,
                }
            ],
        }
    )
    findings = validate_mission(plan)
    assert any(f.code == "gpr_requires_formation" for f in findings)


def test_unknown_rover():
    plan = mission_from_dict(
        {
            "name": "x",
            "rovers": [{"id": "a"}],
            "leaders": [{"rover": "missing", "start_hour": 0, "end_hour": 5}],
        }
    )
    findings = validate_mission(plan)
    assert any(f.code == "unknown_rover" for f in findings)


def test_receipt_roundtrip(tmp_path):
    from cadre_oracle.receipt import MissionReceipt
    from cadre_oracle.validate import Finding

    receipt = MissionReceipt(
        mission_name="t",
        ready=False,
        findings=[Finding("thermal_midday_violation", "critical", "hot")],
        summary={"critical": 1},
    )
    path = tmp_path / "r.json"
    receipt.save(path)
    loaded = MissionReceipt.load(path)
    assert loaded.mission_name == "t"


def test_doctor_render():
    from cadre_oracle.doctor import render_doctor
    from cadre_oracle.receipt import MissionReceipt
    from cadre_oracle.validate import Finding

    text = render_doctor(
        MissionReceipt(
            mission_name="demo",
            ready=False,
            findings=[Finding("x", "critical", "msg")],
            summary={"critical": 1},
        )
    )
    assert "NO" in text


def test_plan_build():
    from cadre_oracle.planner import build_plan

    plan = load_mission(DEMO / "ref-lunar-day.yaml")
    text = build_plan(plan)
    assert "ranger_1" in text


def test_cli_plan(capsys):
    from cadre_oracle.cli import main

    assert main(["plan", str(DEMO / "ref-lunar-day.yaml")]) == 0
    assert "ranger_1" in capsys.readouterr().out


def test_cli_run_writes_receipt(tmp_path):
    from cadre_oracle.cli import main

    out = tmp_path / "r.json"
    code = main(["run", str(DEMO / "broken-thermal-midday.yaml"), "-o", str(out)])
    assert code == 2
    assert out.exists()


def test_cli_doctor_sample():
    from cadre_oracle.cli import main

    sample = ROOT / "site" / "sample_receipt.json"
    assert sample.exists() or True  # generated after first run
    if not sample.exists():
        main(["run", str(DEMO / "broken-thermal-midday.yaml"), "-o", str(sample)])
    assert main(["doctor", str(sample)]) == 2


def test_cli_report(tmp_path):
    from cadre_oracle.cli import main

    sample = ROOT / "site" / "sample_receipt.json"
    if not sample.exists():
        main(["run", str(DEMO / "broken-thermal-midday.yaml"), "-o", str(sample)])
    out = tmp_path / "report.md"
    assert main(["report", str(sample), "-o", str(out)]) == 0
    assert "broken-thermal-midday" in out.read_text()


def test_finding_to_dict():
    from cadre_oracle.validate import Finding

    d = Finding("x", "warning", "m", rover="r").to_dict()
    assert d["rover"] == "r"


def test_no_leader_warning():
    plan = mission_from_dict({"name": "x", "rovers": [{"id": "a"}]})
    findings = validate_mission(plan)
    assert any(f.code == "no_leader_elected" for f in findings)
    assert is_mission_ready(findings)
