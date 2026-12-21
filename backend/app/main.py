import copy, asyncio, os, json, secrets, logging, threading
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI, Depends, HTTPException, UploadFile, Form, Header, Query
from fastapi.responses import StreamingResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from itsdangerous import URLSafeTimedSerializer, BadSignature
from argon2 import PasswordHasher
from pydantic import BaseModel, Field
from .db import *
from .monitor import Monitor, initial
from .ingest import parse
from simulator.engine import FLEET, SPEC, SC, spec, sample
from ml.infer import GRAPH

logger = logging.getLogger("uvicorn.error")
demo = os.getenv("DEMO", "1") == "1"
secret = os.getenv("SESSION_SECRET", "")
if not demo and len(secret) < 32:
    raise RuntimeError("Set SESSION_SECRET to a long random value")
sign = URLSafeTimedSerializer(secret or secrets.token_hex(32))


@asynccontextmanager
async def lifespan(app):
    global m
    m = Monitor()
    stop = threading.Event()

    def loop():
        while not stop.wait(0.05):
            try:
                m.tick()
            except Exception:
                logger.exception("Simulation step failed")

    thread = threading.Thread(target=loop, daemon=True)
    thread.start()
    yield
    stop.set()
    thread.join(5)


app = FastAPI(title="SmartSat Guardian", version="1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS", "http://localhost:5173").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def unexpected(request, exc):
    logger.exception("Request failed")
    return JSONResponse({"detail": "Unexpected server error. See logs."}, 500)


P = "/api/v1"


@app.get(P + "/health")
def alive():
    return dict(ok=True, demo=demo, model=m.net.meta["version"])


class Login(BaseModel):
    name: str = Field(max_length=80)
    password: str = Field(max_length=256)


@app.post(P + "/login")
def login(req: Login):
    with engine.begin() as db:
        u = db.execute(s.select(users).where(users.c.id == req.name)).first()
        try:
            PasswordHasher().verify(u.data["hash"], req.password)
        except Exception:
            raise HTTPException(401, "Invalid login")
        db.execute(audit.insert().values(actor=u.id, action="Login", data={}))
        return {"token": sign.dumps(u.id)}


def identity(authorization: str = Header("")):
    if demo:
        return ("demo", "Administrator")
    try:
        name = sign.loads(authorization.removeprefix("Bearer "), max_age=28800)
    except BadSignature:
        raise HTTPException(401, "Sign in")
    with engine.connect() as db:
        role = db.scalar(s.select(users.c.role).where(users.c.id == name))
    if not role or name == "demo":
        raise HTTPException(401)
    return name, role


def writer(user=Depends(identity)):
    if user[1] == "Observer":
        raise HTTPException(403, "Engineer role required")
    return user


def admin(user=Depends(writer)):
    if user[1] != "Administrator":
        raise HTTPException(403, "Administrator role required")
    return user


def valid(sat: str):
    if sat not in FLEET:
        raise HTTPException(404, "Unknown satellite")
    return sat


def record(db, u, action, **data):
    db.execute(audit.insert().values(actor=u[0], action=action, data=data))


def rows(db, table, condition=True, limit=100, offset=0):
    return [
        dict(x)
        for x in db.execute(
            s.select(table)
            .where(condition)
            .order_by(table.c.id.desc())
            .limit(limit)
            .offset(offset)
        ).mappings()
    ]


@app.get(P + "/config")
def config(user=Depends(identity)):
    with engine.connect() as db:
        return dict(
            user=user,
            prefs=db.scalar(s.select(prefs.c.data).where(prefs.c.owner == user[0]))
            or {},
            systems=list(SPEC),
            scenarios=SC,
            graph=GRAPH,
            metrics=m.net.meta,
        )


@app.get(P + "/fleet")
def satellites(user=Depends(identity)):
    return [
        dict(
            id=k,
            name=v[0],
            mission=v[1],
            altitude=v[2],
            run=m.pending[k].copy(),
            latest=h[-1] if h else None,
        )
        for k, v in FLEET.items()
        for h in [m.history[k]]
    ]


def snapshot(sat):
    history = list(m.history[sat])
    keys = [
        "timestamp",
        "raw",
        "health",
        "quality",
        "score",
        "threshold",
        "model",
        "detected",
        "label",
        "state",
    ]
    with engine.connect() as db:
        return dict(
            fleet=satellites(),
            config=m.cfg[sat],
            spec=spec(sat),
            run=m.pending[sat].copy(),
            latest=history[-1] if history else None,
            history=[
                dict(
                    {k: r.get(k) for k in keys},
                    flags=[g for g, v in r["systems"].items() if v["flag"]],
                )
                for r in history
            ],
            alerts=rows(db, alerts, alerts.c.sat == sat),
            imports=rows(db, datasets, datasets.c.sat == sat, 12),
        )


@app.get(P + "/fleet/{sat}")
def satellite(sat=Depends(valid), user=Depends(identity)):
    return snapshot(sat)


@app.get(P + "/fleet/{sat}/telemetry")
def telemetry(
    sat=Depends(valid),
    limit: int = Query(50, ge=1, le=288),
    offset: int = Query(0, ge=0),
    user=Depends(identity),
):
    with engine.connect() as db:
        return rows(db, records, records.c.sat == sat, limit, offset)


@app.get(P + "/fleet/{sat}/results/{section}")
def results(
    section: Literal[
        "systems", "health", "evidence", "hypotheses", "forecast", "scores", "features"
    ],
    sat=Depends(valid),
    user=Depends(identity),
):
    if not m.history[sat]:
        raise HTTPException(404, "No readings")
    return m.history[sat][-1][section]


@app.get(P + "/stream/{sat}")
async def stream(sat=Depends(valid), user=Depends(identity)):
    async def events():
        previous = None
        for _ in range(900):
            token = json.dumps(m.pending[sat])
            if previous != token:
                yield "data: " + token + "\n\n"
                previous = token
            else:
                yield ": heartbeat\n\n"
            await asyncio.sleep(1)

    return StreamingResponse(
        events(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )


class Control(BaseModel):
    action: Literal["Start", "Pause", "Resume", "Stop", "Reset"]
    scenario: int = Field(0, ge=0, le=9)
    severity: float = Field(0.9, ge=0.05, le=1)
    duration: int = Field(24, ge=1, le=1000)
    speed: float = Field(1, ge=0.25, le=8)
    seed: int = Field(42, ge=0, le=2147483647)


@app.post(P + "/simulation/{sat}")
def control(req: Control, sat=Depends(valid), user=Depends(writer)):
    with m.lock, engine.begin() as db:
        run = m.pending[sat]
        if req.action in ["Reset", "Start"]:
            args = req.model_dump(exclude={"action"})
            if (
                req.action == "Reset"
                or run["state"] in ["Imported", "Stopped"]
                or run["seed"] != req.seed
            ):
                m.new(db, sat, dict(initial, **args))
                m.batch(db, sat, [sample(i, req.seed) for i in range(24)])
                run = m.pending[sat]
            run.update(
                **args, age=0, state="Running" if req.action == "Start" else "Paused"
            )
        else:
            if run["state"] in ["Imported", "Stopped"] or (
                req.action == "Resume" and run["state"] != "Paused"
            ):
                raise HTTPException(409, "Start a new run")
            run["state"] = {"Pause": "Paused", "Stop": "Stopped", "Resume": "Running"}[
                req.action
            ]
        m.due[sat] = 0
        db.execute(runs.update().where(runs.c.id == run["id"]).values(data=run))
        record(db, user, req.action, sat=sat, run=run.copy())
        return run.copy()


class Settings(BaseModel):
    model: Literal["LSTM", "Statistical", "Isolation Forest"]
    forecast: Literal["Transformer + trend", "Transformer", "Persistence"]
    horizon: Literal[5, 15, 30, 60]
    cooldown: int = Field(ge=1, le=500)
    bands: list[int] = Field(min_length=4, max_length=4)
    weights: list[int] = Field(min_length=6, max_length=6)
    penalties: list[int] = Field(min_length=6, max_length=6)


@app.post(P + "/settings/{sat}")
def settings(req: Settings, sat=Depends(valid), user=Depends(admin)):
    if not 100 >= req.bands[0] > req.bands[1] > req.bands[2] > req.bands[
        3
    ] >= 0 or not all(0 < v <= 100 for v in req.weights + req.penalties):
        raise HTTPException(422, "Check descending bands and positive weights")
    with m.lock, engine.begin() as db:
        m.cfg[sat] = req.model_dump()
        db.execute(
            fleet.update()
            .where(fleet.c.id == sat)
            .values(data=dict(identity=FLEET[sat], config=m.cfg[sat]))
        )
        record(db, user, "Settings", sat=sat, config=m.cfg[sat])
    return m.cfg[sat]


@app.post(P + "/preferences")
def preferences(data: dict, user=Depends(identity)):
    if len(json.dumps(data)) > 2048:
        raise HTTPException(413)
    with engine.begin() as db:
        db.execute(prefs.delete().where(prefs.c.owner == user[0]))
        db.execute(prefs.insert().values(owner=user[0], data=data))
    return data


@app.get(P + "/alerts/{sat}")
def listing(
    sat=Depends(valid),
    status: str = "",
    offset: int = Query(0, ge=0),
    user=Depends(identity),
):
    with engine.connect() as db:
        return rows(
            db,
            alerts,
            s.and_(alerts.c.sat == sat, alerts.c.status == status if status else True),
            100,
            offset,
        )


class Edit(BaseModel):
    status: Literal["Open", "Acknowledged", "Investigating", "Resolved", "Dismissed"]
    note: str = Field("", max_length=1000)


@app.post(P + "/incident/{id}")
def update(id: int, req: Edit, user=Depends(writer)):
    with engine.begin() as db:
        if not db.execute(
            alerts.update().where(alerts.c.id == id).values(status=req.status)
        ).rowcount:
            raise HTTPException(404)
        db.execute(
            incidents.insert().values(
                alert=id, data=dict(**req.model_dump(), actor=user[0])
            )
        )
        record(db, user, "Incident", id=id, **req.model_dump())
    return req


@app.get(P + "/incident/{id}")
def history(id: int, user=Depends(identity)):
    with engine.connect() as db:
        return rows(db, incidents, incidents.c.alert == id)


@app.get(P + "/audit")
def audits(user=Depends(admin)):
    with engine.connect() as db:
        return rows(db, audit)


@app.get(P + "/sample")
def example(user=Depends(identity)):
    return FileResponse("datasets/sample/thermal.csv")


@app.post(P + "/import/{sat}")
def upload(
    file: UploadFile,
    mapping: str = Form("{}"),
    units: str = Form("{}"),
    cadence: int = Form(5, ge=1, le=5),
    commit: bool = False,
    sat=Depends(valid),
    user=Depends(writer),
):
    try:
        content = file.file.read(5000001)
        if len(content) > 5000000:
            raise HTTPException(413)
        items, info = parse(
            content,
            file.filename.lower(),
            sat,
            json.loads(mapping),
            json.loads(units),
            cadence,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422, str(exc)[:300])
    if commit:
        from pathlib import Path

        with m.lock:
            staging = copy.copy(m)
            staging.history = {sat: copy.copy(m.history[sat])}
            staging.pending = {sat: m.pending[sat].copy()}
            with engine.begin() as db:
                did = db.execute(
                    datasets.insert().values(sat=sat, data=info)
                ).inserted_primary_key[0]
                staging.new(db, sat, dict(initial, state="Imported"))
                for i in range(0, len(items), 100):
                    staging.batch(db, sat, items[i : i + 100], did)
                record(db, user, "Import", dataset=did)
                root = Path(os.getenv("RAW_DIR", "raw"))
                root.mkdir(parents=True, exist_ok=True)
                (root / f"{did}.bin").write_bytes(content)
            m.history[sat] = staging.history[sat]
            m.pending[sat] = staging.pending[sat]
    return info


from .export import export


@app.get(P + "/report/{sat}/{fmt}")
def report(
    fmt: Literal["csv", "json", "pdf"], sat=Depends(valid), user=Depends(identity)
):
    snap = snapshot(sat)
    with engine.begin() as db:
        db.execute(
            reports.insert().values(sat=sat, data={"format": fmt, "actor": user[0]})
        )
        record(db, user, "Report", sat=sat, format=fmt)
    return export(sat, snap, m.net.meta, fmt)


if os.path.isdir("frontend/dist"):
    app.mount("/", StaticFiles(directory="frontend/dist", html=True))
