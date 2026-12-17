# Pre-registration v0.3: the v0.2 test again, with the data checks it lacked

*Written and committed before any v0.3 code exists, before the data checks below are run, and
before any forecast for 2025 is made.*

v0.2 ([`results_v0.2.md`](results_v0.2.md)) met only its calibration criterion. The cause, found
after its test, was plant 9068's 2024 meter series, which disagreed with the plant's own inverters.
Its write-up committed future pre-registrations here to three changes. This one makes them:

1. **Check each plant's power against an independent signal before the test,** with a rule
   written here and the result recorded before any forecast.
2. **Tighten the power validity bound** from 1.5 × DC capacity to a bound fitted on training data.
3. **Pre-register a fallback signal** for a plant whose meter fails the check.

The questions, models, baselines, metrics and criteria are v0.2's, unchanged, on new test data.

## What has already been seen

- **Plant 9068, January–April 2025:** the v0.2 diagnosis printed monthly medians of the daily peak
  of the meter and of the inverter total, through April 2025 (meter about 0.46 of the inverters in
  January and February 2025, 0.73 in March, 1.03 in April). So it is already expected that 9068's
  meter fails the check below and its fallback is used. No forecast or score for 2025 has been
  made for either plant.
- **Plant 2107, 2025 files (structure only):** the files named "2025" run from 2024-02-01 to
  2025-12-31. The meter file uses local time, as before; the irradiance and environment files use
  a `utc_measured_on` column, in UTC. Checked against the 2024 files over their overlap: after
  converting UTC to Pacific time, irradiance is identical in every month and the meter is identical
  with no conversion. Ambient temperature is identical through 2024-11-01, but from 2024-11-02 to
  2024-11-30 the two files hold different values (correlation 0.70, no time shift explains it);
  ambient temperature feeds no model, and the earlier file is kept as for every overlap. The
  inverter files (`2107_electrical_data*.csv`, local time, 5-minute) are identical on their overlap
  (February–November 2024), cover every month of 2025, and have no data from 2023-11-08 to
  2023-12-31; the first file spells one column `inv_15_ac_power_iinv_149653`, so columns are
  matched by sensor id. Plant 2107's meter has not been compared with its inverters for any year.

## Data and splits

Same plants and cleaning as v0.2, with the 2025 files and per-inverter AC power added
(`configs/plants_v03.yaml`; v0.1 and v0.2 keep their own configuration). Where files overlap,
the earlier-published file's reading is kept. Files with a `utc_measured_on` column are read as
UTC; files with `measured_on` as local time, as before.

| Plant | Train | Validation | Test |
|---|---|---|---|
| 2107 Arbuckle, CA (fixed tilt, 24 inverters) | 2017 – 2023 | 2024 | **2025-01 – 2025-12** |
| 9068 Kersey, CO (tracker, 2 inverters) | 2017 – 2023 | 2024 | **2025-01 – 2025-04** (all published) |

Splits are calendar years in local time. Scoring is v0.2's: daytime, measured power, not an
outage day, whole feature window inside the partition, every forecast on the same intervals.

## The data check (run before the test, result recorded below before any forecast)

For each plant, the **primary signal** is the meter (as in v0.1 and v0.2) and the **independent
signal** is the sum of the plant's inverters' AC power.

- For each local day, take the daily maximum of each signal. A day is **comparable** when the
  inverter total's daily maximum is at least 20% of DC capacity and both signals have data.
- For each local calendar month, **r** = the median over comparable days of
  (meter daily maximum / inverter-total daily maximum). The **reference** r_ref is the median of
  r over all training months with at least 10 comparable days.
- **A month fails** if it has at least 10 comparable days and r differs from r_ref by more than 10%
  (r / r_ref outside 0.90–1.10), or if on more than 3 days the meter exceeds the validity bound
  below. Months with fewer than 10 comparable days are reported, not judged.
- **A plant passes** if no validation or test month fails. Then its power signal is the meter.
- **A plant that fails uses the fallback, the inverter total, for every split** (train,
  validation and test), so the model never mixes two signals. The fallback must itself pass:
  in every validation and test month, at least 80% of daytime intervals have a value and on no more
  than 3 days does it exceed its own validity bound. If the fallback fails too, the plant is
  excluded from the test and that is reported.

**Validity bound (replaces 1.5 × DC capacity):** a 15-minute reading above 1.1 times the
training-period 99.9th percentile of the same signal is invalid and treated as missing.

The check's full output (r per month, failing months, the signal chosen) is committed in
`reports/datacheck_v0.3.md` before any 2025 forecast is made.

## Models, baselines, metrics

Unchanged from v0.2 (`preregistration_v0.2.md`), including its amendment: LightGBM quantile
regression (19 levels, fixed settings, `force_col_wise=True`), the PeEn, CH-PeEn and SP-Err
baselines, CRPS and coverage, the v0.1 point pipeline for S1, smart persistence for S2, and
day-block bootstrap intervals (1,000 resamples, seed 0). Horizons 15 minutes, 1 hour and 4 hours.

## Criteria (v0.2's, at 1 hour, on the test periods above)

- **P1:** CRPS skill with a 95% interval entirely above 0 against each of PeEn, CH-PeEn and
  SP-Err, on both plants.
- **P2:** central 90% interval coverage between 0.85 and 0.95 on both plants.
- **S1:** point-model RMSE skill against smart persistence with a 95% interval above 0 on both
  plants.
- **S2:** at plant 9068, the median forecast's MAE skill against smart persistence with a 95%
  interval above 0 (reported for 2107 too).

Each criterion gets its own verdict. Everything else is reported whatever the outcome, including
which signal each plant used and why.

## Limits stated in advance

- Plant 9068's test covers only January–April 2025, all that is published: about 120 days of
  winter and spring, so its intervals will be wider and its result says nothing about summer.
- Plant 9068's result will rest on the fallback signal, as expected above. That signal is
  measured at the inverters, before the export limit, not at the revenue meter.

## Commitments

- The test is run once, after this file, the data-check result and the code are committed and
  pushed. A failed criterion is reported as failed.
- Changes after the test are limited to demonstrable bugs, each recorded with its effect.

## Amendments

**2026-12-17, before the data check was run and before any v0.3 model code (definitions made
precise while writing the check).** Writing the loader showed that, in 2025, plant 2107 has at
least one of its 24 inverters missing in 38% of midday 5-minute rows (one inverter missing on
most rows from August 2025; all present on 99% of rows before). Requiring every inverter would
leave August–December 2025 with too few comparable days to judge. This was seen in the inverter
files alone; the meter was not compared with them. The definitions used are:

- **Inverter total:** at each raw timestamp, the sum over inverters with a value, scaled by
  (number of inverters / number with a value), when at least 90% of the inverters have a value;
  otherwise missing. For 2107 (24 identical inverters, each peaking at 30.1 kW in 2024 and 2025)
  that is at least 22 of 24; for 9068 (2 inverters) both. A down inverter scaled in this way
  would move the ratio r by at most 1/22, under half the 10% band.
- **Daily maxima** in the check use the cleaned 15-minute means (v0.2 cleaning, before the new
  bound), outage days included, so a meter that reads near zero still counts against it.
- **The 99.9th percentile** for the validity bound is over all non-missing 15-minute values of that
  signal in the training years (night included). A day "exceeds the bound" if any of its
  15-minute values does.
- **Daytime intervals** for the fallback's coverage test are those with apparent solar zenith
  below 85°, the daytime definition scored in v0.1 and v0.2.

**2026-12-17, after the data check and before any v0.3 model code or forecast: judging the
criteria with one plant.** The data check ([`datacheck_v0.3.md`](datacheck_v0.3.md)) excluded
plant 2107 by the rule above: its meter fails in May–August 2025 and its inverter total fails the
coverage rule in September 2025. The criteria were worded "on both plants", which an excluded
plant makes impossible as written. Decided before any forecast exists:

- P1, P2, S1 and S2 are each judged on plant 9068 alone, using its inverter total for every split,
  and each verdict is labelled **one plant**. A one-plant verdict is not comparable with v0.2's
  two-plant verdicts and says nothing about plant 2107.
- Plant 2107 is not forecast in v0.3, on validation or test data; its 2025 data are reported only
  in the data check.
- Nothing else changes: models, baselines, horizons, metrics, intervals and thresholds are as above.
  The validity bound (1.1 times the training 99.9th percentile of the inverter total) is applied
  to the 15-minute values used for forecasting, after outage days are blanked as in v0.2.
