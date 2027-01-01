"""Build data/november_boards.csv: one row per November board and configuration (Llama-3.1-8B).

    python analysis/november.py --mlsysim <cs249r_book>/mlsysim/paper/data --raw <folder with recovered raw trials>

Raw trials are used wherever they exist, after checking them against their manifest. The two
gpu-energy-workloads boards per GPU have only committed per-run means, so they lack idle power.
"""
import argparse
import csv
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
import gpu_energy_protocol as protocol  # noqa: E402

FIELDS = ["set", "gpu", "uuid", "power_limit_w", "driver", "batch", "prompt", "trials", "ps", "ds", "pj", "dj",
          "idle_w", "cv_ps", "cv_ds", "cv_pw", "cv_dw", "cv_idle"]


def summarize(records):
    """Means and within-run CVs of one configuration's measured trials."""
    config = {"output_tokens": records[0]["phases"]["generate"]["output_tokens"]}
    rows = []
    for r in records:
        p, d = (protocol.reported_summary(r, phase, config) for phase in ("prefill", "decode"))
        rows.append({"ps": p["seconds"] / p["units"], "pj": p["energy_j"] / p["units"], "pw": p["avg_power_w"],
                     "ds": d["seconds"] / d["units"], "dj": d["energy_j"] / d["units"], "dw": d["avg_power_w"],
                     "idle": protocol.phase_summary(r, "idle")["avg_power_w"]})
    mean = {k: st.fmean(r[k] for r in rows) for k in rows[0]}
    cv = {f"cv_{k}": st.stdev(r[k] for r in rows) / mean[k] if len(rows) > 1 else "" for k in ("ps", "ds", "pw", "dw", "idle")}
    return {"trials": len(rows), "idle_w": mean["idle"], **{k: mean[k] for k in ("ps", "ds", "pj", "dj")}, **cv}


def raw_rows(folder, name):
    manifest = json.loads((folder / "manifest.json").read_text())
    if "aborted" in manifest:
        return []
    if protocol.sha256_file(folder / "trials.jsonl") != manifest["trials_sha256"]:
        raise SystemExit(f"{folder}: trials.jsonl does not match its manifest")
    groups = {}
    for r in protocol.read_trials(folder / "trials.jsonl"):
        if "llama" in r["config_id"] and not r["warmup"] and r["status"] == "ok":
            groups.setdefault(r["config_id"], []).append(r)
    device, out = manifest["device"], []
    for cid, records in groups.items():
        batch, prompt = (int(x[1:]) for x in cid.split("-")[-2:])
        out.append({"set": name, "gpu": manifest["device_key"], "uuid": device["uuid"],
                    "power_limit_w": device["power_limit_mw"] // 1000, "driver": device["driver_version"],
                    "batch": batch, "prompt": prompt, **summarize(records)})
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mlsysim", type=Path, required=True)
    parser.add_argument("--raw", type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for folder in sorted((args.mlsysim / "gpu-energy/runs").iterdir()):
        if (folder / "trials.jsonl").exists() and not folder.name.startswith("pilot"):
            rows += raw_rows(folder, "gpu-energy")
    for folder in sorted((args.raw / "gpu-energy-boards").glob("*/")):
        rows += raw_rows(folder, "gpu-energy-boards")
    for seed in ("seed-2193", "seed-2198"):
        for folder in sorted((args.raw / "gpu-energy-seeds" / seed).glob("*/")):
            rows += raw_rows(folder, "gpu-energy-seeds/" + seed)
    # Committed per-run means: a check on the raw rows, and the only source for gpu-energy-workloads.
    index, checked, extra = {(r["uuid"], r["set"], r["batch"], r["prompt"]): r for r in rows}, 0, {}
    for c in csv.DictReader((args.mlsysim / "gpu-energy-boards/board_energy.csv").open()):
        if not c["workload"].endswith("Llama3_8B"):
            continue
        key = (c["gpu_uuid"], c["test"], int(c["batch"]), int(c["prompt_tokens"]))
        s, j = float(c["s_per_unit"]), float(c["j_per_unit"])
        a, b = ("ps", "pj") if c["phase"] == "prefill" else ("ds", "dj")
        if key in index:
            if abs(index[key][a] / s - 1) > 1e-3 or abs(index[key][b] / j - 1) > 1e-3:
                raise SystemExit(f"raw trials disagree with the committed mean: {key} {c['phase']}")
            checked += 1
        else:
            row = extra.setdefault(key, {f: "" for f in FIELDS} | {
                "set": c["test"], "gpu": c["device"], "uuid": c["gpu_uuid"], "power_limit_w": c["power_limit_w"],
                "driver": c["driver_version"], "batch": key[2], "prompt": key[3], "trials": c["trials"]})
            row[a], row[b] = s, j
    rows += extra.values()
    with (ROOT / "data/november_boards.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows; {checked} raw means match the committed ones; {len(extra)} rows from committed means only")


if __name__ == "__main__":
    main()
