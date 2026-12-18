# v0.3 data check: result

*Run once on 2026-12-17 with `scripts/run_datacheck_v03.py` (code at commit 44ac213), as
pre-registered in [`preregistration_v0.3.md`](preregistration_v0.3.md) with its first amendment.
Committed before any v0.3 model code was written and before any 2025 forecast was made.*

The first attempt crashed before printing anything (pandas compared the two signals' outage-day
lists when combining them; fixed in 44ac213). There was no other run.

## Outcome

| Plant | Meter | Inverter total (fallback) | Power signal in v0.3 |
|---|---|---|---|
| 2107 Arbuckle | **fails**: May–Aug 2025, r / r_ref 0.835–0.880 | **fails**: Sep 2025 daytime coverage 0.727 | **excluded from the test** |
| 9068 Kersey | **fails**: 14 of 15 judged months (all but Apr 2025) | passes in all 16 months | **inverter total**, every split |

- **Plant 9068** came out as stated in advance: its meter disagrees with its inverters from January
  2024 to March 2025 (r / r_ref 0.52–0.69 from January to July 2024, near zero from August to
  December 2024 with readings over the bound on 17 days, 0.46–0.76 in January–March 2025). Its inverter total covers at least 83% of daytime intervals
  and stays under its bound in every month, so train, validation and test all use it.
- **Plant 2107 is new.** Its meter tracks its inverters to within 0.3% in every validation month and
  January–April 2025, then reads 12–17% low from May to August 2025 and about 4% low from
  September to December (inside the band). Its fallback would have been used, but from
  2025-09-23 to 2025-09-30 only 18–19 of its 24 inverters report, under the 90% needed for a total,
  so September 2025 has 0.727 of daytime intervals and the fallback fails. By the pre-registered
  rule, plant 2107 is excluded from the test.

## Tables

### Plant 2107

r_ref = 0.9817 (median of 72 training months); meter bound 775.81 kW; inverter-total bound 788.71 kW.

| Month | Split | Comparable days | r | r / r_ref | Meter days over bound | Meter | Inverter daytime coverage | Inverter days over bound | Inverters |
|---|---|---|---|---|---|---|---|---|---|
| 2024-01 | validation | 24 | 0.979 | 0.997 | 0 | passes | 1.000 | 0 | passes |
| 2024-02 | validation | 27 | 0.981 | 0.999 | 0 | passes | 1.000 | 0 | passes |
| 2024-03 | validation | 31 | 0.981 | 0.999 | 0 | passes | 1.000 | 0 | passes |
| 2024-04 | validation | 29 | 0.981 | 0.999 | 0 | passes | 1.000 | 0 | passes |
| 2024-05 | validation | 31 | 0.981 | 0.999 | 0 | passes | 1.000 | 0 | passes |
| 2024-06 | validation | 30 | 0.979 | 0.998 | 0 | passes | 1.000 | 0 | passes |
| 2024-07 | validation | 31 | 0.979 | 0.998 | 0 | passes | 1.000 | 0 | passes |
| 2024-08 | validation | 31 | 0.980 | 0.998 | 0 | passes | 1.000 | 0 | passes |
| 2024-09 | validation | 30 | 0.981 | 0.999 | 0 | passes | 1.000 | 0 | passes |
| 2024-10 | validation | 30 | 0.982 | 1.000 | 0 | passes | 1.000 | 0 | passes |
| 2024-11 | validation | 25 | 0.981 | 1.000 | 0 | passes | 0.959 | 0 | passes |
| 2024-12 | validation | 25 | 0.982 | 1.000 | 0 | passes | 1.000 | 0 | passes |
| 2025-01 | test | 29 | 0.983 | 1.001 | 0 | passes | 1.000 | 0 | passes |
| 2025-02 | test | 25 | 0.982 | 1.000 | 0 | passes | 1.000 | 0 | passes |
| 2025-03 | test | 31 | 0.981 | 0.999 | 0 | passes | 1.000 | 0 | passes |
| 2025-04 | test | 30 | 0.979 | 0.998 | 0 | passes | 0.993 | 0 | passes |
| 2025-05 | test | 31 | 0.836 | 0.852 | 0 | fails (ratio) | 0.984 | 0 | passes |
| 2025-06 | test | 30 | 0.835 | 0.850 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2025-07 | test | 31 | 0.820 | 0.835 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2025-08 | test | 31 | 0.864 | 0.880 | 0 | fails (ratio) | 0.978 | 0 | passes |
| 2025-09 | test | 22 | 0.938 | 0.956 | 0 | passes | 0.727 | 0 | fails (coverage) |
| 2025-10 | test | 30 | 0.940 | 0.958 | 0 | passes | 0.990 | 0 | passes |
| 2025-11 | test | 26 | 0.943 | 0.960 | 0 | passes | 0.991 | 0 | passes |
| 2025-12 | test | 18 | 0.941 | 0.959 | 0 | passes | 1.000 | 0 | passes |

Meter: **fails**. Inverter total: **fails**. Power signal used in v0.3: **excluded**.

### Plant 9068

r_ref = 0.9708 (median of 75 training months); meter bound 3919.14 kW; inverter-total bound 4064.87 kW.

| Month | Split | Comparable days | r | r / r_ref | Meter days over bound | Meter | Inverter daytime coverage | Inverter days over bound | Inverters |
|---|---|---|---|---|---|---|---|---|---|
| 2024-01 | validation | 30 | 0.666 | 0.686 | 0 | fails (ratio) | 0.993 | 0 | passes |
| 2024-02 | validation | 26 | 0.524 | 0.540 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2024-03 | validation | 0 | – | – | 0 | not judged | 1.000 | 0 | passes |
| 2024-04 | validation | 21 | 0.527 | 0.543 | 0 | fails (ratio) | 0.944 | 0 | passes |
| 2024-05 | validation | 31 | 0.504 | 0.519 | 0 | fails (ratio) | 0.955 | 0 | passes |
| 2024-06 | validation | 28 | 0.513 | 0.529 | 0 | fails (ratio) | 0.922 | 0 | passes |
| 2024-07 | validation | 31 | 0.521 | 0.536 | 0 | fails (ratio) | 0.976 | 0 | passes |
| 2024-08 | validation | 31 | 0.000 | 0.000 | 11 | fails (ratio, bound) | 0.999 | 0 | passes |
| 2024-09 | validation | 28 | 0.000 | 0.000 | 6 | fails (ratio, bound) | 0.831 | 0 | passes |
| 2024-10 | validation | 31 | 0.000 | 0.000 | 0 | fails (ratio) | 0.963 | 0 | passes |
| 2024-11 | validation | 29 | 0.001 | 0.001 | 0 | fails (ratio) | 0.997 | 0 | passes |
| 2024-12 | validation | 30 | 0.001 | 0.001 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2025-01 | test | 30 | 0.442 | 0.456 | 0 | fails (ratio) | 1.000 | 0 | passes |
| 2025-02 | test | 25 | 0.474 | 0.489 | 0 | fails (ratio) | 0.962 | 0 | passes |
| 2025-03 | test | 30 | 0.736 | 0.758 | 0 | fails (ratio) | 0.955 | 0 | passes |
| 2025-04 | test | 30 | 1.034 | 1.065 | 0 | passes | 0.999 | 0 | passes |

Meter: **fails**. Inverter total: **passes**. Power signal used in v0.3: **inverters**.


Comparable days: the inverter total peaks at 20% of DC capacity or more and both signals have
data. March 2024 at 9068 has no comparable days because the meter has no data that month.

## Diagnostic, not part of the rule: which 2107 signal moved

Median power per kW/m² of plane-of-array irradiance, intervals with POA of 800 W/m² or more:

| Month | 2023 meter | 2023 inverters | 2024 meter | 2024 inverters | 2025 meter | 2025 inverters |
|---|---|---|---|---|---|---|
| Apr | 682 | 709 | 672 | 688 | 687 | 721 |
| May | 674 | 700 | 690 | 706 | **604** | 686 |
| Jun | 645 | 692 | 648 | 663 | **583** | 681 |
| Jul | 528 | 638 | 643 | 658 | **581** | 690 |
| Aug | 687 | 705 | 608 | 620 | **558** | 681 |
| Sep | 658 | 672 | 590 | 601 | 655 | 703 |

The inverters' output per unit of sunlight is steady in 2025. The meter's falls, so the change
sits between the inverters and the revenue meter, or in the meter itself. A similar dip in July
2023 (meter 528 against inverters 638) lies in the training years and has little effect on r_ref,
the median over 72 months. The dataset's change logs (2025-10-26 and 2026-05-19) mention neither.

## What this means for the test

The pre-registration says an excluded plant is reported, not tested, but its criteria are each
worded "on both plants". How the criteria are judged with one plant must be settled, and written
down, before any 2025 forecast is made.
