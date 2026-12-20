"""Run the v0.4 data check (reports/preregistration_v0.4.md) on plant 9069 and record which power
signal it uses. Run once, before any v0.4 forecast; writes artifacts/v04_datacheck.json and prints
the tables for reports/datacheck_v0.4.md.

    python scripts/run_datacheck_v04.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from solarcast.clearsky import solar_geometry
from solarcast.data import load_plant, load_plants
from solarcast.datacheck import check_fallback, check_meter, decide, judged_months

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_datacheck_v03 import render  # noqa: E402  (same tables as v0.3)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "plants_v04.yaml"
RAW = ROOT / "data" / "raw"
OUT = ROOT / "artifacts" / "v04_datacheck.json"
TRAIN_LAST, VALIDATION_YEAR, TEST_LAST = 2021, 2022, "2023-10"
# r_ref from the training months of the meter in service in the judged months (meter 2).
REF_MONTHS = ("2020-03", "2021-12")


def main() -> None:
    plant = load_plants(CONFIG)["9069"]
    meter = load_plant(plant, RAW, "power", blank_outages=False)["power_kw"]
    inverters = load_plant(plant, RAW, "inverters", blank_outages=False)["power_kw"]
    zenith = solar_geometry(plant, inverters.index)["zenith"]
    months = judged_months(TEST_LAST, VALIDATION_YEAR)
    m = check_meter(
        meter,
        inverters,
        plant.timezone,
        plant.capacity_kw_dc,
        months,
        train_last=TRAIN_LAST,
        validation_year=VALIDATION_YEAR,
        ref_months=REF_MONTHS,
    )
    f = check_fallback(inverters, zenith, plant.timezone, months, TRAIN_LAST, VALIDATION_YEAR)
    result = {"meter": m, "fallback": f, "signal": decide(m, f)}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"9069": result}, indent=2))
    print(render("9069", result, "v0.4"))
    print(f"r_ref months: {REF_MONTHS[0]} to {REF_MONTHS[1]} (meter 2).")


if __name__ == "__main__":
    main()
