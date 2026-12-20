# Results v0.4: the generalisation test that the data stopped

*Pre-registration: [`preregistration_v0.4.md`](preregistration_v0.4.md) (pushed before any v0.4
code). Data check: [`datacheck_v0.4.md`](datacheck_v0.4.md). No v0.4 forecast was made.*

v0.4 was to test whether the method generalises to a cloudier climate: plant 9069, a 38.7 MW
fixed-tilt farm in Social Circle, Georgia, the only remaining usable plant in the DOE 2023 Solar
Data Prize. The pre-registered data check ran first, and its result stopped the test.

## Summary

- **The meter failed the check.** It keeps its usual ratio to the inverter total (about 0.97) to within 1%
  in every month to November 2022, then reads 8–40% *above* it from February to July 2023 (r / r_ref 1.11–1.43).
- **The fallback looked wrong too.** From June 2022, 8–18 of the plant's 40 inverters report zero
  on bright middays. Through 2022 meter and inverters fall together, so those were real outages.
  In February–July 2023 the inverter total stays low while the meter's output per unit of
  sunlight recovers. One of the two signals is wrong in 6 of the 10 test months, and the data
  cannot say which.
- **So the test was not run.** Choosing either signal would have meant making a judgement after
  seeing the check that the data cannot support. The decision was written down as a dated
  amendment before any v0.4 model code or forecast existed.
- **The answer to "does it generalise?" is therefore: not tested.** v0.4's result is a data
  finding, and a gap in the v0.3 protocol.

## What the protocol missed

v0.3's fallback check asks whether the inverter total has values (coverage) and whether they are
plausible (a bound). Inverters that report **zero** pass both. The check also assumed that a
meter failing against its inverters means the meter is wrong; here the meter reads *more* than
the inverters, which no working meter can, so the fault could be on either side.

Future pre-registrations here will:

1. count inverters reporting zero while the rest of the plant produces, as part of the fallback
   check;
2. treat a meter reading above its inverters beyond the band as a disagreement that neither signal
   survives without independent evidence.

## Also found

- **Two meters, one after the other:** meter 1 from February 2016 to April 2019, meter 2 from
  March 2020; no meter data in between. The loader now reads such a pair as one series.
- **Real availability loss from mid-2022:** output per unit of sunlight 10–22% below 2021 from June
  2022, with both signals agreeing. Even with clean data, the test would have measured robustness
  to a plant losing part of its capacity as much as robustness to climate.
- **Plant 7333**, the prize's last plant, is a 258 MW western plant with 273 GB of 10-second data: no
  new climate and impractical here.

## What this means for the project

Across four experiments, every plant tested has had a published power series that failed an
independent check at some point (2105's meter file is a copy of its wind-speed file; 9068 in
2024; 2107 in 2025; 9069 in 2023). The method's results stand where the data passed: v0.1 on both
plants, v0.2 at 2107, v0.3 at 9068. Generalisation needs a different source of plants.

## Reproducibility

```bash
pip install -e ".[dev]"
# download the 9069 files listed in data/README.md
python scripts/run_datacheck_v04.py   # the data check; no forecast is made for v0.4
```
