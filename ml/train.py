import argparse, json, joblib, torch
from pathlib import Path
import numpy as np
from sklearn.metrics import (
    precision_recall_fscore_support,
    confusion_matrix,
    average_precision_score,
)
from sklearn.ensemble import IsolationForest
from simulator.engine import sample, K, SC, stamp, STEP, TARGET, S
from ml.network import Autoencoder, Transformer, windows, W, H, physical, corrected


def partition(start, n, mixed, seed):
    rows = []
    for i in range(n):
        age = i % 60 - 20
        sc = (i // 60) % 9 + 1 if mixed and 0 <= age < 26 else 0
        rows.append(sample(start + i, seed, sc, age, 26, 0.85))
    x = np.array([[r["raw"][k] for k in K] for r in rows], float)
    return (
        x,
        np.array([r["label"] for r in rows]),
        np.array([SC.index(r["truth"]) for r in rows]),
    )


def metrics(y, s, t):
    pred = s > t
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    p, r, f, _ = precision_recall_fscore_support(
        y, pred, average="binary", zero_division=0
    )
    delays = []
    starts = np.flatnonzero(y & ~np.r_[False, y[:-1]])
    for i in starts:
        end = next((j for j in range(i, len(y)) if not y[j]), len(y))
        hit = np.flatnonzero(pred[i:end])
        if len(hit):
            delays.append(int(hit[0]) * STEP)
    return dict(
        precision=p,
        recall=r,
        F1=f,
        accuracy=float((tp + tn) / len(y)),
        false_alarm_rate=float(fp / (fp + tn)),
        average_precision=average_precision_score(y, s),
        matrix=[[int(tn), int(fp)], [int(fn), int(tp)]],
        threshold=float(t),
        events=len(starts),
        events_detected=len(delays),
        mean_delay_min=float(np.mean(delays)) if delays else None,
    )


def main(a):
    torch.manual_seed(a.seed)
    path = Path("ml/artifacts")
    path.mkdir(exist_ok=True)
    train, _, _ = partition(0, 1800, False, a.seed)
    val, vy, _ = partition(1800, 1080, True, a.seed + 1)
    test, y, sc = partition(4500, 1620, True, a.seed + 3)
    mu = train.mean(0)
    sd = np.maximum(train.std(0), 0.15)

    def split(x):
        z = torch.tensor(windows(np.nan_to_num((x - mu) / sd)), dtype=torch.float32)
        return z[:, :W], z[:, W:]

    tr, future = split(train)
    va, vf = split(val)
    te, tf = split(test)
    mask = ~windows(vy).any(1)
    clean = ~windows(vy)[:, :W].any(1)

    def align(arr):
        return arr[W - 1 : -H]

    y, sc, vy = map(align, (y, sc, vy))
    forest = IsolationForest(n_estimators=48, random_state=a.seed).fit(
        tr[:, -1].numpy()
    )
    report = dict(
        version=a.version,
        source="Aurora synthetic v1",
        test_start=stamp(4500 + W - 1),
        test_end=stamp(6120 - H - 1),
        windows=len(y),
        positive=int(y.sum()),
        distribution={name: int((sc == j).sum()) for j, name in enumerate(SC)},
        config=vars(a),
        detectors={},
        forecast={},
    )

    def evaluate(name, v, t):
        threshold = np.quantile(v[clean], 0.99)
        report["detectors"][name] = metrics(y, t, threshold)
        print(name, report["detectors"][name], flush=True)

    evaluate(
        "Statistical", abs(va[:, -1]).amax(1).numpy(), abs(te[:, -1]).amax(1).numpy()
    )
    evaluate(
        "Isolation Forest",
        -forest.score_samples(va[:, -1]),
        -forest.score_samples(te[:, -1]),
    )

    def fit(cls, target, valid):
        model = cls(a.width)
        optimizer = torch.optim.Adam(model.parameters(), lr=0.004)
        best = float("inf")
        checkpoint = path / (cls.__name__ + ".candidate")
        for epoch in range(a.epochs):
            model.train()
            for idx in torch.randperm(len(tr)).split(a.batch):
                loss = (model(tr[idx]) - target[idx]).square().mean()
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
            model.eval()
            with torch.no_grad():
                score = (model(va[mask]) - valid[mask]).square().mean().item()
            print(cls.__name__, epoch, score, flush=True)
            if score < best - 1e-5:
                best = score
                saved = epoch
                torch.save(model.state_dict(), checkpoint)
            elif epoch - saved >= 4:
                break
        model.load_state_dict(torch.load(checkpoint, weights_only=True))
        report[cls.__name__ + "_validation_MSE"] = best
        return model

    ae = fit(Autoencoder, tr, va)
    with torch.no_grad():
        err = lambda x: (ae(x)[:, -1] - x[:, -1]).square().numpy()
        e = err(te)
        evaluate("LSTM", err(va).mean(1), e.mean(1))
        report["global_error"] = dict(zip(K, e.mean(0).tolist()))
        detected = (
            (e.mean(1) > report["detectors"]["LSTM"]["threshold"]) & y & (sc != 7)
        )
        # Include payload for the full six-way ranking
        from simulator.engine import SPEC

        ranking = np.argsort(
            -np.stack([e[:, [S[k][0] == g for k in K]].max(1) for g in SPEC], 1), 1
        )
        ranks = [
            list(r).index(list(SPEC).index(TARGET[c])) + 1
            for r, c in zip(ranking[detected], sc[detected])
        ]
        report["reconstruction_localization"] = {
            "detected_nonmissing": len(ranks),
            **{
                f"top_{k}": float(np.mean(np.array(ranks) <= k)) if ranks else None
                for k in [1, 2]
            },
        }
    transformer = fit(Transformer, future, vf)
    with torch.no_grad():
        bounds = np.array([S[k][2:] for k in K])
        outside = lambda x: (x < bounds[:, 0]) | (x > bounds[:, 1])
        observed = windows(test)[:, W:]
        current = windows(test)[:, W - 1 : W]
        for name, output in [
            ("Transformer", transformer(te).numpy()),
            (
                "Transformer + trend",
                (
                    corrected(te.numpy() * sd + mu, transformer(te).numpy() * sd + mu)
                    - mu
                )
                / sd,
            ),
            ("Persistence", te[:, -1:].expand(-1, H, -1).numpy()),
        ]:
            prediction = physical(output * sd + mu)
            delta = np.where(np.isfinite(current), (prediction - observed) / sd, np.nan)
            errors = delta * sd
            continuous = np.array([S[k][1] not in ["bool", "count"] for k in K])
            eligible = (
                np.isfinite(current)
                & ~outside(current)
                & continuous
                & np.isfinite(observed)
            )
            predictions = outside(prediction) & eligible
            actual = outside(observed) & eligible
            # Match first excursions by channel, direction and step.
            same_direction = (prediction < bounds[:, 0]) == (observed < bounds[:, 0])
            first = (predictions.cumsum(axis=1) == 1) & predictions
            match = first & actual & (actual.cumsum(axis=1) == 1) & same_direction
            hits = match.any(2)
            lead = (hits.argmax(1)[hits.any(1)] + 1) * STEP
            report["forecast"][name] = dict(
                scaled_MAE=float(np.nanmean(abs(delta))),
                scaled_RMSE=float(np.sqrt(np.nanmean(delta**2))),
                predicted_sensor_crossings=int(first.sum()),
                actual_sensor_crossings=int(actual.any(1).sum()),
                matched_sensor_crossings=int(match.sum()),
                matched_windows=len(lead),
                mean_matched_lead_minutes=float(lead.mean()) if len(lead) else None,
                MAE=dict(zip(K, np.nanmean(abs(errors), axis=(0, 1)).tolist())),
                RMSE=dict(zip(K, np.sqrt(np.nanmean(errors**2, axis=(0, 1))).tolist())),
            )
        trend_radius = np.quantile(
            abs(
                corrected(
                    va[mask].numpy() * sd + mu, transformer(va[mask]).numpy() * sd + mu
                )
                - (vf[mask].numpy() * sd + mu)
            ),
            0.9,
            axis=0,
        )
        radius = np.quantile(
            abs(
                physical(transformer(va[mask]).numpy() * sd + mu)
                - (vf[mask].numpy() * sd + mu)
            ),
            0.9,
            axis=0,
        )
    import shap

    sv = shap.TreeExplainer(forest).shap_values(te[::8, -1].numpy())
    report["forest_mean_abs_SHAP"] = dict(zip(K, abs(sv).mean(0).tolist()))
    old = path / "metrics.json"
    if old.exists() and not a.replace:
        prior = json.loads(old.read_text())
        if any(
            report[k] > prior[k]
            for k in ["Autoencoder_validation_MSE", "Transformer_validation_MSE"]
        ):
            print("Candidate rejected by validation")
            return
    for cls in [Autoencoder, Transformer]:
        (path / (cls.__name__ + ".candidate")).replace(path / (cls.__name__ + ".pt"))
    np.savez(path / "scale.npz", mu=mu, sd=sd, radius=radius, trend_radius=trend_radius)
    joblib.dump(forest, path / "forest.joblib")
    old.write_text(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for k, v in dict(
        width=32, epochs=24, batch=64, seed=41, version="aurora-4"
    ).items():
        p.add_argument("--" + k, type=type(v), default=v)
    p.add_argument("--replace", action="store_true")
    main(p.parse_args())
