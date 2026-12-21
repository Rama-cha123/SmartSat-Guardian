import io, json
import pandas as pd
import numpy as np
from simulator.engine import K, spec, STEP


def parse(content, name, sat, mapping, units, cadence):
    if len(content) > 5_000_000:
        raise ValueError("File exceeds 5 MB")
    stream = io.BytesIO(content)
    if name.endswith(".csv"):
        df = pd.read_csv(stream)
    elif name.endswith(".json"):
        df = pd.DataFrame(json.loads(content))
    elif name.endswith(".parquet"):
        import pyarrow.parquet as pq

        f = pq.ParquetFile(stream)
        if (
            f.metadata.num_rows > 5000
            or sum(
                f.metadata.row_group(i).total_byte_size for i in range(f.num_row_groups)
            )
            > 25_000_000
        ):
            raise ValueError("Parquet data too large")
        df = f.read().to_pandas()
    else:
        raise ValueError("Choose CSV, JSON records or Parquet")
    if not 1 <= len(df) <= 5000:
        raise ValueError("Expected 1–5000 rows")
    df = df.rename(columns=mapping)
    if df.columns.duplicated().any():
        raise ValueError("Duplicate mapped columns")
    if "timestamp" not in df:
        raise ValueError("Map a column to timestamp")
    if "satellite" in df and not df.satellite.eq(sat).all():
        raise ValueError("Select the matching satellite or split mixed fleets")
    cols = [k for k in K if k in df]
    if not cols:
        raise ValueError("Map at least one sensor to a schema field")
    limits = spec(sat)
    for k in cols:
        if units.get(k, limits[k][1]) != limits[k][1]:
            raise ValueError("Expected " + limits[k][1] + " for " + k)
    ts = df.timestamp
    df["timestamp"] = pd.to_datetime(
        ts,
        utc=True,
        unit=("ms" if ts.max() > 1e11 else "s")
        if pd.api.types.is_numeric_dtype(ts)
        else None,
        errors="raise",
    )
    if df.timestamp.isna().any():
        raise ValueError("Missing timestamp")
    original = len(df)
    df = (
        df.drop_duplicates("timestamp", keep="last").set_index("timestamp").sort_index()
    )
    duplicates = original - len(df)
    data = df[cols].apply(pd.to_numeric, errors="raise")
    if np.isinf(data.to_numpy()).any() or (data.abs() > 1e8).any().any():
        raise ValueError("Non-finite or implausible value")
    for k in cols:
        u = limits[k][1]
        if (
            u in ("%", "bool", "count")
            and (
                (data[k] < 0)
                | (data[k] > (100 if u == "%" else 1 if u == "bool" else 1e8))
                | ((data[k] % 1 != 0) if u != "%" else False)
            ).any()
        ):
            raise ValueError("Invalid " + k)
    if (data.index.max() - data.index.min()).total_seconds() > 4999 * 60 * min(
        cadence, STEP
    ):
        raise ValueError("Time range too large")

    def resample(frame, n):
        return frame.resample(str(n) + "min", closed="right", label="right").last()

    data = resample(resample(data, cadence), STEP).reindex(columns=K)
    rows = [
        dict(
            timestamp=t.isoformat(),
            raw={k: None if pd.isna(v) else float(v) for k, v in row.items()},
            state="Imported",
        )
        for t, row in data.iterrows()
    ]
    return rows, dict(
        name=name[:120],
        records=len(rows),
        duplicates=duplicates,
        columns=cols,
        missing=data.isna().sum().to_dict(),
        coverage=float(data.notna().to_numpy().mean()),
        preview=rows[:3],
    )
