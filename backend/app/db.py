import os
import datetime as dt
import sqlalchemy as s


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


url = os.getenv("DATABASE_URL", "sqlite:///aurora.db")
engine = s.create_engine(
    url,
    connect_args={"timeout": 30} if url.startswith("sqlite") else {},
    pool_pre_ping=True,
)
if url.startswith("sqlite"):

    @s.event.listens_for(engine, "connect")
    def pragmas(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")


meta = s.MetaData()
C = s.Column


def table(name, *cols, key=s.Integer):
    return s.Table(
        name,
        meta,
        C("id", key, primary_key=True),
        *cols,
        C("created", s.String, default=now),
        C("data", s.JSON, nullable=False),
    )


def sat():
    return C("sat", s.ForeignKey("satellites.id"), index=True)


users = table("users", C("role", s.String), key=s.String)
prefs = table("preferences", C("owner", s.ForeignKey("users.id"), unique=True))
fleet = table("satellites", key=s.String)
systems = table("subsystems", key=s.String)
sensors = table("sensors", C("system", s.ForeignKey("subsystems.id")), key=s.String)
runs = table("runs", sat())
datasets = table("datasets", sat())
models = table("models", key=s.String)
records = table(
    "telemetry",
    sat(),
    C("stamp", s.String),
    C("source", s.String),
    C("run", s.ForeignKey("runs.id")),
    C("dataset", s.ForeignKey("datasets.id")),
    C("version", s.ForeignKey("models.id")),
)
s.Index("time_lookup", records.c.sat, records.c.id)


def child(name):
    return table(
        name, C("record", s.ForeignKey("telemetry.id", ondelete="CASCADE"), unique=True)
    )


quality, health, anomalies, forecasts, hypotheses = map(
    child, ["quality", "health", "anomalies", "forecasts", "hypotheses"]
)
alerts = table(
    "alerts", sat(), C("system", s.ForeignKey("subsystems.id")), C("status", s.String)
)
incidents = table("incidents", C("alert", s.ForeignKey("alerts.id"), index=True))
audit = table("audit", C("actor", s.String), C("action", s.String))
reports = table("reports", sat())
