"""Loading of November and new per-board data into one shape."""
import csv
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "harness"), str(ROOT / "analysis")]
import check_run  # noqa: E402
import gpu_energy_protocol as protocol  # noqa: E402
from november import summarize  # noqa: E402

GPUS = ("A100", "H100", "H200")
LIMIT_W = {"A100": 400, "H100": 700, "H200": 700}
FIT_SET = "gpu-energy-boards"
# NVML clock-event bits that mean the board was held back. The software power cap (4) is normal at full load.
SLOWDOWNS = {0x8: "hardware slowdown", 0x20: "software thermal", 0x40: "hardware thermal", 0x80: "power brake"}
VALUES = ("ps", "ds", "pj", "dj", "idle_w", "cv_ps", "cv_ds", "cv_pw", "cv_dw", "cv_idle")


def november():
    """{uuid: {"gpu", "set", "limit", "cells": {(batch, prompt): values}}}; two seeds on one board are averaged."""
    groups = {}
    for r in csv.DictReader((ROOT / "data/november_boards.csv").open()):
        board = groups.setdefault(r["uuid"], {"gpu": r["gpu"], "set": r["set"].split("/")[0],
                                              "limit": int(r["power_limit_w"]), "cells": {}})
        board["cells"].setdefault((int(r["batch"]), int(r["prompt"])), []).append(
            {k: float(r[k]) for k in VALUES if r[k] != ""})
    for board in groups.values():
        board["cells"] = {key: {k: st.fmean(c[k] for c in cells) for k in cells[0]}
                          for key, cells in board["cells"].items()}
    return groups


def host(manifest, records):
    """What differs between hosts and could be mistaken for a board or model effect."""
    environment, states = manifest["environment"], [p[k] for r in records for p in r["phases"].values()
                                                     for k in ("state_start", "state_end") if k in p]
    reasons = 0
    for state in states:
        reasons |= state["clock_event_reasons"]
    return {"cpu": environment.get("cpu_model"), "cpu_cores": environment.get("cpu_cores_allowed"),
            "platform": environment.get("platform"), "driver": manifest["device"]["driver_version"],
            "max_temp_c": max(s["temperature_c"] for s in states),
            "slowdowns": ", ".join(name for bit, name in SLOWDOWNS.items() if reasons & bit) or "none"}


def new_runs(folder):
    """Verified new runs and a log of what was left out, by data integrity only and never by result.

    {uuid: {"gpu", "run", "provider", "host", "grid": cells, "long": cells}}, [{"run", "plan", "reason"}].
    Pilots are never scored. A bad block C leaves the grid of that run usable.
    """
    boards, excluded = {}, []
    for run in sorted(p for p in Path(folder).glob("*/") if not p.name.startswith("pilot")):
        problems = {name: check_run.run_problems(run / name) for name in ("grid", "long")}
        excluded += [{"run": run.name, "plan": name, "reason": "; ".join(p)} for name, p in problems.items() if p]
        if problems["grid"]:
            continue
        for name in ("grid", "long"):
            if problems[name]:
                continue
            manifest = json.loads((run / name / "manifest.json").read_text())
            uuid, records = manifest["device"]["uuid"], protocol.read_trials(run / name / "trials.jsonl")
            board = boards.setdefault(uuid, {"gpu": manifest["device_key"], "run": run.name,
                                             "provider": manifest.get("provider"), "grid": {}, "long": {}})
            if board["run"] != run.name:
                raise SystemExit(f"{run.name} and {board['run']} measured the same board")
            if name == "grid":
                board["host"] = host(manifest, records)
            groups = {}
            for r in records:
                if not r["warmup"]:
                    groups.setdefault(r["config_id"], []).append(r)
            for cid, group in groups.items():
                batch, prompt = (int(x[1:]) for x in cid.split("-")[-2:])
                board[name][(batch, prompt)] = summarize(group)
    return boards, excluded


def timing_rows(cells):
    return [{"phase": phase, "batch": b, "prompt": p, "seconds": c[key]}
            for (b, p), c in cells.items() for phase, key in (("prefill", "ps"), ("decode", "ds"))]
