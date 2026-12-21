import numpy as np
from math import sin, cos, pi
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json

STEP = 5
FLEET = {
    "AU-01": ["Aster", "Earth imaging", 540],
    "AU-02": ["Lyra", "Climate research", 602],
    "AU-03": ["Vega", "Data relay", 710],
}
SPEC = {
    "Power": "voltage V 25 31,current A -5 6,charge % 50 100,panel_voltage V 0 42,panel_current A 0 7,generation W 0 210,consumption W 45 130",
    "Thermal": "internal C 10 35,battery_temp C 8 34,panel_temp C -45 65,cooling % 0 95",
    "Communications": "signal dBm -98 -55,snr dB 8 36,loss % 0 5,transmission Mbps 1 25,link bool 1 1",
    "Attitude": "roll deg -2 2,pitch deg -2 2,yaw deg -2 2,angular_rate deg/s -0.5 0.5,pointing_error deg 0 2,wheel rpm 500 4800",
    "Computing": "cpu % 0 85,memory % 0 85,storage % 0 92,latency ms 0 100,errors count 0 3",
    "Payload": "active bool 0 1,payload_power W 0 60,payload_temp C 5 42,production Mbps 0 30,sensor_ready bool 1 1",
}
S = {}
for system, line in SPEC.items():
    for entry in line.split(","):
        name, unit, a, b = entry.split()
        S[name] = [system, unit, float(a), float(b)]
K = list(S)


def spec(sat):
    path = Path("limits.json")
    overrides = json.loads(path.read_text()).get(sat, {}) if path.exists() else {}
    return {k: [v[0], *overrides.get(k, v[1:])] for k, v in S.items()}


SC = [
    "Normal",
    "Battery degradation",
    "Temperature rise",
    "Communication loss",
    "Attitude deviation",
    "Processing overload",
    "Sensor drift",
    "Missing telemetry",
    "Solar degradation",
    "Multiple faults",
]
TARGET = [
    "",
    "Power",
    "Thermal",
    "Communications",
    "Attitude",
    "Computing",
    "Thermal",
    "Payload",
    "Power",
    "Power",
]


def stamp(i):
    return (
        datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=i * STEP)
    ).isoformat()


def sample(i, seed=42, scenario=0, age=0, duration=40, severity=1):
    rng = np.random.default_rng([seed, i])
    p = 2 * pi * (i + seed % 19) / 19
    sun = max(0, cos(p) + 0.25) / 1.25
    on = int(i % 13 < 6)
    load = 63 + 33 * on + 3 * sin(p)
    gen = 192 * sun
    heat = sin(p + 1)
    q = 1 if scenario in [3, 4, 5, 7] else min(1, (age + 1) / max(3, duration * 0.6))
    d = q * severity
    if scenario in [8, 9]:
        gen *= 1 - 0.9 * d
    if scenario == 5:
        load += 50 * d
    charge = 78 + 10 * sin(p)
    if scenario in [1, 8, 9]:
        charge -= 52 * d
    v = 28 + (charge - 78) * 0.07 - (2 * d if scenario == 1 else 0)
    bad = d if scenario in [3, 9] and age % 5 != 4 else 0
    att = d if scenario == 4 else 0
    hot = d if scenario in [2, 9] else 0
    busy = d if scenario == 5 else 0
    values = [
        v,
        (gen - load) / 28,
        charge,
        36 * min(1, sun * 10),
        gen / 36,
        gen,
        load,
        22 + 4 * heat + 2 * on + 35 * hot + (20 * d if scenario == 6 else 0),
        19 + 4 * heat + 22 * hot + (10 * d if scenario == 1 else 0),
        10 + 42 * heat,
        35 + 15 * heat + 55 * hot,
        -78 + 6 * sin(p) - 38 * bad,
        22 + 4 * sin(p) - 20 * bad,
        0.7 + 17 * bad,
        14 + 3 * sin(p) - 11 * bad,
        int(bad < 0.7),
        sin(p) + 7 * att,
        cos(p) + 4 * att,
        0.5 * sin(p),
        0.1 * cos(p) + att,
        0.5 + 5 * att,
        2300 + 600 * sin(p) + 3300 * att,
        31 + 22 * on + 64 * busy,
        49 + 8 * on + 37 * busy,
        50 + 10 * sin(p),
        26 + 14 * on + 147 * busy,
        int(9 * busy),
        on,
        4 + 32 * on,
        20 + 6 * on + 3 * heat + 24 * hot,
        23 * on,
        1,
    ]
    raw = {}
    for k, x in zip(K, values, strict=True):
        _, u, a, b = S[k]
        if u not in ("bool", "count"):
            x += rng.normal(0, (b - a) * 0.008)
            if a == 0:
                x = max(0, x)
            if u == "%":
                x = min(100, x)
        raw[k] = round(float(x), 4)
    if scenario == 7:
        for k in K[-5:]:
            raw[k] = None
    delayed = bool(rng.random() < 0.015)
    return dict(
        timestamp=stamp(i),
        raw=raw,
        delay_seconds=90 if delayed else 0,
        state="Imaging" if on else "Standby",
        truth=SC[scenario],
        label=bool(scenario and (scenario != 3 or bad)),
    )


if __name__ == "__main__":
    import pandas as pd

    rows = [sample(i, scenario=int(i >= 45) * 2, age=i - 45) for i in range(80)]
    pd.DataFrame(
        [
            dict(
                timestamp=r["timestamp"],
                satellite="AU-01",
                **r["raw"],
                truth=r["truth"],
            )
            for r in rows
        ]
    ).to_csv("datasets/sample/thermal.csv", index=False)
    Path("datasets/schema.json").write_text(json.dumps(S, indent=2))
