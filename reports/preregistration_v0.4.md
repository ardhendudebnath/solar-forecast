# Pre-registration v0.4: does it generalise to a cloudier climate?

*Written and committed before any v0.4 code exists, before the data check below is run, and
before any value of plant 9069's power in 2022 or 2023 has been looked at.*

v0.1–v0.3 tested two plants in dry western climates (Arbuckle, California, and Kersey,
Colorado). v0.3's write-up named generalisation as the next step: a new plant, a cloudier climate,
the same method and the same data check. This experiment does that with the one remaining usable
plant in the DOE 2023 Solar Data Prize.

**The question:** on a plant in a humid subtropical climate, do v0.2's quantile model and v0.1's
point model still beat their baselines, with calibrated intervals, on a test year never used?
Nothing about the method changes; only the plant does.

## The plant

**9069, Simon Solar Farm, Social Circle, Georgia** (33.6762°N, 83.676°W, 330 m; Köppen *Cfa*,
humid subtropical). 38,687 kW DC, 40 inverters of 825 kW AC (33,000 kW), fixed tilt 20°, facing
south. Data 2016-02-17 to 2023-11-29, 5-minute. Time zone America/New_York.

The prize's other plants: 2105 is excluded (its meter file is a copy of its wind-speed file),
2107 and 9068 were used in v0.1–v0.3, and 7333 (257.6 MW, western US, 273 GB of 10-second data)
adds no new climate and is impractical here.

## What has already been seen (2026-12-20)

Structure and coverage, all years; values only in training years. No meter was compared with the
inverters for any year, and no value of power in 2022 or 2023 was examined.

- **Files and timestamps (all years).** `9069_meter_data.csv`, `9069_irradiance_data.csv`,
  `9069_environment_data.csv` and `9069_electrical_ac.csv`, each with a `measured_on` column. No
  duplicate timestamps, all sorted, 5-minute steps. Irradiance and inverter files skip the
  02:00 hour on spring-forward days (local time with daylight saving). From 2021 the meter file
  has a row for every 5-minute slot, including the non-existent 02:xx slots on spring-forward days.
- **Timing (training years only).** Meter and inverter total best match median plane-of-array
  irradiance at zero lag in January and July 2021 and in July 2016 (meter), January 2017 (meter)
  and July 2017 (inverters), so every file is local time with daylight saving. The non-existent
  02:xx meter rows hold night-time zeros and are dropped by the loader.
- **Two meters, one at a time (coverage only, all years).** `meter_1_ac_power_(kw)_meter_151040`
  has readings from 2016-02 to 2019-04 and `meter_2_ac_power_(kw)_meter_151053` from 2020-03 to
  2023-11; they never overlap. There is no meter data from 2019-04-04 to 2020-03-26.
- **Gap-filling (training years only).** Meter 2 in 2020–2021 repeats its previous midday value on
  1.4% of steps (meter 1 in 2016–2018: 4.7%) and continues a straight line on 0.1%, so it shows no
  sign of interpolation.
- **Inverter coverage (all years, counts only).** Share of midday rows with at least 36 of 40
  inverters reporting: 0.94–0.97 in 2016–2018, 1.000 in 2019–2023.

## Data and splits

The loader and cleaning are v0.3's (`configs/plants_v04.yaml`).

- **Power (primary): the revenue meter.** Meter 1's reading where it has one, else meter 2's
  (they never overlap), so one series covers the plant's whole history.
- **Independent signal and fallback: the inverter total** of the 40 inverters, as defined in v0.3
  amendment 1 (sum scaled by 40 / inverters reporting, when at least 36 report).
- **Irradiance:** the mean of the live plane-of-array sensors (3 pyranometers, 10 reference cells),
  used only for dead-sensor and outage-day rules, as before. **Ambient temperature:** weather
  station 01, sensor 1; it feeds no model.

| Train | Validation | Test |
|---|---|---|
| 2016-02 – 2021-12 | 2022 | **2023-01 – 2023-10** |

The test ends in October, as in v0.1: irradiance ends 2023-11-16 and the meter 2023-11-29.
Scoring is v0.2's: daytime (apparent zenith below 85°), measured power, not an outage day, whole
feature window inside the partition, every forecast on the same intervals.

## The data check (run before any forecast; result committed before any forecast)

v0.3's check, unchanged except for one point:

- Daily maxima of the cleaned 15-minute means, outage days included; a day is comparable when the
  inverter total peaks at 20% of DC capacity or more and both signals have data.
- Per local month, r = the median over comparable days of meter peak / inverter peak.
- **Changed from v0.3: r_ref is the median r over training months of the meter in service in the
  judged months** (meter 2: 2020-03 to 2021-12, months with at least 10 comparable days). A
  constant calibration difference between two different meters is not a fault; a change while
  one meter is in service is. Meter 1's training months are reported, not used.
- A validation or test month fails if it has at least 10 comparable days and r / r_ref is outside
  0.90–1.10, or if the meter exceeds its validity bound on more than 3 days. Thinner months are
  reported, not judged.
- The plant passes if no validation or test month fails, and then uses the meter. Otherwise it uses
  the inverter total for every split, which must cover at least 80% of daytime intervals and exceed
  its own bound on at most 3 days in every validation and test month; if it does not, the test is
  not run and that is the result.
- **Validity bound:** 15-minute values above 1.1 times the training 99.9th percentile of the
  signal used are treated as missing.

## Models, baselines, metrics

Unchanged from v0.2 and v0.3: LightGBM quantile regression (19 levels, fixed settings,
`force_col_wise=True`) on the v0.1 features; PeEn, CH-PeEn and SP-Err baselines; CRPS and interval
coverage; the v0.1 point pipeline (Ridge or LightGBM, chosen by validation RMSE) against smart
persistence; day-block bootstrap intervals (1,000 resamples, seed 0). Horizons 15 minutes, 1 hour
and 4 hours.

## Criteria (1 hour, plant 9069, test period above)

- **P1:** CRPS skill with a 95% interval entirely above 0 against each of PeEn, CH-PeEn and SP-Err.
- **P2:** central 90% interval coverage between 0.85 and 0.95.
- **S1:** point-model RMSE skill against smart persistence with a 95% interval above 0.
- **S2:** the median forecast's MAE skill against smart persistence with a 95% interval above 0.

Each criterion gets its own verdict. Everything else is reported whatever the outcome, including
the signal used and the result at 15 minutes and 4 hours.

## What would count as not generalising

Any criterion not met. In a cloudier climate persistence is a weaker baseline in absolute terms
but changes in cloud are more frequent, so it is not obvious in advance which way skill moves. A
result is reported as it comes out; there is no second plant to fall back on.

## Limits stated in advance

- One new plant. A pass shows the method transfers to one humid subtropical plant, not to all.
- Training has a year-long meter gap (April 2019 – March 2020) and spans two meters.
- 15-minute features and targets from 5-minute data, as for the other plants.

## Commitments

- The test runs once, after this file, the data-check result and the code are committed and
  pushed. A failed criterion is reported as failed.
- Changes before the test are fixes only, recorded below with dates. After the test, only
  demonstrable bugs, each recorded with its effect.

## Amendments

**2026-12-20, after the data check and before any v0.4 model code or forecast: the test is not
run.** The data check ([`datacheck_v0.4.md`](datacheck_v0.4.md)) failed the meter in
February–July 2023, where it reads 8–40% above the inverter total (r / r_ref 1.11–1.43), and the rule then chose the
inverter total. A diagnostic outside the rule showed that in those months 9–18 of the 40 inverters
report zero at bright middays while the meter's output per unit of sunlight is close to its
August–October level. A meter cannot deliver more than its inverters, so one of the two signals is
wrong in 6 of the 10 test months, and the data cannot say which. The fallback check (coverage and
bound) cannot detect inverters that report zero.

Decided before any forecast exists:

- **The v0.4 test is not run.** A score against either signal in those months would rest on a
  choice the data cannot justify, made after seeing the check. v0.4's result is the data check.
- No v0.4 model code is written and no 9069 forecast is made, on validation or test data.
- For future pre-registrations here, the fallback check also counts inverters reporting zero while
  the plant produces, and a meter reading above its inverters beyond the band is treated as a
  disagreement neither signal survives without independent evidence.
