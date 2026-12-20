import numpy as np
import pandas as pd

from solarcast.datacheck import (
    apply_bound,
    check_fallback,
    check_meter,
    decide,
    judged_months,
    monthly_ratios,
    validity_bound,
)

TZ = "America/Denver"
CAP = 1000.0


def _series(start: str, end: str, peak) -> pd.Series:
    """15-minute power with a midday bell; ``peak`` is a constant or a function of the day."""
    idx = pd.date_range(start, end, freq="15min", tz=TZ, inclusive="left")
    hours = idx.hour + idx.minute / 60
    shape = np.clip(np.sin((hours - 6) / 12 * np.pi), 0, None)
    day_peak = np.array([peak(d) if callable(peak) else peak for d in idx.normalize()])
    return pd.Series(day_peak * shape, index=idx.tz_convert("UTC"))


def _zenith(index: pd.DatetimeIndex) -> pd.Series:
    hours = index.tz_convert(TZ).hour
    return pd.Series(np.where((hours >= 7) & (hours < 17), 40.0, 95.0), index=index)


def test_ratio_is_the_median_over_comparable_days_only():
    inv = _series("2023-06-01", "2023-07-01", 800.0)
    meter = inv * 0.95
    meter["2023-06-10":"2023-06-12"] = 0.0  # three dead-meter days: in the median, outvoted
    inv_cloudy = inv.copy()
    inv_cloudy["2023-06-20":"2023-06-21"] = inv["2023-06-20":"2023-06-21"] * 0.1  # not comparable
    out = monthly_ratios(meter, inv_cloudy, TZ, CAP)
    assert out.loc[pd.Period("2023-06"), "comparable_days"] == 30 - 2
    assert np.isclose(out.loc[pd.Period("2023-06"), "r"], 0.95)


def test_bound_is_from_training_years_only():
    s = pd.concat(
        [_series("2023-06-01", "2023-06-08", 500.0), _series("2024-06-01", "2024-06-08", 5000.0)]
    )
    assert validity_bound(s, TZ) < 1.1 * 500.0 + 1e-9


def _plant_series(meter_factor_2025: float):
    inv = _series("2022-01-01", "2025-05-01", 800.0)
    meter = inv * 0.97
    meter["2025-02-01":"2025-03-01"] = inv["2025-02-01":"2025-03-01"] * meter_factor_2025
    return meter, inv


def test_a_meter_that_drifts_in_a_test_month_fails_and_the_fallback_is_used():
    meter, inv = _plant_series(0.5)
    months = judged_months("2025-04")
    m = check_meter(meter, inv, TZ, CAP, months)
    assert m["r_ref"] == 0.97
    failed = [row["month"] for row in m["months"] if row["failed"]]
    assert failed == ["2025-02"]
    f = check_fallback(inv, _zenith(inv.index), TZ, months)
    assert f["passes"]
    assert decide(m, f) == "inverters"


def test_a_steady_meter_passes():
    meter, inv = _plant_series(0.97)
    m = check_meter(meter, inv, TZ, CAP, judged_months("2025-04"))
    assert m["passes"] and decide(m, None) == "meter"


def test_spikes_above_the_bound_on_four_days_fail_a_month():
    meter, inv = _plant_series(0.97)
    for day in ["2024-08-03", "2024-08-09", "2024-08-15", "2024-08-21"]:
        meter[pd.Timestamp(f"{day} 12:00", tz=TZ).tz_convert("UTC")] = 3000.0
    m = check_meter(meter, inv, TZ, CAP, judged_months("2025-04"))
    row = next(r for r in m["months"] if r["month"] == "2024-08")
    assert row["exceed_days"] == 4 and row["reasons"] == ["bound"]
    assert not m["passes"]


def test_thin_months_are_reported_not_judged_and_a_gappy_fallback_fails():
    meter, inv = _plant_series(0.97)
    meter["2024-03-01":"2024-03-25"] = np.nan  # 6 comparable days left
    meter["2024-03-26":"2024-04-01"] = inv["2024-03-26":"2024-04-01"] * 0.3
    m = check_meter(meter, inv, TZ, CAP, judged_months("2025-04"))
    row = next(r for r in m["months"] if r["month"] == "2024-03")
    assert not row["judged"] and not row["failed"]
    inv_gap = inv.copy()
    inv_gap["2025-01-01":"2025-01-10"] = np.nan
    f = check_fallback(inv_gap, _zenith(inv.index), TZ, judged_months("2025-04"))
    assert [r["month"] for r in f["months"] if r["failed"]] == ["2025-01"]
    assert decide({"passes": False}, f) == "excluded"


def test_series_carrying_the_loaders_attrs_are_accepted():
    meter, inv = _plant_series(0.97)
    meter.attrs["outage_days"] = pd.DatetimeIndex(["2024-01-02"])
    inv.attrs["outage_days"] = pd.DatetimeIndex([])
    assert check_meter(meter, inv, TZ, CAP, judged_months("2025-04"))["passes"]


def test_apply_bound_blanks_only_values_above_the_training_bound():
    power = _series("2023-06-01", "2023-06-08", 500.0)
    power[pd.Timestamp("2023-06-03 12:00", tz=TZ).tz_convert("UTC")] = 2000.0
    frame = pd.DataFrame({"power_kw": power})
    frame.attrs["outage_days"] = pd.DatetimeIndex([])
    out, bound, n = apply_bound(frame, TZ)
    assert n == 1 and out["power_kw"].max() <= bound
    assert out["power_kw"].notna().sum() == frame["power_kw"].notna().sum() - 1
    assert "outage_days" in out.attrs


def test_years_and_reference_window_can_be_set():
    # A meter that reads 0.80 of the inverters until 2020-02, then 0.97 (a new meter).
    inv = _series("2018-01-01", "2023-11-01", 800.0)
    meter = inv * 0.97
    meter[:"2020-03-01"] = inv[:"2020-03-01"] * 0.80
    months = judged_months("2023-10", validation_year=2022)
    assert str(months[0]) == "2022-01" and str(months[-1]) == "2023-10"
    all_train = check_meter(meter, inv, TZ, CAP, months, train_last=2021, validation_year=2022)
    ref = check_meter(
        meter,
        inv,
        TZ,
        CAP,
        months,
        train_last=2021,
        validation_year=2022,
        ref_months=("2020-03", "2021-12"),
    )
    assert ref["r_ref"] == 0.97 and ref["passes"]
    assert all_train["r_ref"] < 0.97  # the old meter's months pull the reference down
    assert {r["split"] for r in ref["months"]} == {"validation", "test"}
    f = check_fallback(inv, _zenith(inv.index), TZ, months, train_last=2021, validation_year=2022)
    assert f["passes"] and f["months"][-1]["split"] == "test"
