"""InferDES roofline for Llama-3.1-8B, and the three fits compared in the protocol.

seconds = max(F / phi, B / beta) + overhead, with F and B as in RooflineAnalyticalCostModel.java.
A batch of b prompts is one step with F = b * prefillFlops(p) and the weights read once.
A decode step is evaluated at the mean context of its 511 iterations, prompt + 256 tokens.
"""
import numpy as np

PARAMETERS = 8_030_261_248
LAYERS = 32
QUERY_DIMENSION = 4096
KV_BYTES = 2 * LAYERS * 8 * 128 * 2
WEIGHT_BYTES = 2 * PARAMETERS
OUTPUT_TOKENS = 512
MODELS = ("M1", "M1b", "M2")


def work(phase, batch, prompt):
    """Floating-point operations and memory bytes of one step."""
    if phase == "prefill":
        flops = batch * (2 * PARAMETERS * prompt + 4 * LAYERS * QUERY_DIMENSION * prompt * (prompt + 1) / 2)
        return flops, WEIGHT_BYTES + KV_BYTES * batch * prompt
    context = batch * (prompt + OUTPUT_TOKENS // 2)
    return (2 * PARAMETERS * batch + 4 * LAYERS * QUERY_DIMENSION * context,
            WEIGHT_BYTES + KV_BYTES * context + KV_BYTES * batch)


def predict(c, phase, batch, prompt):
    flops, moved = work(phase, batch, prompt)
    return max(flops / c["phi"], moved / c["beta"]) + c[f"overhead_{phase}"]


def fit_m1(rows):
    """The recipe of InferDES fit_power.py: batch 1 only, phi from the 2,048-token prefill, beta from decode."""
    mean = lambda phase, prompt: np.mean([r["seconds"] for r in rows
                                          if (r["phase"], r["batch"], r["prompt"]) == (phase, 1, prompt)])
    flops, _ = work("prefill", 1, 2048)
    moved = sum(WEIGHT_BYTES + KV_BYTES * (p + 256) for p in (128, 2048))
    return {"phi": float(flops / mean("prefill", 2048)),
            "beta": float(moved / (mean("decode", 128) + mean("decode", 2048))),
            "overhead_prefill": 0.0, "overhead_decode": 0.0}


def fit_log(rows, prefill_overhead=False, decode_overhead=False, phi=None, beta=None):
    """Least mean squared log error over all rows, by repeatedly refined grid search. A given phi or beta is held."""
    F, B = np.array([work(r["phase"], r["batch"], r["prompt"]) for r in rows], float).T
    t = np.array([r["seconds"] for r in rows])
    pre = np.array([r["phase"] == "prefill" for r in rows])
    lo = np.array([np.log(5e13), np.log(3e11), 0.0, 0.0])
    hi = np.array([np.log(3e15), np.log(1e13), 0.05 if prefill_overhead else 0.0, 0.01 if decode_overhead else 0.0])
    for i, fixed in enumerate((phi, beta)):
        if fixed is not None:
            lo[i] = hi[i] = np.log(fixed)
    floor, ceiling = lo.copy(), hi.copy()
    points = 21
    for _ in range(14):
        axes = [np.linspace(a, b, points) if b > a else np.array([a]) for a, b in zip(lo, hi)]
        # The two phases share phi and beta only, so each overhead is chosen independently.
        phi, beta = np.exp(axes[0])[:, None, None], np.exp(axes[1])[None, :, None]
        base = np.maximum(F / phi, B / beta)
        total, picks = 0.0, []
        for mask, grid in ((pre, axes[2]), (~pre, axes[3])):
            if not mask.any():
                picks.append(np.zeros(base.shape[:2], int))
                continue
            error = np.stack([np.sum(np.log((base[..., mask] + d) / t[mask]) ** 2, axis=-1) for d in grid], -1)
            total = total + error.min(-1)
            picks.append(error.argmin(-1))
        i, j = np.unravel_index(np.argmin(total), total.shape)
        best = np.array([axes[0][i], axes[1][j], axes[2][picks[0][i, j]], axes[3][picks[1][i, j]]])
        width = (hi - lo) * 0.3
        lo, hi = np.maximum(floor, best - width), np.minimum(ceiling, best + width)
    return {"phi": float(np.exp(best[0])), "beta": float(np.exp(best[1])),
            "overhead_prefill": float(best[2]), "overhead_decode": float(best[3])}


def fit(model, rows):
    return {"M1": lambda: fit_m1(rows), "M1b": lambda: fit_log(rows),
            "M2": lambda: fit_log(rows, prefill_overhead=True)}[model]()


def fit_power(boards):
    """Prefill and decode watts as in InferDES fit_power.py: total joules over total seconds.

    ``boards`` is a list of {(batch, prompt): {"ps", "pj", "ds", "dj"}}.
    """
    cells = [c for board in boards for c in board.values()]
    steps = sum(n - 1 for n in (16, 128, 512))
    return (sum(c["pj"] for c in cells) / sum(c["ps"] for c in cells),
            sum(steps * c["dj"] for c in cells) / sum(steps * c["ds"] for c in cells))


def energy_errors(watts, board):
    """Signed relative request-energy errors at 16, 128 and 512 output tokens, with measured durations."""
    return [(watts[0] * c["ps"] + watts[1] * (n - 1) * c["ds"]) / (c["pj"] + (n - 1) * c["dj"]) - 1
            for c in board.values() for n in (16, 128, 512)]
