# v0.4 data check: result

*Run once on 2026-12-20 with `scripts/run_datacheck_v04.py` (code at commit 705b0d6), as
pre-registered in [`preregistration_v0.4.md`](preregistration_v0.4.md). Committed before any v0.4
model code was written and before any forecast was made.*

## Outcome by the rule

| Plant | Meter vs inverters | Inverter total (fallback) | Signal by the rule |
|---|---|---|---|
| 9069 Social Circle | **fails**: Feb–Jul 2023, r / r_ref 1.107–1.431 | passes all 22 months | inverter total |

The meter keeps its usual ratio to the inverters (about 0.97, after losses) to within 1% in every
month to November 2022 (r / r_ref 0.992–1.000) and within 2.5% in December 2022 and January 2023. From February 2023 the meter reads **more** than
the inverters: 40% more in February (r / r_ref 1.431), 25–32% in March–April, 8–21% in May–July,
then about 4% from August to October (r / r_ref 1.06, inside the band).

## Tables

### Plant 9069

r_ref = 0.9754 (median of 21 training months); meter bound 35521.2 kW; inverter-total bound 36195.57 kW.

| Month | Split | Comparable days | r | r / r_ref | Meter days over bound | Meter | Inverter daytime coverage | Inverter days over bound | Inverters |
|---|---|---|---|---|---|---|---|---|---|
| 2022-01 | validation | 26 | 0.975 | 1.000 | 0 | passes | 0.997 | 0 | passes |
| 2022-02 | validation | 26 | 0.975 | 1.000 | 0 | passes | 1.000 | 0 | passes |
| 2022-03 | validation | 30 | 0.975 | 1.000 | 0 | passes | 1.000 | 0 | passes |
| 2022-04 | validation | 29 | 0.975 | 0.999 | 0 | passes | 1.000 | 0 | passes |
| 2022-05 | validation | 24 | 0.974 | 0.998 | 0 | passes | 1.000 | 0 | passes |
| 2022-06 | validation | 30 | 0.969 | 0.993 | 0 | passes | 1.000 | 0 | passes |
| 2022-07 | validation | 31 | 0.968 | 0.992 | 0 | passes | 1.000 | 0 | passes |
| 2022-08 | validation | 31 | 0.968 | 0.993 | 0 | passes | 1.000 | 0 | passes |
| 2022-09 | validation | 29 | 0.969 | 0.993 | 0 | passes | 1.000 | 0 | passes |
| 2022-10 | validation | 23 | 0.969 | 0.993 | 0 | passes | 1.000 | 0 | passes |
| 2022-11 | validation | 26 | 0.969 | 0.993 | 0 | passes | 1.000 | 0 | passes |
| 2022-12 | validation | 18 | 1.000 | 1.025 | 0 | passes | 1.000 | 0 | passes |
| 2023-01 | test | 24 | 1.000 | 1.025 | 0 | passes | 1.000 | 0 | passes |
| 2023-02 | test | 23 | 1.396 | 1.431 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2023-03 | test | 28 | 1.324 | 1.358 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2023-04 | test | 28 | 1.246 | 1.277 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2023-05 | test | 31 | 1.079 | 1.107 | 0 | fails (ratio) | 0.998 | 0 | passes |
| 2023-06 | test | 30 | 1.212 | 1.243 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2023-07 | test | 31 | 1.185 | 1.215 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2023-08 | test | 30 | 1.037 | 1.063 | 0 | passes | 1.000 | 0 | passes |
| 2023-09 | test | 29 | 1.037 | 1.063 | 0 | passes | 1.000 | 0 | passes |
| 2023-10 | test | 29 | 1.040 | 1.066 | 0 | passes | 1.000 | 0 | passes |

Meter: **fails**. Inverter total: **passes**. Power signal used in v0.4 (by the rule): **inverters**.

r_ref months: 2020-03 to 2021-12 (meter 2).

Comparable days: the inverter total peaks at 20% of DC capacity or more and both signals have
data. r_ref is the median of meter 2's 21 training months with at least 10 comparable days.

## Diagnostic, not part of the rule: what changed at 9069

**1. Inverters at zero on bright middays** (11:00–14:00 local, the typical inverter above 300 kW):
median number of the 40 inverters reading under 5 kW.

| | Jan–Sep | Oct–Nov | Dec |
|---|---|---|---|
| 2021 (train) | 0 | 4–7 | 1 |

| 2022 (validation) | Jan–Mar | Apr–May | Jun–Oct | Nov | Dec |
|---|---|---|---|---|---|
| inverters at zero | 0 | 1 | 8–9 | 12 | 18 |

| 2023 (test) | Jan–Feb | Mar–Apr | May | Jun–Jul | Aug–Oct |
|---|---|---|---|---|---|
| inverters at zero | 18 | 14 | 9 | 13–14 | 8–9 |

No inverter is *missing* in these rows; they report zero. From June 2022 a fifth to nearly half of
the plant's inverters read zero at midday.

**2. Output per unit of sunlight** (median kW per kW/m² of plane-of-array irradiance, intervals with
POA of 800 W/m² or more), in thousands:

| Month | 2021 meter | 2021 inverters | 2022 meter | 2022 inverters | 2023 meter | 2023 inverters |
|---|---|---|---|---|---|---|
| Feb | 31.1 | 31.9 | 30.7 | 31.5 | 20.1 | 17.2 |
| Mar | 30.0 | 30.7 | 29.4 | 30.1 | 23.6 | 17.5 |
| Apr | 29.3 | 30.0 | 28.2 | 29.0 | 23.4 | 19.1 |
| Jun | 27.8 | 28.4 | 21.9 | 22.6 | 23.2 | 19.3 |
| Jul | 27.1 | 27.7 | 21.0 | 21.7 | 21.4 | 18.0 |
| Aug | 26.9 | 27.5 | 20.9 | 21.6 | 22.2 | 21.3 |
| Oct | 25.5 | 26.2 | 22.8 | 23.5 | 23.4 | 22.2 |

**Reading it.**

- **Through 2022, real outages.** Meter and inverters fall together (ratio steady at 0.97) as
  inverters go to zero, so from June 2022 the plant really produced about 10–22% less per unit
  of sunlight than in the same months of 2021. Both signals agree that it did.
- **February–July 2023, a disagreement the data cannot settle.** The inverter total stays low,
  tracking the number of inverters at zero, while the meter's output per unit of sunlight returns
  to about the level of August–October. Either some inverters report zero while still producing
  (the inverter total is wrong), or the meter over-reads (the meter is wrong). A meter cannot
  measure more than the inverters deliver, so one signal is wrong in those months.

The rule chose the inverter total because the meter is the signal it checks. Its fallback check
(coverage and bound) cannot see inverters that report zero. Both outcomes are therefore recorded
here before any forecast. How to proceed has to be decided, and written down as a dated
amendment, before any v0.4 model code or forecast.
