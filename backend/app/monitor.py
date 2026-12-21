import time, threading, logging
from collections import deque
from sqlalchemy import select, delete
from .db import (
    fleet,
    systems,
    sensors,
    users,
    models,
    runs,
    records,
    alerts,
    incidents,
    health,
    quality,
    hypotheses,
    forecasts,
    anomalies,
    engine,
)
from ml.infer import Pipeline, DEFAULT
from simulator.engine import SPEC, FLEET, S, sample, spec

LEVEL = ["Information", "Warning", "High", "Critical"]
initial = dict(
    state="Paused",
    scenario=0,
    duration=24,
    seed=42,
    severity=0.9,
    speed=1,
    index=0,
    age=0,
)
log = logging.getLogger("uvicorn.error")


class Monitor:
    def __init__(self):
        self.net = Pipeline()
        self.lock = threading.RLock()
        self.history = {k: deque(maxlen=288) for k in FLEET}
        self.cfg = {}
        self.due = {}
        self.pending = {}
        with engine.begin() as db:

            def seed(table, key, data, **kw):
                if (
                    db.execute(select(table.c.id).where(table.c.id == key)).first()
                    is None
                ):
                    db.execute(table.insert().values(id=key, data=data, **kw))

            seed(users, "demo", {}, role="Administrator")
            seed(models, self.net.meta["version"], self.net.meta)
            for g in SPEC:
                seed(systems, g, {})
            for k, v in S.items():
                seed(sensors, k, dict(unit=v[1], limits=v[2:]), system=v[0])
            for i, (sat, info) in enumerate(FLEET.items()):
                seed(fleet, sat, dict(identity=info, config=DEFAULT))
                self.cfg[sat] = db.execute(
                    select(fleet.c.data).where(fleet.c.id == sat)
                ).scalar()["config"]
                run = db.execute(
                    select(runs)
                    .where(runs.c.sat == sat)
                    .order_by(runs.c.id.desc())
                    .limit(1)
                ).first()
                if run:
                    self.pending[sat] = dict(run.data, id=run.id)
                    self.history[sat].extend(
                        reversed(
                            db.execute(
                                select(records.c.data)
                                .where(records.c.run == run.id)
                                .order_by(records.c.id.desc())
                                .limit(288)
                            )
                            .scalars()
                            .all()
                        )
                    )
                else:
                    self.new(db, sat, dict(initial, seed=42 + i))
                    self.batch(db, sat, [sample(j, 42 + i) for j in range(24)])

    def new(self, db, sat, params):
        rid = db.execute(
            runs.insert().values(sat=sat, data=params)
        ).inserted_primary_key[0]
        self.pending[sat] = dict(params, id=rid)
        self.history[sat].clear()

    def alert(self, db, sat, r, g, v, run):
        if not (v["flag"] or v["risk"]):
            return
        level = (
            3
            if v["health"] is None or v["health"] < 40
            else 2
            if v["out"]
            else 1
            if v["flag"]
            else 0
        )
        old = db.execute(
            select(alerts)
            .where(alerts.c.sat == sat, alerts.c.system == g)
            .order_by(alerts.c.id.desc())
            .limit(1)
        ).first()
        data = dict(
            time=r["timestamp"],
            level=LEVEL[level],
            score=r["score"],
            model=r["model"],
            run=run["id"],
            index=run["index"],
            last=run["index"],
            values={k: r["raw"][k] for k in v["contributors"]},
            lead={k: r["forecast"][k]["lead"] for k in v["risk"]},
            reason="No sensor coverage"
            if not v["availability"]
            else "Outside limits: " + ", ".join(v["out"])
            if v["out"]
            else r["model"] + " anomaly"
            if v["flag"]
            else "Possible limit crossing",
            action=v["action"],
        )
        if (
            old
            and old.data["run"] == run["id"]
            and run["index"] - old.data["last"] <= self.cfg[sat]["cooldown"]
        ):
            change = level > LEVEL.index(old.data["level"])
            patch = dict(data=dict(data if change else old.data, last=run["index"]))
            if change:
                if old.status in ["Resolved", "Dismissed"]:
                    patch["status"] = "Open"
                db.execute(
                    incidents.insert().values(
                        alert=old.id, data={"note": "Escalated to " + LEVEL[level]}
                    )
                )
            db.execute(alerts.update().where(alerts.c.id == old.id).values(**patch))
        else:
            db.execute(
                alerts.insert().values(sat=sat, system=g, status="Open", data=data)
            )

    def batch(self, db, sat, inputs, dataset=None):
        run = self.pending[sat]
        h = self.history[sat]
        limits = spec(sat)
        payload = []
        for row in inputs:
            r = dict(
                row, **self.net.predict(list(h)[-11:] + [row], limits, self.cfg[sat])
            )
            for g, v in r["systems"].items():
                self.alert(db, sat, r, g, v, run)
            h.append(r)
            payload.append(
                dict(
                    sat=sat,
                    stamp=r["timestamp"],
                    source="Uploaded" if dataset else "Simulated",
                    run=run["id"],
                    dataset=dataset,
                    version=self.net.meta["version"],
                    data=r,
                )
            )
            run["index"] += 1
            run["age"] += 1
            log.debug("%s %s %s %s", sat, r["timestamp"], r["model"], r["score"])
        ids = (
            db.execute(
                records.insert().returning(records.c.id, sort_by_parameter_order=True),
                payload,
            )
            .scalars()
            .all()
        )
        for table, keys in [
            (quality, ["quality"]),
            (health, ["health", "systems"]),
            (forecasts, ["forecast"]),
            (hypotheses, ["hypotheses"]),
            (anomalies, ["score", "detected", "threshold"]),
        ]:
            db.execute(
                table.insert(),
                [
                    dict(record=i, data={k: p["data"][k] for k in keys})
                    for i, p in zip(ids, payload)
                ],
            )
        db.execute(runs.update().where(runs.c.id == run["id"]).values(data=run))
        if run["index"] % 100 == 0:
            cutoff = db.execute(
                select(records.c.id)
                .where(records.c.sat == sat)
                .order_by(records.c.id.desc())
                .offset(1999)
                .limit(1)
            ).scalar()
            if cutoff:
                db.execute(
                    delete(records).where(records.c.sat == sat, records.c.id < cutoff)
                )

    def tick(self):
        for sat, r in self.pending.items():
            if r["state"] != "Running" or time.monotonic() < self.due.get(sat, 0):
                continue
            with self.lock, engine.begin() as db:
                if r is not self.pending[sat] or r["state"] != "Running":
                    continue
                sc = r["scenario"] if r["age"] < r["duration"] else 0
                row = sample(
                    r["index"], r["seed"], sc, r["age"], r["duration"], r["severity"]
                )
                self.batch(db, sat, [row])
                self.due[sat] = time.monotonic() + 1 / r["speed"]
