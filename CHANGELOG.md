# Changelog

## 0.4.0 (2026-12-20)

A fourth pre-registered experiment, on a cloudier climate, stopped by its data check before any
forecast.

### Results

- **Not run.** Plant 9069 (Social Circle, Georgia) fails the meter check in February–July 2023,
  reading 8–40% above its inverters, while 8–18 of its 40 inverters report zero at midday. One
  signal is wrong in 6 of 10 test months and the data cannot say which, so a dated amendment, made
  before any forecast, stopped the test (`reports/datacheck_v0.4.md`, `reports/results_v0.4.md`).
- **Protocol gap:** inverters reporting zero pass v0.3's fallback check. Future checks count them.

### Added

- `configs/plants_v04.yaml` and `scripts/run_datacheck_v04.py`.
- Loader: a meter replaced by another (columns listed in order, never overlapping) reads as one
  series. The data check takes its years and a reference window as parameters (v0.3's defaults
  unchanged).

## 0.3.0 (2026-12-18)

A third pre-registered experiment: an independent data check before the test, then v0.2's models
and criteria on 2025 data.

### Results

- **Data check (before any forecast):** plant 9068's meter fails against its inverters in 14 of 15
  judged months, so it is forecast on its inverter total for every split. Plant 2107's meter fails
  in May–August 2025 (12–17% below its inverters, which hold steady) and its inverter total fails
  the coverage rule in September 2025, so plant 2107 is excluded (`reports/datacheck_v0.3.md`).
- **All four criteria are met on plant 9068**, judged on one plant as decided before any forecast:
  at 1 hour on January–April 2025, CRPS skill +0.400 / +0.447 / +0.161 against PeEn / CH-PeEn /
  SP-Err, 90% coverage 0.918, point RMSE skill +0.152 and median MAE skill +0.132 against smart
  persistence, every 95% interval above zero (`reports/results_v0.3.md`).
- **Amendments, both before any forecast:** (1) the data-check definitions, including an inverter
  total that tolerates one missing 2107 inverter; (2) the one-plant verdicts.

### Added

- `solarcast.datacheck` and `scripts/run_datacheck_v03.py`: the meter-vs-inverter check, the
  validity bound (1.1 x training 99.9th percentile) and the fallback rule.
- `scripts/run_v03.py` and `configs/plants_v03.yaml` (2107's 2025 files, both plants' inverters).
- Loader: files with `utc_measured_on` are read as UTC, columns are matched by sensor id when a
  file spells them differently, per-inverter power is summed into a plant total, and outage days
  can be kept. On the v0.2 configuration its output is identical to v0.2's.

## 0.2.0 (2026-10-23)

A second pre-registered experiment: probabilistic forecasts and a replication, tested on 2024,
a year published after v0.1.

### Results

- **Only the calibration criterion is met.** At 1 hour the quantile model's 90% intervals cover
  0.897 (plant 2107) and 0.889 (plant 9068) of actual values (P2). At plant 2107 it beats PeEn,
  CH-PeEn and SP-Err on CRPS (+0.390, +0.528, +0.246), the v0.1 point result replicates (+0.125
  RMSE skill vs smart persistence) and the median forecast beats smart persistence by MAE
  (+0.203). At plant 9068 it loses to SP-Err (−0.198), the point model loses to smart persistence
  (−0.108) and the median loses by MAE (−0.279), so P1, S1 and S2 are not met
  (`reports/results_v0.2.md`).
- **Cause, found after the test:** plant 9068's published 2024 meter series reads about half of
  the plant's inverter total from January to July and zero or impossible spikes from August,
  while the inverters run normally. A post-hoc re-run on the inverter total passes all four
  criteria at 9068; it was chosen after the result, so the verdicts stand.
- **Protocol lesson:** the pre-test check of the 2024 files was structural only. Future
  pre-registrations here check new data against an independent signal and pre-register a fallback.
- **Pre-test amendment:** LightGBM's histogram method is fixed (`force_col_wise=True`), because
  its automatic choice depends on machine load and changed one v0.1 number in the sixth decimal.

### Added

- `solarcast.probabilistic`: LightGBM quantile regression (19 levels) and the PeEn, CH-PeEn and
  SP-Err baselines; CRPS, coverage, interval width and reliability, with day-block intervals.
- `scripts/run_v02.py` (the pre-registered run) and `scripts/explore_9068_inverters.py`
  (post-hoc, labelled as such).
- The loader reads one signal from several files; the 2024 files are configured.

## 0.1.0 (2026-10-22)

First release: the pre-registered experiment and its result.

### Results

- **Pre-registered criterion met.** On January–October 2023, never used for fitting or model
  choice, the selected model's 1-hour RMSE skill against smart persistence is +0.142
  (95% day-block interval +0.124 to +0.160) at plant 2107 and +0.107 (+0.090 to +0.123) at plant
  9068. It beats smart persistence at 15 minutes, 1 hour and 4 hours on both plants, and
  climatology at 4 hours (`reports/results.md`).
- The first test run scored all of 2023 instead of the pre-registered January–October; the split
  was corrected and the test re-run, with a negligible difference. Both runs are reported.
- By mean absolute error, the model is worse than smart persistence at plant 9068 at 15 minutes
  (−0.071) and 1 hour (−0.048); it cuts large errors more than typical ones there.
- A code review after the test run fixed four issues (outage-day count, scoring window, MAE skill
  not computed, timestamp column by position). No score changed; each fix and its effect is
  recorded in `reports/results.md`.

### Added

- Data loader for two DOE 2023 Solar Data Prize plants (OEDI PVDAQ): local-time timestamps with
  daylight saving converted to UTC, sentinels and invalid readings removed, dead irradiance
  sensors and outage days detected (`data/README.md` records what the checks found).
- pvlib clear-sky reference for fixed-tilt and single-axis tracker plants.
- Baselines: persistence, smart persistence, climatology.
- Ridge and LightGBM candidates on lagged clear-sky index, clear-sky, solar-position and calendar
  features, selected on 2022; an irradiance-sensor variant reported alongside.
- Day-block bootstrap intervals and a one-command runner (`scripts/run_experiment.py`).
