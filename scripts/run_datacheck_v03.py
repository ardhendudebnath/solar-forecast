"""Run the v0.3 data check (reports/preregistration_v0.3.md) and record which power signal each
plant uses. Run once, before any v0.3 forecast; writes artifacts/v03_datacheck.json and prints
the tables for reports/datacheck_v0.3.md.

    python scripts/run_datacheck_v03.py
"""

from __future__ import annotations

import json
from pathlib import Path

from solarcast.clearsky import solar_geometry
from solarcast.data import load_plant, load_plants
from solarcast.datacheck import check_fallback, check_meter, decide, judged_months

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "plants_v03.yaml"
RAW = ROOT / "data" / "raw"
OUT = ROOT / "artifacts" / "v03_datacheck.json"
# Last test month per plant: all data published (9068's files end 2025-04-30).
TEST_LAST = {"2107": "2025-12", "9068": "2025-04"}


def run_plant(plant) -> dict:
    meter = load_plant(plant, RAW, "power", blank_outages=False)["power_kw"]
    inverters = load_plant(plant, RAW, "inverters", blank_outages=False)["power_kw"]
    zenith = solar_geometry(plant, inverters.index)["zenith"]
    months = judged_months(TEST_LAST[plant.plant_id])
    m = check_meter(meter, inverters, plant.timezone, plant.capacity_kw_dc, months)
    f = check_fallback(inverters, zenith, plant.timezone, months)
    return {"meter": m, "fallback": f, "signal": decide(m, f)}


def render(pid: str, result: dict, version: str = "v0.3") -> str:
    m, f = result["meter"], result["fallback"]
    lines = [
        f"### Plant {pid}",
        "",
        f"r_ref = {m['r_ref']} (median of {m['train_months_used']} training months); "
        f"meter bound {m['bound_kw']} kW; inverter-total bound {f['bound_kw']} kW.",
        "",
        "| Month | Split | Comparable days | r | r / r_ref | Meter days over bound "
        "| Meter | Inverter daytime coverage | Inverter days over bound | Inverters |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for a, b in zip(m["months"], f["months"], strict=True):
        meter_verdict = (
            ("fails (" + ", ".join(a["reasons"]) + ")")
            if a["failed"]
            else ("passes" if a["judged"] else "not judged")
        )
        inv_verdict = "fails (" + ", ".join(b["reasons"]) + ")" if b["failed"] else "passes"
        fmt = lambda v: "–" if v is None else f"{v:.3f}"  # noqa: E731
        lines.append(
            f"| {a['month']} | {a['split']} | {a['comparable_days']} | {fmt(a['r'])} "
            f"| {fmt(a['r_over_ref'])} | {a['exceed_days']} | {meter_verdict} "
            f"| {b['daytime_coverage']:.3f} | {b['exceed_days']} | {inv_verdict} |"
        )
    lines += [
        "",
        f"Meter: **{'passes' if m['passes'] else 'fails'}**. "
        f"Inverter total: **{'passes' if f['passes'] else 'fails'}**. "
        f"Power signal used in {version}: **{result['signal']}**.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    plants = load_plants(CONFIG)
    results = {pid: run_plant(p) for pid, p in plants.items()}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(results, indent=2))
    for pid, r in results.items():
        print(render(pid, r))


if __name__ == "__main__":
    main()
