import numpy as np
import pandas as pd
import pytest

from solarcast.data import (
    Plant,
    clean_power,
    drop_dead_days,
    inverter_total,
    load_plant,
    outage_days,
    resolve_column,
    to_utc,
)

TZ = "America/Denver"


def plant(**files) -> Plant:
    return Plant(
        plant_id="1",
        name="test",
        location="Somewhere, CO",
        timezone=TZ,
        latitude=40.0,
        longitude=-105.0,
        elevation_m=1500.0,
        capacity_kw_dc=1000.0,
        tracking=False,
        tilt=25.0,
        azimuth=180.0,
        files=files,
    )


def test_to_utc_handles_daylight_saving_both_ways():
    # 2021-11-07 01:30 happens twice in Denver: first as MDT (07:30 UTC), then MST (08:30 UTC).
    local = pd.Series(
        ["2021-11-07 00:30", "2021-11-07 01:30", "2021-11-07 01:30", "2021-11-07 02:30"]
    )
    utc = to_utc(local, TZ)
    assert [t.strftime("%H:%M") for t in utc] == ["06:30", "07:30", "08:30", "09:30"]
    # 2021-03-14 02:30 does not exist in Denver: dropped rather than guessed.
    gap = to_utc(pd.Series(["2021-03-14 01:30", "2021-03-14 02:30", "2021-03-14 03:30"]), TZ)
    assert gap.isna().tolist() == [False, True, False]
    # Summer is UTC-6, winter UTC-7.
    assert to_utc(pd.Series(["2021-07-01 12:00"]), TZ)[0].hour == 18
    assert to_utc(pd.Series(["2021-01-01 12:00"]), TZ)[0].hour == 19


def test_clean_power_keeps_standby_as_zero_and_drops_invalid():
    s = pd.Series([-5.0, -100.0, 500.0, 3276.7])
    out = clean_power(s, capacity_kw=1000.0)
    assert out.iloc[0] == 0.0  # small night-time draw
    assert np.isnan(out.iloc[1])  # beyond standby: invalid
    assert out.iloc[2] == 500.0
    assert np.isnan(out.iloc[3])  # above 1.5 x capacity: a sentinel, not power


def _day(day: str, values) -> pd.Series:
    idx = pd.date_range(f"{day} 00:00", periods=len(values), freq="1h", tz=TZ).tz_convert("UTC")
    return pd.Series(values, index=idx, dtype=float)


def test_dead_sensor_days_are_blanked_whole_day_only():
    live = _day("2021-06-01", [0] * 6 + [200, 600, 900, 600, 200] + [0] * 13)
    dead = _day("2021-06-02", [0.0] * 24)
    out = drop_dead_days(pd.concat([live, dead]), TZ)
    assert out.loc[live.index].notna().all()  # night zeros on a live day are real
    assert out.loc[dead.index].isna().all()


def test_outage_days_need_sun_and_no_power():
    idx = pd.date_range("2021-06-01", periods=3 * 24, freq="1h", tz=TZ).tz_convert("UTC")
    poa = np.tile([0] * 6 + [300, 700, 900, 700, 300] + [0] * 13, 3).astype(float)
    power = poa * 0.8
    power[24:48] = 0.0  # day 2: sunny, no power -> outage
    poa[48:72] = 10.0  # day 3: dark, little power -> just cloudy, not an outage
    power[48:72] = 5.0
    frame = pd.DataFrame({"power_kw": power, "poa": poa}, index=idx)
    days = outage_days(frame, plant())
    assert [d.strftime("%Y-%m-%d") for d in days] == ["2021-06-02"]


@pytest.fixture
def raw_dir(tmp_path):
    d = tmp_path / "1"
    d.mkdir()
    local = pd.date_range("2021-06-01", periods=4 * 24 * 2, freq="15min")  # two days, local time
    hours = local.hour + local.minute / 60
    sun = np.clip(np.sin((hours - 5) / 14 * np.pi), 0, None)  # peaks at local noon
    stamp = local.strftime("%Y-%m-%d %H:%M:%S")
    pd.DataFrame({"measured_on": stamp, "p": 800 * sun}).to_csv(d / "power.csv", index=False)
    pd.DataFrame({"measured_on": stamp, "a": 1000 * sun, "b": 3276.7}).to_csv(
        d / "poa.csv", index=False
    )
    pd.DataFrame({"measured_on": stamp, "t": 68.0}).to_csv(d / "amb.csv", index=False)
    return tmp_path


def test_load_plant_end_to_end(raw_dir):
    p = plant(
        power={"file": "power.csv", "column": "p"},
        poa={"file": "poa.csv", "columns": ["a", "b"]},
        ambient={"file": "amb.csv", "column": "t", "unit": "degF"},
    )
    f = load_plant(p, raw_dir)
    assert list(f.columns) == ["power_kw", "poa", "ambient_c"]
    assert str(f.index.tz) == "UTC" and f.index.freqstr == "15min"
    assert f["ambient_c"].dropna().round(6).eq(20.0).all()  # 68 degF
    # Sensor "b" is pure sentinel: poa comes from "a" alone, not averaged with garbage.
    assert f["poa"].max() == pytest.approx(1000.0, rel=0.01)
    # Local 12:00 in June (MDT) is 18:00 UTC: the peak lands there.
    assert f["power_kw"].idxmax().hour == 18


def test_load_plant_records_the_outage_days_it_blanks(raw_dir):
    import pandas as _pd

    power = _pd.read_csv(raw_dir / "1" / "power.csv")
    day2 = power["measured_on"].str.startswith("2021-06-02")
    power.loc[day2, "p"] = 0.0  # sunny day, no power: an outage
    power.to_csv(raw_dir / "1" / "power.csv", index=False)
    p = plant(
        power={"file": "power.csv", "column": "p"},
        poa={"file": "poa.csv", "columns": ["a"]},
        ambient={"file": "amb.csv", "column": "t", "unit": "degF"},
    )
    f = load_plant(p, raw_dir)
    days = [d.strftime("%Y-%m-%d") for d in f.attrs["outage_days"]]
    assert days == ["2021-06-02"]
    assert outage_days(f, p).empty  # why it has to be recorded: undetectable once blanked


def test_a_signal_can_span_several_files(raw_dir):
    whole = pd.read_csv(raw_dir / "1" / "power.csv")
    first = whole["measured_on"] < "2021-06-02"
    whole[first].to_csv(raw_dir / "1" / "power_a.csv", index=False)
    whole[~first].to_csv(raw_dir / "1" / "power_b.csv", index=False)
    spec = dict(
        poa={"file": "poa.csv", "columns": ["a"]},
        ambient={"file": "amb.csv", "column": "t", "unit": "degF"},
    )
    one = load_plant(plant(power={"file": "power.csv", "column": "p"}, **spec), raw_dir)
    two = load_plant(
        plant(power={"file": ["power_b.csv", "power_a.csv"], "column": "p"}, **spec), raw_dir
    )
    pd.testing.assert_frame_equal(one, two)  # listed in any order, read as one signal


def test_utc_files_are_not_shifted_again(raw_dir):
    # The same readings as power.csv, stamped in UTC (Denver summer is UTC-6).
    local = pd.read_csv(raw_dir / "1" / "power.csv")
    utc = pd.to_datetime(local["measured_on"]) + pd.Timedelta(hours=6)
    pd.DataFrame({"utc_measured_on": utc.dt.strftime("%Y-%m-%d %H:%M:%S"), "p": local["p"]}).to_csv(
        raw_dir / "1" / "power_utc.csv", index=False
    )
    spec = dict(
        poa={"file": "poa.csv", "columns": ["a"]},
        ambient={"file": "amb.csv", "column": "t", "unit": "degF"},
    )
    a = load_plant(plant(power={"file": "power.csv", "column": "p"}, **spec), raw_dir)
    b = load_plant(plant(power={"file": "power_utc.csv", "column": "p"}, **spec), raw_dir)
    pd.testing.assert_series_equal(a["power_kw"], b["power_kw"])


def test_columns_are_matched_by_sensor_id_when_spelt_differently():
    header = ["measured_on", "inv_15_ac_power_iinv_149653", "inv_16_ac_power_inv_149658"]
    assert resolve_column(header, "inv_15_ac_power_inv_149653") == "inv_15_ac_power_iinv_149653"
    assert resolve_column(header, "inv_16_ac_power_inv_149658") == "inv_16_ac_power_inv_149658"
    with pytest.raises(KeyError):
        resolve_column(header, "inv_17_ac_power_inv_149663")


def test_inverter_total_scales_up_a_missing_inverter_only_above_the_share():
    values = pd.DataFrame(
        {f"i{k}": [10.0, 10.0, 10.0] for k in range(10)}, index=pd.RangeIndex(3), dtype=float
    )
    values.iloc[1, 0] = np.nan  # 9 of 10 report: scaled to 10 inverters
    values.iloc[2, :2] = np.nan  # 8 of 10 report: below 90%, missing
    out = inverter_total(values)
    assert out.iloc[0] == pytest.approx(100.0)
    assert out.iloc[1] == pytest.approx(100.0)
    assert np.isnan(out.iloc[2])


def test_load_plant_can_use_the_inverter_total(raw_dir):
    power = pd.read_csv(raw_dir / "1" / "power.csv")
    pd.DataFrame(
        {"measured_on": power["measured_on"], "x_1": power["p"] / 2, "y_2": power["p"] / 2}
    ).to_csv(raw_dir / "1" / "inv.csv", index=False)
    spec = dict(
        power={"file": "power.csv", "column": "p"},
        inverters={"file": "inv.csv", "columns": ["x_1", "y_2"]},
        poa={"file": "poa.csv", "columns": ["a"]},
        ambient={"file": "amb.csv", "column": "t", "unit": "degF"},
    )
    meter = load_plant(plant(**spec), raw_dir)
    inv = load_plant(plant(**spec), raw_dir, power_signal="inverters")
    pd.testing.assert_series_equal(meter["power_kw"], inv["power_kw"])


def test_outage_days_can_be_kept_for_the_data_check(raw_dir):
    power = pd.read_csv(raw_dir / "1" / "power.csv")
    power.loc[power["measured_on"].str.startswith("2021-06-02"), "p"] = 0.0
    power.to_csv(raw_dir / "1" / "power.csv", index=False)
    p = plant(
        power={"file": "power.csv", "column": "p"},
        poa={"file": "poa.csv", "columns": ["a"]},
        ambient={"file": "amb.csv", "column": "t", "unit": "degF"},
    )
    kept = load_plant(p, raw_dir, blank_outages=False)
    assert len(kept.attrs["outage_days"]) == 1
    assert kept["power_kw"].notna().all() and kept["power_kw"]["2021-06-02 12:00":].max() == 0.0


def test_a_replaced_meter_is_read_as_one_series(raw_dir):
    # Meter "m1" reports on day 1 only, its replacement "m2" on day 2 only.
    power = pd.read_csv(raw_dir / "1" / "power.csv")
    day1 = power["measured_on"] < "2021-06-02"
    pd.DataFrame(
        {
            "measured_on": power["measured_on"],
            "m1": power["p"].where(day1),
            "m2": power["p"].where(~day1),
        }
    ).to_csv(raw_dir / "1" / "meters.csv", index=False)
    spec = dict(
        poa={"file": "poa.csv", "columns": ["a"]},
        ambient={"file": "amb.csv", "column": "t", "unit": "degF"},
    )
    one = load_plant(plant(power={"file": "power.csv", "column": "p"}, **spec), raw_dir)
    two = load_plant(plant(power={"file": "meters.csv", "columns": ["m1", "m2"]}, **spec), raw_dir)
    pd.testing.assert_series_equal(one["power_kw"], two["power_kw"])
