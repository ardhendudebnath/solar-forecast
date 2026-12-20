"""Load one plant's raw PVDAQ files into a clean, regular 15-minute UTC frame.

Output columns: ``power_kw`` (AC, plant meter), ``poa`` (plane-of-array irradiance, W/m²) and
``ambient_c`` (°C), indexed by the UTC start of each 15-minute interval.

Cleaning rules, applied per signal before resampling:

- Timestamps (``measured_on``) are local clock time with daylight saving. They are localised to
  the plant's time zone (the repeated autumn hour is resolved by order, the missing spring hour
  cannot occur) and converted to UTC. Files with a ``utc_measured_on`` column (2107's 2025
  irradiance and environment files) are already UTC.
- Logger sentinels and physically impossible readings become missing: values outside each
  signal's valid range (e.g. 3276.7, a common 16-bit error code).
- Small negative power (the plant drawing standby power at night) is set to zero; large negative
  readings are invalid and become missing.
- Duplicate timestamps keep their first reading.
- Dead-sensor days: a day on which an irradiance sensor never exceeds ``DEAD_POA_MAX`` W/m² is
  missing for that sensor (a producing plant never sees a whole day without sunlight). With
  several plane-of-array sensors, ``poa`` is the mean of the live ones.
- Outage days: a day with strong measured sunlight but power that never exceeds
  ``OUTAGE_POWER_FRACTION`` of capacity is missing for power (plant or meter down). They are
  counted, not hidden: see :func:`outage_days`.

Missing values are left missing: models and metrics decide how to treat them, never the loader.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

FREQ = "15min"
# Valid ranges per signal; power is checked against the plant's capacity instead.
POA_RANGE = (-10.0, 1600.0)
AMBIENT_RANGE_C = (-45.0, 55.0)
STANDBY_FRACTION = 0.02  # negative power down to 2% of capacity counts as night-time standby
DEAD_POA_MAX = 50.0  # W/m²: a sensor whose daily maximum stays below this is dead that day
OUTAGE_POA_MAX = 500.0  # W/m²: a day this sunny...
OUTAGE_POWER_FRACTION = 0.02  # ...whose power never exceeds 2% of capacity is an outage day
INVERTER_MIN_SHARE = 0.9  # an inverter total needs at least 90% of the inverters reporting


@dataclass(frozen=True)
class Plant:
    plant_id: str
    name: str
    location: str
    timezone: str
    latitude: float
    longitude: float
    elevation_m: float
    capacity_kw_dc: float
    tracking: bool
    tilt: float
    azimuth: float
    files: dict


def load_plants(path: str | Path) -> dict[str, Plant]:
    with open(path) as fh:
        raw = yaml.safe_load(fh)["plants"]
    return {str(pid): Plant(plant_id=str(pid), **cfg) for pid, cfg in raw.items()}


def to_utc(local: pd.Series, timezone: str) -> pd.DatetimeIndex:
    """Local clock times (with daylight saving) to UTC.

    In the autumn repeated hour, readings are assumed to arrive in time order, so the first
    01:xx is daylight time and the second standard time. A spring-forward gap holds no readings;
    a reading timestamped inside it is invalid and is dropped (NaT).
    """
    idx = pd.DatetimeIndex(pd.to_datetime(local, errors="coerce"))
    first = ~pd.Series(idx).duplicated(keep="first").to_numpy()
    # A repeated wall-clock time is daylight time on its first appearance, standard on its second.
    localized = idx.tz_localize(timezone, ambiguous=first, nonexistent="NaT")
    return localized.tz_convert("UTC")


def resolve_column(header: list[str], column: str) -> str:
    """The file's name for ``column``: the exact name, else the one column with the same sensor id.

    PVDAQ column names end in a sensor id (``..._inv_149653``) and the same sensor is sometimes
    spelt differently between files (2107's first electrical file has ``..._iinv_149653``).
    """
    if column in header:
        return column
    sensor = column.rsplit("_", 1)[-1]
    matches = [c for c in header if c.rsplit("_", 1)[-1] == sensor]
    if len(matches) != 1:
        raise KeyError(f"column {column!r}: {len(matches)} columns with sensor id {sensor}")
    return matches[0]


def _read_columns(path: Path, columns: list[str], timezone: str) -> pd.DataFrame:
    """Columns of one file, indexed by UTC timestamp, under the requested names.

    Files with a ``utc_measured_on`` column are in UTC; files with ``measured_on`` in local clock
    time (see :func:`to_utc`). The timestamp column is found by name: column order varies.
    Rows with no valid timestamp are dropped; duplicate timestamps are kept for the caller.
    """
    header = list(pd.read_csv(path, nrows=0).columns)
    names = {resolve_column(header, c): c for c in columns}
    utc_file = "utc_measured_on" in header
    time_col = "utc_measured_on" if utc_file else "measured_on"
    df = pd.read_csv(path, usecols=[time_col, *names], low_memory=False)
    if utc_file:
        idx = pd.DatetimeIndex(pd.to_datetime(df[time_col], errors="coerce")).tz_localize("UTC")
    else:
        idx = to_utc(df[time_col], timezone)
    values = df[list(names)].rename(columns=names).apply(pd.to_numeric, errors="coerce")
    values.index = idx
    return values[values.index.notna()]


def _first_per_timestamp(s: pd.Series) -> pd.Series:
    return s[~s.index.duplicated(keep="first")].sort_index()


def _read_signal(path: Path, column: str, timezone: str) -> pd.Series:
    # Missing readings are dropped before duplicates, so a duplicate keeps its first valid value.
    return _first_per_timestamp(_read_columns(path, [column], timezone)[column].dropna())


def _read_files(raw_dir: Path, file: str | list[str], column: str, timezone: str) -> pd.Series:
    """One signal from one file or from several (e.g. a later year published separately).

    Each file is localised on its own, so a repeated autumn hour is resolved within its file;
    where files overlap, the earlier-listed file's reading is kept.
    """
    files = [file] if isinstance(file, str) else file
    return _first_per_timestamp(
        pd.concat([_read_signal(raw_dir / f, column, timezone) for f in files])
    )


def _read_successive(raw_dir: Path, spec: dict, timezone: str) -> pd.Series:
    """One signal from ``column``, or from ``columns`` recorded one after another.

    With ``columns`` (e.g. a meter replaced by another, plant 9069), each timestamp takes the
    first listed column that has a reading there; the columns are expected not to overlap.
    """
    columns = spec.get("columns") or [spec["column"]]
    out = _read_files(raw_dir, spec["file"], columns[0], timezone)
    for column in columns[1:]:
        out = out.combine_first(_read_files(raw_dir, spec["file"], column, timezone))
    return out


def inverter_total(values: pd.DataFrame, min_share: float = INVERTER_MIN_SHARE) -> pd.Series:
    """Plant AC power from per-inverter readings at each raw timestamp.

    The sum over inverters with a value, scaled by (inverters / inverters with a value), when at
    least ``min_share`` of them have one; otherwise missing (pre-registration v0.3, amendment 1).
    """
    present = values.notna().sum(axis=1)
    n = values.shape[1]
    total = values.sum(axis=1, min_count=1) * n / present.where(present > 0)
    return total.where(present >= min_share * n)


def _read_inverters(raw_dir: Path, spec: dict, timezone: str) -> pd.Series:
    files = [spec["file"]] if isinstance(spec["file"], str) else spec["file"]
    totals = [
        _first_per_timestamp(
            inverter_total(_read_columns(raw_dir / f, spec["columns"], timezone)).dropna()
        )
        for f in files
    ]
    return _first_per_timestamp(pd.concat(totals))


def clean_power(s: pd.Series, capacity_kw: float) -> pd.Series:
    standby = -STANDBY_FRACTION * capacity_kw
    s = s.where((s >= standby) & (s <= 1.5 * capacity_kw))
    return s.clip(lower=0.0)


def clean_range(s: pd.Series, low: float, high: float) -> pd.Series:
    return s.where((s >= low) & (s <= high))


def load_plant(
    plant: Plant, raw_dir: str | Path, power_signal: str = "power", blank_outages: bool = True
) -> pd.DataFrame:
    """Clean 15-minute UTC frame for one plant (see module docstring).

    ``power_signal`` names the entry of the plant's ``files`` that ``power_kw`` comes from:
    ``"power"`` (the meter) or ``"inverters"`` (the inverter total, :func:`inverter_total`).
    With ``blank_outages=False`` outage days keep their power (they are still listed in
    ``attrs["outage_days"]``); the v0.3 data check needs them.
    """
    raw_dir = Path(raw_dir) / plant.plant_id
    out = {}
    spec = plant.files
    if power_signal == "inverters":
        power = _read_inverters(raw_dir, spec["inverters"], plant.timezone)
    else:
        sig = spec[power_signal]
        power = _read_successive(raw_dir, sig, plant.timezone)
    out["power_kw"] = clean_power(power, plant.capacity_kw_dc)
    columns = spec["poa"].get("columns") or [spec["poa"]["column"]]
    sensors = [
        drop_dead_days(
            clean_range(_read_files(raw_dir, spec["poa"]["file"], c, plant.timezone), *POA_RANGE)
            .clip(lower=0.0)
            .resample(FREQ, label="left", closed="left")
            .mean(),
            plant.timezone,
        )
        for c in columns
    ]
    out["poa"] = pd.concat(sensors, axis=1).mean(axis=1)  # mean of the live sensors
    amb = _read_files(raw_dir, spec["ambient"]["file"], spec["ambient"]["column"], plant.timezone)
    if spec["ambient"].get("unit", "degC") == "degF":
        amb = (amb - 32.0) * 5.0 / 9.0
    out["ambient_c"] = clean_range(amb, *AMBIENT_RANGE_C)
    # Mean over each 15-minute interval, labelled by its start; empty intervals stay missing.
    frame = pd.DataFrame(
        {k: v.resample(FREQ, label="left", closed="left").mean() for k, v in out.items()}
    ).asfreq(FREQ)
    frame.index.name = "timestamp_utc"
    outages = outage_days(frame, plant)
    if blank_outages:
        local_day = frame.index.tz_convert(plant.timezone).normalize()
        frame.loc[local_day.isin(outages), "power_kw"] = float("nan")
    # Recorded here because they can no longer be detected once their power is blanked.
    frame.attrs["outage_days"] = outages
    return frame


def _local_day(index: pd.DatetimeIndex, timezone: str) -> pd.DatetimeIndex:
    return index.tz_convert(timezone).normalize()


def drop_dead_days(s: pd.Series, timezone: str) -> pd.Series:
    """Blank whole local days on which an irradiance sensor never rose above DEAD_POA_MAX."""
    day = _local_day(s.index, timezone)
    daily_max = s.groupby(day).transform("max")
    return s.where(daily_max >= DEAD_POA_MAX)


def outage_days(frame: pd.DataFrame, plant: Plant) -> pd.DatetimeIndex:
    """Local days that were sunny (POA above OUTAGE_POA_MAX) while power stayed near zero."""
    day = _local_day(frame.index, plant.timezone)
    daily = frame[["power_kw", "poa"]].groupby(day).max()
    sunny = daily["poa"] >= OUTAGE_POA_MAX
    dark = daily["power_kw"] <= OUTAGE_POWER_FRACTION * plant.capacity_kw_dc
    return daily.index[sunny & dark]


def coverage(frame: pd.DataFrame) -> pd.Series:
    """Share of 15-minute intervals with a value, per column."""
    return frame.notna().mean().round(4)
