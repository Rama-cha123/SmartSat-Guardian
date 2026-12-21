from pathlib import Path
import json, joblib, torch
import numpy as np
from simulator.engine import K, SPEC, STEP
from ml.network import Autoencoder, Transformer, W, features, physical, corrected

GRAPH = {
    "Power": ["Computing", "Thermal", "Payload"],
    "Thermal": ["Computing", "Payload"],
    "Attitude": ["Communications", "Power"],
    "Computing": ["Communications", "Payload"],
    "Payload": ["Thermal"],
    "Communications": [],
}
ACTIONS = dict(
    zip(
        SPEC,
        [
            "Compare charge trend with array output and load. Check voltage calibration.",
            "Compare internal and battery probes with cooling demand.",
            "Review signal margin, packet losses and pointing history.",
            "Inspect wheel speed and pointing residuals together.",
            "Check workload, memory pressure and error logs.",
            "Verify acquisition schedule, supply and sensor continuity.",
        ],
    )
)
DEFAULT = dict(
    model="LSTM",
    forecast="Transformer + trend",
    cooldown=6,
    bands=[90, 75, 50, 25],
    weights=[2, 2, 1, 1, 1, 1],
    penalties=[35, 23, 12, 10, 10, 10],
    horizon=60,
)


class Pipeline:
    def __init__(self, path=Path("ml/artifacts")):
        self.path = path
        self.ready = all(
            (path / name).exists()
            for name in [
                "metrics.json",
                "scale.npz",
                "Transformer.pt",
                "Autoencoder.pt",
                "forest.joblib",
            ]
        )
        if not self.ready:
            self.meta = {"version": "Untrained", "detectors": {}, "forecast": {}}
            return
        self.meta = json.loads((path / "metrics.json").read_text())
        for cls in [Autoencoder, Transformer]:
            net = cls(self.meta["config"]["width"])
            net.load_state_dict(
                torch.load(path / (cls.__name__ + ".pt"), weights_only=True)
            )
            setattr(self, cls.__name__, net.eval())
        self.forest = joblib.load(path / "forest.joblib")
        scale = np.load(path / "scale.npz")
        self.trend_radius = scale["trend_radius"]
        self.mu, self.sd, self.radius = [scale[k] for k in ("mu", "sd", "radius")]

    @torch.inference_mode()
    def predict(self, rows, spec, cfg):
        raw = rows[-1]["raw"]
        x = np.array([[r["raw"].get(k) for k in K] for r in rows[-W:]], float)
        valid = np.isfinite(x)
        low, high = np.array([spec[k][2:] for k in K]).T
        warm = self.ready and len(x) == W and valid.mean() >= 0.75
        mu = self.mu if self.ready else (low + high) / 2
        sd = self.sd if self.ready else np.maximum((high - low) / 4, 0.1)
        z = np.nan_to_num((x - mu) / sd)
        err = z[-1] ** 2
        expected = mu
        count = cfg["horizon"] // STEP
        pred = np.repeat(x[-1:], count, axis=0)
        scores = {}
        if warm:
            t = torch.tensor(z[None], dtype=torch.float32)
            rec = self.Autoencoder(t)[0, -1].numpy()
            expected = rec * sd + mu
            err = (rec - z[-1]) ** 2
            scores = {
                "LSTM": float(err.mean()),
                "Statistical": float(abs(z[-1]).max()),
                "Isolation Forest": float(-self.forest.score_samples(z[-1:])[0]),
            }
            if cfg["forecast"].startswith("Transformer"):
                pred = physical(self.Transformer(t)[0, :count].numpy() * sd + mu)
                radius = self.radius
                if cfg["forecast"] == "Transformer + trend":
                    pred = corrected((z * self.sd + self.mu)[None], pred[None])[0]
                    radius = self.trend_radius
        model = cfg["model"] if warm else "Limits"
        threshold = self.meta["detectors"][model]["threshold"] if warm else 0
        exceed = (x[-1] < low) | (x[-1] > high)
        score = scores.get(model, float(exceed.sum()))
        detected = bool(score > threshold if warm else exceed.any())
        contrib = np.where(valid[-1], err, 0)
        top = int(contrib.argmax())
        fc = {}
        evidence = {}
        for j, k in enumerate(K):
            if not valid[-1, j]:
                continue
            discrete = spec[k][1] in ["count", "bool"]
            vals = pred[:, j]
            hits = np.where((vals < low[j]) | (vals > high[j]))[0]
            lead = (
                int(hits[0] + 1) * STEP
                if len(hits) and not discrete and not exceed[j]
                else None
            )
            fc[k] = dict(
                values=vals.round(4).tolist(),
                lead=lead,
                radius=radius[:count, j].round(4).tolist()
                if warm and cfg["forecast"].startswith("Transformer")
                else [],
            )
            evidence[k] = dict(
                error=float(contrib[j]),
                expected=float(expected[j]),
                outside=bool(exceed[j]),
                z=float(z[-1, j]),
            )
        stats = features(z) if len(z) > 1 else None
        systems = {}
        ranked = []
        for g, w in zip(SPEC, cfg["weights"]):
            keys = [k for k in K if spec[k][0] == g]
            present = [k for k in keys if k in evidence]
            availability = len(present) / len(keys)
            out = [k for k in present if evidence[k]["outside"]]
            risk = [k for k in present if fc[k]["lead"]]
            critical = sorted(present, key=lambda k: -evidence[k]["error"])
            local = bool(
                detected
                and (
                    K[top] in keys
                    or any(
                        contrib[K.index(k)] >= max(0.5, contrib[top] * 0.2)
                        for k in present
                    )
                )
            )
            flag = bool(local or out or not availability)
            recent = [r["systems"][g] for r in rows[:-1][-11:] if "systems" in r]
            freq = (sum(s["flag"] for s in recent) + flag) / (len(recent) + 1)
            factors = [
                float(local),
                min(1, len(out) * 0.65),
                freq,
                float(bool(risk)),
                max(1 - availability, 0.5 if rows[-1].get("delay_seconds") else 0),
                float(
                    any(
                        raw.get(k) == 0
                        for k in ["link", "sensor_ready"]
                        if k in present
                    )
                ),
            ]
            deductions = [round(a * b, 2) for a, b in zip(cfg["penalties"], factors)]
            health = max(0, round(100 - sum(deductions), 1)) if availability else None
            systems[g] = dict(
                health=health,
                flag=flag,
                out=out,
                risk=risk,
                availability=availability,
                deductions=deductions,
                action=ACTIONS[g],
                contributors=critical[:3],
            )
            if flag:
                lead = 0
                for s in reversed(recent):
                    if not s["flag"]:
                        break
                    lead += STEP
                strength = float(max([evidence[k]["error"] for k in critical] or [0]))
                ranked.append(
                    dict(
                        system=g,
                        strength=strength,
                        minutes=lead,
                        links=GRAPH[g],
                        alternative="Sensor calibration or missing packets",
                        action=ACTIONS[g],
                    )
                )
        for h in ranked:
            h["support"] = sum(systems[g]["flag"] for g in h["links"])
            h["rank"] = (
                np.log1p(h["strength"])
                + h["support"] * 0.4
                + min(1, h["minutes"] / 30)
                + len(systems[h["system"]]["out"]) * 0.3
            )
        ranked.sort(key=lambda h: -h["rank"])
        pairs = []
        if len(x) > 2:
            for j in np.argsort(-contrib)[1:5]:
                if z[:, top].std() and z[:, j].std():
                    pairs.append(
                        [
                            K[top],
                            K[j],
                            round(float(np.corrcoef(z[:, top], z[:, j])[0, 1]), 3),
                        ]
                    )
        for h in ranked:
            group = h["system"]
            association = max(
                [
                    abs(v)
                    for a, b, v in pairs
                    if spec[b][0] == group and spec[a][0] != group
                ]
                or [0]
            )
            h["association"] = association
            h["rank"] += 0.25 * association
        ranked.sort(key=lambda h: -h["rank"])
        usable = [
            (v["health"], w)
            for v, w in zip(systems.values(), cfg["weights"])
            if v["health"] is not None
        ]
        total = (
            round(sum(a * b for a, b in usable) / sum(b for _, b in usable), 1)
            if usable
            else None
        )
        return dict(
            health=total,
            category="Unavailable"
            if total is None
            else ["Healthy", "Minor deviation", "Warning", "Critical", "Severe"][
                sum(total < t for t in cfg["bands"])
            ],
            quality=float(valid[-1].mean())
            * (0.9 if rows[-1].get("delay_seconds") else 1),
            systems=systems,
            evidence=evidence,
            hypotheses=ranked,
            correlations=pairs,
            forecast=fc,
            forecaster=cfg["forecast"] if warm else "Persistence",
            model=model,
            scores=scores,
            score=score,
            threshold=threshold,
            detected=detected,
            drift=float(abs(z.mean(0)).mean()),
            features={k: v.tolist() for k, v in stats.items()} if stats else {},
        )
