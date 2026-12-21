import torch
from torch import nn
import numpy as np
from simulator.engine import K, STEP

torch.set_num_threads(1)
W = 12
H = 60 // STEP
N = len(K)


def windows(x):
    return np.stack([x[i : i + W + H] for i in range(len(x) - W - H + 1)])


def features(x):
    return dict(
        mean=x.mean(0),
        spread=x.std(0),
        rate=(x[-1] - x[-2]) / STEP,
        lag=x[-2],
        ema=np.average(x, axis=0, weights=0.8 ** np.arange(len(x))[::-1]),
        minimum=x.min(0),
        maximum=x.max(0),
        trend=(x[-1] - x[0]) / (len(x) - 1),
        balance=x[-1, 5] - x[-1, 6],
    )


class Autoencoder(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.enc = nn.LSTM(N, width, 2, batch_first=True)
        self.dec = nn.LSTM(width, width, batch_first=True)
        self.out = nn.Linear(width, N)

    def forward(self, x):
        z = self.enc(x)[0][:, -1:]
        return self.out(self.dec(z.expand(-1, W, -1))[0])


class Transformer(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.embed = nn.Linear(N, width)
        self.pos = nn.Parameter(torch.randn(W, width) * 0.1)
        self.block = nn.TransformerEncoderLayer(
            width, 4, width * 2, 0.05, batch_first=True
        )
        self.out = nn.Linear(width, H * N)

    def forward(self, x):
        return self.out(self.block(self.embed(x) + self.pos)[:, -1]).reshape(-1, H, N)


def physical(values):
    from simulator.engine import S

    result = values.copy()
    for i, k in enumerate(K):
        _, u, a, _ = S[k]
        if a >= 0:
            result[..., i] = np.maximum(0, result[..., i])
        if u in ("%", "bool"):
            result[..., i] = np.minimum(100 if u == "%" else 1, result[..., i])
        if u in ("count", "bool"):
            result[..., i] = np.rint(result[..., i])
    return result


def corrected(history, forecast):
    """Continue a consistent four-sample trend on slowly varying channels only."""
    result = forecast.copy()
    for key in (
        "internal",
        "battery_temp",
        "payload_temp",
        "voltage",
        "charge",
        "cooling",
    ):
        j = K.index(key)
        diff = np.diff(history[:, -4:, j], axis=1)
        slope = np.median(diff, axis=1)
        consistent = (np.sign(diff) == np.sign(slope[:, None])).all(axis=1)
        path = history[:, -1:, j] + slope[:, None] * np.arange(1, result.shape[1] + 1)
        result[consistent, :, j] = path[consistent]
    return physical(result)
