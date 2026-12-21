import os, tempfile
from pathlib import Path

tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(tmp.name) / "tests.db")
os.environ["DEMO"] = "1"
import pytest, numpy as np, pandas as pd
from fastapi.testclient import TestClient
from backend.app import main as a
from backend.app.ingest import parse
from ml.network import windows, W, H
from ml.train import metrics
from simulator.engine import sample, spec, K
from ml.infer import DEFAULT

P = "/api/v1"


@pytest.fixture(scope="module")
def client():
    a.meta.create_all(a.engine)
    with TestClient(a.app) as client:
        yield client


def test_generator():
    assert sample(66, 7) == sample(66, 7) != sample(66, 8)
    assert list(sample(3)["raw"]) == K


def test_windows():
    x, y = windows(np.arange(100)), windows(np.arange(100, 150))
    assert x.shape == (101 - W - H, W + H) and x.max() < y.min()


def test_metrics():
    m = metrics(np.array([False, True, True, False]), np.array([0, 0, 1, 0]), 0)
    assert m["matrix"] == [[2, 0], [1, 1]] and m["mean_delay_min"] == 5


def test_imports():
    data = b"t,v\n1700000300,23\n1700000000,27\n1700000000,28\n"
    r, info = parse(data, "a.csv", "AU-01", {"t": "timestamp", "v": "voltage"}, {}, 5)
    assert (
        info["duplicates"] == 1
        and r[0]["raw"]["voltage"] == 28
        and r[0]["timestamp"] < r[1]["timestamp"]
    )
    with pytest.raises(ValueError):
        parse(
            data,
            "a.csv",
            "AU-01",
            {"t": "timestamp", "v": "voltage"},
            {"voltage": "A"},
            5,
        )
    frame = pd.DataFrame({"timestamp": [1700000000], "voltage": [25]})
    for name, raw in [
        ("x.json", frame.to_json(orient="records").encode()),
        ("x.parquet", frame.to_parquet()),
    ]:
        assert parse(raw, name, "AU-01", {}, {}, 5)[0][0]["raw"]["voltage"] == 25


def test_predict(client):
    h = [sample(i) for i in range(11)]
    end = sample(11, scenario=5)
    fn = lambda r: a.m.net.predict(h + [r], spec("AU-01"), DEFAULT)
    fault = fn(end)
    assert fault["detected"] and fault["hypotheses"][0]["system"] == "Computing"
    assert fault["health"] < fn(sample(11))["health"]
    assert fn(dict(end, truth="Normal", label=False))["score"] == fault["score"]
    assert fn(sample(11, scenario=7))["systems"]["Payload"]["health"] is None
    assert len(fault["forecast"]["voltage"]["values"]) == 12


def test_api(client):
    assert len(client.get(P + "/fleet").json()) == 3
    assert client.get(P + "/fleet/no").status_code == 404
    assert (
        client.post(
            P + "/simulation/AU-01", json={"action": "Start", "speed": 30}
        ).status_code
        == 422
    )
    for action in ["Start", "Pause", "Resume", "Stop", "Reset"]:
        res = client.post(P + "/simulation/AU-01", json={"action": action})
        assert res.is_success, res.text
    for name in ["json", "pdf", "csv"]:
        assert client.get(P + "/report/AU-01/" + name).is_success
    assert (
        client.post(
            P + "/import/AU-01", files={"file": ("bad.csv", b"foo\n1")}
        ).status_code
        == 422
    )
    assert (
        client.post(
            P + "/import/AU-01",
            files={
                "file": ("good.csv", Path("datasets/sample/thermal.csv").read_bytes())
            },
        ).json()["records"]
        == 80
    )
    assert (
        client.post(P + "/incident/9999", json={"status": "Resolved"}).status_code
        == 404
    )
    assert client.get(P + "/audit").json()


def test_auth(client, monkeypatch):
    monkeypatch.setattr(a, "demo", False)
    assert client.get(P + "/fleet").status_code == 401
    with a.engine.begin() as db:
        db.execute(
            a.users.insert().values(
                id="reader",
                role="Observer",
                data={"hash": a.PasswordHasher().hash("unit-test-only")},
            )
        )
    token = client.post(
        P + "/login", json=dict(name="reader", password="unit-test-only")
    ).json()["token"]
    headers = {"Authorization": "Bearer " + token}
    assert client.get(P + "/fleet", headers=headers).is_success
    assert (
        client.post(
            P + "/simulation/AU-02", headers=headers, json={"action": "Reset"}
        ).status_code
        == 403
    )
    assert client.get(P + "/audit", headers=headers).status_code == 403


def test_stream(client):
    import asyncio

    async def run():
        response = await a.stream("AU-01", ("demo", "Administrator"))
        assert (await anext(response.body_iterator)).startswith("data: ")

    asyncio.run(run())
