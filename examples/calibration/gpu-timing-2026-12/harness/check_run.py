"""Check a finished run on the instance: file hashes, failed trials, and CUDA-graph decode."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpu_energy_protocol as protocol  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def run_problems(folder: Path) -> list[str]:
    """Everything wrong with one plan's folder of a run (results/<run>/grid or .../long)."""
    plan_path = ROOT / "plans" / f"{folder.name}.json"
    plan = protocol.load_plan(plan_path)
    if not folder.is_dir():
        return ["not measured"]
    problems = protocol.manifest_problems(folder, protocol.sha256_file(plan_path), plan)
    if problems:
        return problems
    manifest = json.loads((folder / "manifest.json").read_text())
    if "aborted" in manifest:
        return manifest["aborted"]
    if "finished_utc" not in manifest:
        problems.append("the run stopped before it finished")
    path = folder / protocol.TRIALS_FILE
    records = protocol.read_trials(path) if path.exists() else []
    by_config: dict[str, list[dict]] = {}
    for record in records:
        by_config.setdefault(record["config_id"], []).append(record)
    for cid in manifest["config_order"]:
        group = by_config.get(cid, [])
        good = [r for r in group if r["status"] == "ok"]
        if len(good) != plan["warmup_trials"] + plan["trials"]:
            problems.append(f"{cid}: {len(good)} good trials, expected {plan['warmup_trials'] + plan['trials']}")
        for record in good:
            if record["warmup"]:
                steps = record.get("graph_steps") or {}
                if not steps.get("decode_graph") or steps.get("decode_eager"):
                    problems.append(f"{cid}: decode did not stay in CUDA graphs: {steps}")
    return problems


if __name__ == "__main__":
    run, bad = Path(sys.argv[1]), 0
    for name in ("grid", "long"):
        found = run_problems(run / name)
        bad += len(found)
        print(f"{name}: " + ("OK" if not found else "\n  ".join(["PROBLEMS", *found])))
    raise SystemExit(1 if bad else 0)
