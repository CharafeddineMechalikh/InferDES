"""Fit the coefficients on the four November fit boards per GPU and freeze every prediction.

    python analysis/freeze.py          write frozen/
    python analysis/freeze.py --check  confirm frozen/ is intact and reproducible
"""
import csv
import io
import json
import sys

import roofline
from common import FIT_SET, GPUS, ROOT, november, protocol, timing_rows

FROZEN = ROOT / "frozen"
INPUTS = ("plans/grid.json", "plans/long.json", "data/november_boards.csv", "analysis/roofline.py",
          "analysis/common.py", "analysis/november.py", "analysis/freeze.py", "analysis/evaluate.py",
          "harness/measure_gpu_energy.py", "harness/gpu_energy_protocol.py", "harness/requirements.txt")


def build():
    boards, coefficients = november(), {}
    for gpu in GPUS:
        fit = [b["cells"] for b in boards.values() if b["gpu"] == gpu and b["set"] == FIT_SET]
        assert len(fit) == 4 and all(len(c) == 6 for c in fit), f"{gpu}: expected 4 fit boards with 6 configurations"
        rows = [r for cells in fit for r in timing_rows(cells)]
        watts = roofline.fit_power(fit)
        coefficients[gpu] = {"timing": {m: roofline.fit(m, rows) for m in roofline.MODELS},
                             "prefill_watts": watts[0], "decode_watts": watts[1]}
    text = io.StringIO()
    out = csv.writer(text, lineterminator="\n")
    out.writerow(["gpu", "block", "batch", "prompt_tokens", "phase", "model", "predicted_seconds"])
    for plan in ("grid", "long"):
        for c in protocol.load_plan(ROOT / f"plans/{plan}.json")["configs"]:
            for phase in ("prefill", "decode"):
                if phase == "prefill" and c.get("decode_only"):
                    continue
                for model, k in coefficients[c["device"]]["timing"].items():
                    out.writerow([c["device"], c["block"], c["batch"], c["prompt_tokens"], phase, model,
                                  f"{roofline.predict(k, phase, c['batch'], c['prompt_tokens']):.9g}"])
    rounded = json.loads(json.dumps(coefficients), parse_float=lambda x: float(f"{float(x):.9g}"))
    files = {"coefficients.json": json.dumps(rounded, indent=2) + "\n", "predictions.csv": text.getvalue()}
    sums = [(protocol.sha256_bytes(v.encode()), f"frozen/{k}") for k, v in files.items()]
    sums += [(protocol.sha256_file(ROOT / name), name) for name in INPUTS]
    files["SHA256SUMS"] = "".join(f"{h}  {n}\n" for h, n in sums)
    return files


def check():
    """Differences between frozen/ and what the current files produce."""
    return [name for name, text in build().items()
            if not (FROZEN / name).exists() or (FROZEN / name).read_text() != text]


if __name__ == "__main__":
    if "--check" in sys.argv:
        changed = check()
        print("frozen files are intact" if not changed else "CHANGED since the freeze: " + ", ".join(changed))
        raise SystemExit(1 if changed else 0)
    if (FROZEN / "SHA256SUMS").exists() and "--force" not in sys.argv:
        raise SystemExit("already frozen; use --force only before the first GPU run")
    for name, text in build().items():
        (FROZEN / name).write_text(text)
    print((FROZEN / "SHA256SUMS").read_text())
