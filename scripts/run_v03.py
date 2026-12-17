"""Run the v0.3 experiment (reports/preregistration_v0.3.md, with its amendments).

    python scripts/run_v03.py --split validation      # development checks (2024)
    python scripts/run_v03.py --split test            # the single test run (Jan-Apr 2025)

Plant 9068 only, on its inverter total (the data check, reports/datacheck_v0.3.md, excluded
plant 2107). Same models, baselines, metrics and criteria as v0.2, with train <= 2023.
Writes artifacts/v03_<split>.json and prints a Markdown summary with one-plant verdicts.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from solarcast import experiment, probabilistic
from solarcast.data import load_plant, load_plants
from solarcast.datacheck import apply_bound

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_v02 import HORIZONS, render  # noqa: E402  (same tables and verdict rules as v0.2)

ROOT = Path(__file__).resolve().parents[1]
SPLITS = {"train": (None, 2023), "validation": (2024, 2024), "test": (2025, 2025)}
# From the data check: plant -> (power signal, last test month). 2107 is excluded.
PLANTS = {"9068": ("inverters", 4)}
SIGNAL_NAMES = {"power": "meter", "inverters": "inverter total"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["validation", "test"], required=True)
    parser.add_argument("--raw-dir", default=ROOT / "data" / "raw")
    parser.add_argument("--plants", default=ROOT / "configs" / "plants_v03.yaml")
    parser.add_argument("--out", default=ROOT / "artifacts")
    args = parser.parse_args()

    plants = load_plants(args.plants)
    results, bounds = {}, {}
    for pid, (signal, last_month) in PLANTS.items():
        plant = plants[pid]
        frame, bound, blanked = apply_bound(
            load_plant(plant, args.raw_dir, power_signal=signal), plant.timezone
        )
        p = experiment.prepare(
            plant,
            frame,
            include_test=args.split == "test",
            splits=SPLITS,
            test_last_month=last_month,
        )
        bounds[pid] = {"signal": signal, "bound_kw": round(bound, 2), "blanked": blanked}
        results[pid] = {
            "power_signal": bounds[pid],
            "counts": experiment.data_counts(p, args.split),
            "probabilistic": {
                str(h): v for h, v in probabilistic.evaluate(p, args.split, HORIZONS).items()
            },
            "point": {str(h): v for h, v in experiment.evaluate(p, args.split, HORIZONS).items()},
        }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"v03_{args.split}.json").write_text(json.dumps(results, indent=2, default=str))
    text = render(results, args.split).replace("## v0.2 results", "## v0.3 results")
    text = text.replace("### Verdicts (1 hour)", "### Verdicts (1 hour, one plant: 9068)")
    for pid, b in bounds.items():
        text += (
            f"\n\nPlant {pid}: power is the {SIGNAL_NAMES[b['signal']]}; "
            f"validity bound {b['bound_kw']} kW blanked {b['blanked']} 15-minute values."
        )
    print(text)


if __name__ == "__main__":
    main()
