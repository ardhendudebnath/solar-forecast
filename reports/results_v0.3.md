# Results v0.3: the data check first, then one test on 2025

*Pre-registration: [`preregistration_v0.3.md`](preregistration_v0.3.md) (pushed before any v0.3
code, with two amendments, both made before any forecast). Data check:
[`datacheck_v0.3.md`](datacheck_v0.3.md). Test run once on 2026-12-17 from commit d304db3.*

v0.2 failed three of its four criteria because plant 9068's 2024 meter was wrong, which a check
against the plant's own inverters would have caught before the test. v0.3 added that check, a
tighter power bound and a pre-registered fallback signal, then ran v0.2's models, baselines and
criteria unchanged on 2025 data.

## Summary

- **The data check changed both plants.** Plant 9068's meter failed, as expected, so it was
  forecast on its inverter total for every split. **Plant 2107's meter also failed**, which was
  not expected: in May–August 2025 it reads 12–17% below the plant's inverters, after matching them
  to within 0.3% in every earlier checked month. Its inverter total then failed the coverage rule
  in September 2025 (5–6 of 24 inverters silent for 8 days), so by the pre-registered rule plant
  2107 was excluded from the test.
- **On plant 9068, all four criteria are met** at 1 hour on January–April 2025: CRPS skill +0.161
  against the strongest baseline (SP-Err), 90% interval coverage 0.918, point RMSE skill +0.152
  and median MAE skill +0.132 against smart persistence, every 95% interval clear of zero.
- **These are one-plant verdicts** (amendment 2), on 120 days of winter and spring, and on the
  inverter total rather than the revenue meter. They say nothing about plant 2107 or about summer.

## The data check

| Plant | Meter vs inverters | Inverter total | Signal used |
|---|---|---|---|
| 2107 Arbuckle | fails May–Aug 2025 (r / r_ref 0.835–0.880) | fails Sep 2025 (daytime coverage 0.727 < 0.80) | **excluded** |
| 9068 Kersey | fails 14 of 15 judged months | passes all 16 months | **inverter total** |

Full month-by-month tables, and a diagnostic showing that at 2107 the meter moved while the
inverters held steady, are in [`datacheck_v0.3.md`](datacheck_v0.3.md).

## The pre-registered result: plant 9068, January–April 2025

Power is the inverter total; the validity bound (4,064.9 kW, 1.1 times the training 99.9th
percentile) blanked no values. Train 2017–2023, validation 2024, test 2025-01-01 to 2025-04-30.

| Horizon | CRPS, % of capacity: model / PeEn / CH-PeEn / SP-Err | CRPS skill vs PeEn | vs CH-PeEn | vs SP-Err | 90% coverage | 80% coverage | 90% width, % cap |
|---|---|---|---|---|---|---|---|
| 15 min | 3.33 / 7.97 / 11.47 / 3.77 | +0.583 (+0.549 to +0.614) | +0.710 (+0.674 to +0.744) | +0.118 (+0.106 to +0.130) | 0.916 (0.904 to 0.927) | 0.828 | 22.2 |
| **1 hour** | 6.34 / 10.57 / 11.46 / 7.55 | **+0.400** (+0.364 to +0.437) | **+0.447** (+0.396 to +0.498) | **+0.161** (+0.142 to +0.180) | **0.918** (0.902 to 0.932) | 0.848 | 38.4 |
| 4 hours | 10.14 / 13.65 / 11.46 / 12.19 | +0.257 (+0.220 to +0.292) | +0.115 (+0.070 to +0.161) | +0.169 (+0.142 to +0.195) | 0.915 (0.892 to 0.937) | 0.850 | 52.1 |

| Horizon | Point model (S1): selected, RMSE skill vs smart persistence | Median (S2): MAE skill vs smart persistence |
|---|---|---|
| 15 min | LightGBM, +0.056 (+0.045 to +0.066) | +0.058 (+0.045 to +0.072) |
| **1 hour** | LightGBM, **+0.152** (+0.133 to +0.171) | **+0.132** (+0.110 to +0.155) |
| 4 hours | Ridge, +0.242 (+0.209 to +0.268) | +0.175 (+0.131 to +0.215) |

Intervals: 95% day-block bootstrap (1,000 resamples, seed 0).

### Verdicts (1 hour, one plant: 9068)

| Criterion | Result | Verdict |
|---|---|---|
| P1: CRPS skill above 0 against PeEn, CH-PeEn and SP-Err | lowest bound +0.142 (SP-Err) | **met** |
| P2: 90% coverage within 0.85–0.95 | 0.918 | **met** |
| S1: point RMSE skill vs smart persistence above 0 | +0.152 (+0.133 to +0.171) | **met** |
| S2: median MAE skill vs smart persistence above 0 | +0.132 (+0.110 to +0.155) | **met** |

## Validation (2024), for comparison

The validation year is the year v0.2 tested on, now forecast from the inverter total. At 1 hour:
CRPS skill +0.366 / +0.412 / +0.149 against PeEn / CH-PeEn / SP-Err, coverage 0.869, point RMSE
skill +0.132, median MAE skill +0.102, every interval above zero. Nothing was changed after
validation. The 2024 numbers are close to v0.2's post-hoc inverter re-run (+0.132, 0.858, +0.128,
+0.079), which trained on data to 2022 rather than 2023.

## Reading the result

- **What it supports:** with a power signal that passes an independent check, v0.2's quantile
  model beats all three probabilistic baselines at plant 9068 and is calibrated, and the v0.1
  point result replicates there, on data published after the method was fixed. That is the
  out-of-sample confirmation v0.2's post-hoc re-run could not give.
- **Coverage ran high in 2025** (0.918 against 0.869 in 2024; the 80% interval covers 0.848): the
  intervals are slightly wide in winter and spring. Inside the band, but the direction is worth
  knowing.
- **What it does not support:** anything about plant 2107, summer, or revenue-meter power. At
  9068 the inverter total is measured before the roughly 3,500 kW export limit, so it is the plant's
  production, not what reaches the grid.
- **Known in advance:** the v0.2 diagnosis had printed 9068's monthly peak power for January–April
  2025, so it was expected that 9068 would use its inverter total (disclosed in the
  pre-registration). No 2025 forecast or score had been computed.

## Plant 2107: a new data problem

Plant 2107 passed every check in v0.1 and v0.2 and was the plant whose result held up in v0.2. In
2025 its revenue meter drops 12–17% against its inverters for four summer months, then sits about
4% low to December; per unit of sunlight, the inverters' output is unchanged. The cause is not
in the data: it could be the meter, losses between the inverters and the meter, or curtailment
at the meter. Without the v0.3 check, plant 2107's 2025 test would have scored forecasts against
it unnoticed. The check did its job on the plant nobody suspected.

## Data exclusions (test, plant 9068)

| | |
|---|---|
| Test days | 120 |
| Outage days (excluded) | 0 |
| Daytime intervals without power (excluded) | 103 of 4,955 |
| Intervals a forecast could not cover (1 hour) | 3 (PeEn, CH-PeEn, SP-Err), 24 (smart persistence) |

## Reproducibility

```bash
pip install -e ".[dev]"
# download the raw files listed in data/README.md, including the 2025 and electrical files
python scripts/run_datacheck_v03.py               # the data check (writes the tables above)
python scripts/run_v03.py --split validation
python scripts/run_v03.py --split test            # the single pre-registered test run
```
