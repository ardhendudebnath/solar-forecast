"""The v0.3 data check: each plant's meter against its own inverters, before any 2025 forecast.

Rules (``reports/preregistration_v0.3.md``, with its first amendment):

- Daily maxima of each signal's cleaned 15-minute means, per local day, outage days included.
  A day is *comparable* when the inverter total peaks at ``MIN_PEAK_FRACTION`` of DC capacity or
  more and both signals have data.
- Per local month, ``r`` = the median over comparable days of meter peak / inverter peak. The
  reference ``r_ref`` is the median ``r`` of training months with ``MIN_DAYS`` comparable days.
- A month fails if it has ``MIN_DAYS`` comparable days and ``r / r_ref`` is outside
  ``RATIO_BAND``, or if on more than ``MAX_EXCEED_DAYS`` days the meter exceeds its validity bound
  (``BOUND_FACTOR`` times its training ``BOUND_QUANTILE``). Thinner months are reported only.
- A plant passes if no validation or test month fails; otherwise it uses the inverter total for
  every split, which must itself cover ``MIN_DAYTIME_COVERAGE`` of daytime intervals and exceed
  its own bound on at most ``MAX_EXCEED_DAYS`` days in every validation and test month.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from solarcast.clearsky import SCORED_ZENITH

MIN_PEAK_FRACTION = 0.2
MIN_DAYS = 10
RATIO_BAND = (0.90, 1.10)
MAX_EXCEED_DAYS = 3
BOUND_FACTOR = 1.1
BOUND_QUANTILE = 0.999
MIN_DAYTIME_COVERAGE = 0.80
TRAIN_LAST_YEAR = 2023
VALIDATION_YEAR = 2024
TEST_YEAR = 2025


def local_dates(index: pd.DatetimeIndex, timezone: str) -> pd.DatetimeIndex:
    return index.tz_convert(timezone).tz_localize(None).normalize()


def local_months(index: pd.DatetimeIndex, timezone: str) -> pd.PeriodIndex:
    return index.tz_convert(timezone).tz_localize(None).to_period("M")


def validity_bound(
    power: pd.Series, timezone: str, last_train_year: int = TRAIN_LAST_YEAR
) -> float:
    """``BOUND_FACTOR`` times the training-years ``BOUND_QUANTILE`` of the 15-minute values."""
    train = power[local_months(power.index, timezone).year <= last_train_year].dropna()
    return float(BOUND_FACTOR * train.quantile(BOUND_QUANTILE))


def apply_bound(
    frame: pd.DataFrame, timezone: str, last_train_year: int = TRAIN_LAST_YEAR
) -> tuple[pd.DataFrame, float, int]:
    """Blank 15-minute power above the validity bound (v0.3's replacement for 1.5 x capacity).

    Returns the frame (attrs kept), the bound in kW and how many values it blanked.
    """
    bound = validity_bound(frame["power_kw"], timezone, last_train_year)
    over = frame["power_kw"] > bound
    out = frame.copy()
    out.loc[over, "power_kw"] = float("nan")
    out.attrs = dict(frame.attrs)
    return out, bound, int(over.sum())


def daily_max(power: pd.Series, timezone: str) -> pd.Series:
    out = power.groupby(local_dates(power.index, timezone)).max()
    out.attrs = {}  # the loader's outage-day list differs per signal; it is not needed here
    return out


def monthly_ratios(
    meter: pd.Series, inverters: pd.Series, timezone: str, capacity_kw: float
) -> pd.DataFrame:
    """Comparable days and the median meter/inverter peak ratio per local month."""
    days = pd.concat(
        {"meter": daily_max(meter, timezone), "inverters": daily_max(inverters, timezone)}, axis=1
    )
    comparable = days.notna().all(axis=1) & (days["inverters"] >= MIN_PEAK_FRACTION * capacity_kw)
    ratio = (days["meter"] / days["inverters"])[comparable]
    month = ratio.index.to_period("M")
    out = pd.DataFrame(
        {"comparable_days": ratio.groupby(month).size(), "r": ratio.groupby(month).median()}
    )
    return out


def exceed_days(power: pd.Series, bound: float, timezone: str) -> pd.Series:
    """Per local month, the number of local days with a 15-minute value above ``bound``."""
    over = daily_max(power, timezone) > bound
    return over.groupby(over.index.to_period("M")).sum().astype(int)


def daytime_coverage(power: pd.Series, zenith: pd.Series, timezone: str) -> pd.Series:
    """Per local month, the share of daytime intervals (zenith below 85°) with a value."""
    day = zenith.reindex(power.index) < SCORED_ZENITH
    has = power.notna()[day]
    return has.groupby(local_months(has.index, timezone)).mean()


def judged_months(test_last: str, validation_year: int = VALIDATION_YEAR) -> pd.PeriodIndex:
    """Validation and test months: the validation year, then the test year up to ``test_last``."""
    return pd.period_range(f"{validation_year}-01", test_last, freq="M")


def split_of(
    month: pd.Period, train_last: int = TRAIN_LAST_YEAR, validation_year: int = VALIDATION_YEAR
) -> str:
    if month.year <= train_last:
        return "train"
    return "validation" if month.year == validation_year else "test"


def check_meter(
    meter: pd.Series,
    inverters: pd.Series,
    timezone: str,
    capacity_kw: float,
    months: pd.PeriodIndex,
    train_last: int = TRAIN_LAST_YEAR,
    validation_year: int = VALIDATION_YEAR,
    ref_months: tuple[str, str] | None = None,
) -> dict:
    """The meter's check: per-month table, reference ratio and the plant's verdict.

    ``ref_months`` (first, last), inside the training years, limits the months r_ref is taken
    from (v0.4: the meter in service in the judged months); by default all training months.
    """
    ratios = monthly_ratios(meter, inverters, timezone, capacity_kw)
    in_ref = ratios.index.year <= train_last
    if ref_months is not None:
        first, last = (pd.Period(m, freq="M") for m in ref_months)
        in_ref &= (ratios.index >= first) & (ratios.index <= last)
    train = ratios[in_ref & (ratios["comparable_days"] >= MIN_DAYS)]
    r_ref = float(train["r"].median())
    bound = validity_bound(meter, timezone, train_last)
    over = exceed_days(meter, bound, timezone)
    rows = []
    for m in months:
        n = int(ratios["comparable_days"].get(m, 0))
        r = ratios["r"].get(m, np.nan)
        rel = float(r / r_ref) if n else float("nan")
        exceed = int(over.get(m, 0))
        judged = n >= MIN_DAYS
        reasons = []
        if judged and not RATIO_BAND[0] <= rel <= RATIO_BAND[1]:
            reasons.append("ratio")
        if exceed > MAX_EXCEED_DAYS:
            reasons.append("bound")
        rows.append(
            {
                "month": str(m),
                "split": split_of(m, train_last, validation_year),
                "comparable_days": n,
                "r": None if np.isnan(r) else round(float(r), 4),
                "r_over_ref": None if np.isnan(rel) else round(rel, 4),
                "exceed_days": exceed,
                "judged": judged,
                "failed": bool(reasons),
                "reasons": reasons,
            }
        )
    return {
        "r_ref": round(r_ref, 4),
        "train_months_used": int(len(train)),
        "bound_kw": round(bound, 2),
        "months": rows,
        "passes": not any(row["failed"] for row in rows),
    }


def check_fallback(
    inverters: pd.Series,
    zenith: pd.Series,
    timezone: str,
    months: pd.PeriodIndex,
    train_last: int = TRAIN_LAST_YEAR,
    validation_year: int = VALIDATION_YEAR,
) -> dict:
    """The inverter total's own check: daytime coverage and bound, per validation/test month."""
    bound = validity_bound(inverters, timezone, train_last)
    over = exceed_days(inverters, bound, timezone)
    cover = daytime_coverage(inverters, zenith, timezone)
    rows = []
    for m in months:
        c = float(cover.get(m, 0.0))
        exceed = int(over.get(m, 0))
        reasons = []
        if c < MIN_DAYTIME_COVERAGE:
            reasons.append("coverage")
        if exceed > MAX_EXCEED_DAYS:
            reasons.append("bound")
        rows.append(
            {
                "month": str(m),
                "split": split_of(m, train_last, validation_year),
                "daytime_coverage": round(c, 4),
                "exceed_days": exceed,
                "failed": bool(reasons),
                "reasons": reasons,
            }
        )
    return {
        "bound_kw": round(bound, 2),
        "months": rows,
        "passes": not any(row["failed"] for row in rows),
    }


def decide(meter_check: dict, fallback_check: dict | None) -> str:
    """The power signal the plant uses: ``meter``, ``inverters`` or ``excluded``."""
    if meter_check["passes"]:
        return "meter"
    if fallback_check is not None and fallback_check["passes"]:
        return "inverters"
    return "excluded"
