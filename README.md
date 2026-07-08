# CADRE Mission Oracle

Preflight **CADRE-style multi-agent lunar rover mission plans** before simulation or hardware-in-the-loop — thermal envelopes, leader election, power budgets, and GPR formation sync.

**Live demo:** [enaguthi.com/cadre-mission-oracle/site/](https://enaguthi.com/cadre-mission-oracle/site/)

## The impossible problem

CADRE sends **three autonomous rovers** to the Moon. They elect leaders, schedule GPR formation measurements, and sleep through thermal midday — all without Earth in the loop. JPL's V&V team must prove these distributed plans are safe *before* sim and test rovers.

**CADRE Mission Oracle** is a local constraint oracle with receipt JSON — the 60-second preflight gate.

## Quick start

```bash
pip install cadre-mission-oracle
cadre-oracle plan examples/demo/ref-lunar-day.yaml
cadre-oracle run examples/demo/broken-thermal-midday.yaml -o out/receipts/latest.json
cadre-oracle doctor out/receipts/latest.json
cadre-oracle demo
```

## Checks

| Rule | Source |
|------|--------|
| Leader term overlap / mismatch | CADRE Lunar Leader election |
| Thermal midday blackout | CADRE Strategic Planner thermal envelope |
| Power budget + sleep | MEXEC resource scheduling |
| GPR formation (≥2 rovers) | CADRE coordinated subsurface mapping |

## Independent of upstream PRs

This product validates **mission autonomy plans** — not flight-software topology (see [fprime-preflight](https://github.com/Abhishek21g/fprime-preflight) for that).

## References

- [CADRE project — JPL AI Group](https://ai.jpl.nasa.gov/public/projects/cadre/)
- [CADRE AAMAS 2025 PS&E paper](https://ai.jpl.nasa.gov/public/documents/papers/rabideau-aamas2025-cadre.pdf)
- [Assurance for Autonomy — JPL](https://arxiv.org/pdf/2305.11902)

## Contact

Abhishek Enaguthi — [enaguthi.com](https://enaguthi.com) · enaguthiabhishek@gmail.com
