"""Rehearse the whole experiment without a GPU: python -m pytest tests -q"""
import csv
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "harness")]
import gpu_energy_protocol as protocol
import roofline

NAMES = {g: d["expected_name"] for g, d in json.loads((ROOT / "plans/grid.json").read_text())["devices"].items()}
FROZEN = json.loads((ROOT / "frozen/coefficients.json").read_text())


def board(gpu, i=0, **change):
    """A board whose truth is M2, with +-2% board effects and a 0.4 ms decode overhead."""
    k, scale = FROZEN[gpu]["timing"]["M2"], 1 + (i - 1.5) * 0.013
    return {"gpu": gpu, "name": NAMES[gpu], "uuid": f"GPU-fake-{gpu}-{i}", "limit_w": 400 if gpu == "A100" else 700,
            "phi": k["phi"] * scale, "beta": k["beta"] * 1.05 * scale, "overhead_prefill": k["overhead_prefill"],
            "overhead_decode": 4e-4, "idle_w": 100, "prefill_w": FROZEN[gpu]["prefill_watts"],
            "decode_w": FROZEN[gpu]["decode_watts"], **change}


def python(root, fake, *args):
    env = {**os.environ, "FAKE_BOARD": json.dumps(fake), "PYTHONPATH": str(ROOT / "tests/fakes"), "GPU_PROVIDER": "test"}
    return subprocess.run([sys.executable, *map(str, args)], cwd=root, env=env, capture_output=True, text=True)


def measure(root, fake, plan, out, *extra):
    return python(root, fake, "harness/measure_gpu_energy.py", "--plan", f"plans/{plan}.json", "--device", fake["gpu"],
                  "--known-boards", "data/known_boards.json", "--out", out, *extra)


@pytest.fixture(scope="session")
def project(tmp_path_factory):
    """A copy of the project with 12 simulated boards measured by the real harness."""
    root = tmp_path_factory.mktemp("project") / "p"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("results", "tables", ".venv", ".hf", "__pycache__", ".pytest_cache"))
    jobs = [(g, i, plan) for g in NAMES for i in range(4) for plan in ("grid", "long")]
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(lambda j: measure(root, board(j[0], j[1]), j[2], f"results/{j[0].lower()}-{j[1]}/{j[2]}"), jobs))
    for r in done:
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return root


def analysis(root, *args):
    return subprocess.run([sys.executable, *args], cwd=root, capture_output=True, text=True)


def test_full_campaign_recovers_the_planted_truth(project):
    r = analysis(project, "analysis/evaluate.py")
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader((project / "tables/timing.csv").open()))
    held = {(x["gpu"], x["model"], x["phase"]): x for x in rows if x["test"].startswith("T2")}
    assert len(held) == 18
    for gpu in NAMES:
        assert all(held[gpu, m, "prefill"]["boards"] == "4" for m in roofline.MODELS)
        assert float(held[gpu, "M2", "prefill"]["mape_pct"]) < 3
        assert float(held[gpu, "M1", "prefill"]["mape_pct"]) > 8
    longs = list(csv.DictReader((project / "tables/long_context.csv").open()))
    assert len(longs) == 12
    for x in longs:
        beta = FROZEN[x["gpu"]]["timing"]["M2"]["beta"] * 1.05 / 1e9
        assert abs(float(x["beta_gb_s"]) / beta - 1) < 0.03 and abs(float(x["decode_overhead_ms"]) - 0.4) < 0.25
        assert abs(float(x["error_pct"])) < 4 and abs(float(x["bridge_shift_pct"])) < 0.1
    power = [x for x in csv.DictReader((project / "tables/power_transfer.csv").open()) if "fake" in x["board"]]
    assert len(power) == 12 and all(float(x["frozen_mape_pct"]) < 0.5 for x in power)


def test_order_is_shuffled_per_board_and_decode_uses_graphs(project):
    orders = [tuple(json.loads((project / f"results/h100-{i}/grid/manifest.json").read_text())["config_order"]) for i in range(4)]
    assert len(set(orders)) == 4 and len({frozenset(o) for o in orders}) == 1 and len(orders[0]) == 14
    warm = [r for r in protocol.read_trials(project / "results/h100-0/long/trials.jsonl") if r["warmup"]]
    assert len(warm) == 3 and all(r["graph_steps"]["decode_graph"] > 0 and "decode_eager" not in r["graph_steps"] for r in warm)


def test_eager_decode_is_caught(project, tmp_path):
    folder = tmp_path / "long"
    shutil.copytree(project / "results/h100-0/long", folder)
    records = protocol.read_trials(folder / "trials.jsonl")
    records[0]["graph_steps"]["decode_eager"] = 5
    (folder / "trials.jsonl").unlink()
    for r in records:
        protocol.append_trial(folder, r)
    header = json.loads((folder / "manifest.json").read_text())
    protocol.write_manifest(folder, {k: v for k, v in header.items() if k not in ("schema", "trials", "trials_file", "trials_sha256")})
    import check_run
    assert any("CUDA graphs" in p for p in check_run.run_problems(folder))


def test_edited_trials_are_rejected(project, tmp_path):
    folder = tmp_path / "grid"
    shutil.copytree(project / "results/a100-0/grid", folder)
    path = folder / "trials.jsonl"
    path.write_text(path.read_text().replace('"trial":1', '"trial":2', 1))
    import check_run
    assert check_run.run_problems(folder)


KNOWN = next(iter(json.loads((ROOT / "data/known_boards.json").read_text())))


@pytest.mark.parametrize("change, reason", [({"uuid": KNOWN}, "already measured"), ({"limit_w": 500}, "power limit"),
                                            ({"name": "NVIDIA A100 80GB PCIe"}, "plan expects"), ({"no_counter": 1}, "energy counter"),
                                            ({"busy": 60}, "busy")])
def test_unusable_boards_are_refused(tmp_path, change, reason):
    fake = board("A100", **change)
    r = python(ROOT, fake, "harness/preflight.py", "--device", "A100", "--disk", tmp_path)
    assert r.returncode == 1 and reason in r.stdout, r.stdout + r.stderr
    if reason in ("already measured", "power limit", "plan expects"):
        assert measure(ROOT, fake, "grid", tmp_path / "run").returncode == 2


@pytest.mark.parametrize("change, reason", [({"max_seq_len_to_capture": 8192}, "CUDA graphs"), ({"max_model_len": 8192}, "max_model_len")])
def test_plan_rejects_engines_that_would_distort_decode(change, reason):
    plan = json.loads((ROOT / "plans/long.json").read_text())
    plan["workloads"]["llama31_8b"]["vllm"].update(change)
    assert any(reason in p for p in protocol.plan_problems(plan))


def test_plan_rejects_padded_batches_and_hidden_multistep_prefill():
    plan = json.loads((ROOT / "plans/long.json").read_text())
    plan["configs"][1]["batch"] = 12
    del plan["configs"][2]["decode_only"]
    problems = "\n".join(protocol.plan_problems(plan))
    assert "pad it" in problems and "max_num_batched_tokens" in problems


def test_blocks_match_the_protocol():
    grid = json.loads((ROOT / "plans/grid.json").read_text())["configs"]
    blocks = {b: {(c["batch"], c["prompt_tokens"]) for c in grid if c["block"] == b} for b in "AB"}
    assert blocks["A"] == {(b, p) for b in (1, 8, 16) for p in (128, 2048)}
    assert blocks["B"] == {(b, p) for b in (1, 4, 16) for p in (512, 1024)} | {(4, 128), (4, 2048)}


def test_coefficients_match_inferdes():
    m1 = FROZEN["H100"]["timing"]["M1"]
    # The published values were fitted from a CSV rounded to six digits.
    assert m1["phi"] / 1e12 == pytest.approx(539.7492, rel=1e-5) and m1["beta"] / 1e9 == pytest.approx(2148.868, rel=1e-5)
    watts = {g: (round(c["prefill_watts"], 1), round(c["decode_watts"], 1)) for g, c in FROZEN.items()}
    assert watts == {"A100": (388.9, 322.6), "H100": (688.7, 490.2), "H200": (683.5, 532.7)}


def test_changes_after_the_freeze_stop_the_evaluation(project, tmp_path):
    root = tmp_path / "p"
    shutil.copytree(project, root)
    (root / "frozen/predictions.csv").write_text((root / "frozen/predictions.csv").read_text().replace("A100,B", "A100,A", 1))
    r = analysis(root, "analysis/evaluate.py")
    assert r.returncode and "changed since the freeze" in r.stderr


def test_pod_script_end_to_end(tmp_path):
    """pod_run.sh with a stand-in uv: pilot, then a full run, then collect."""
    root = tmp_path / "p"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("results", "tables", ".venv", ".hf", "__pycache__", ".pytest_cache"))
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "uv").write_text(f'''#!/bin/bash
[ "$1" = venv ] || exit 0
mkdir -p .venv/bin
printf '#!/bin/bash\\n[ "$1" = harness/fetch_weights.py ] && exit 0\\nexec {sys.executable} "$@"\\n' > .venv/bin/python
chmod +x .venv/bin/python
''')
    (bin_dir / "uv").chmod(0o755)
    def run(fake, *args):
        env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "FAKE_BOARD": json.dumps(fake),
               "PYTHONPATH": str(ROOT / "tests/fakes"), "GPU_PROVIDER": "test"}
        return subprocess.run(["bash", "pod_run.sh", *args], cwd=root, env=env, capture_output=True, text=True)
    bad = run(board("H100", limit_w=650), "H100")
    assert bad.returncode and "DO NOT USE" in bad.stdout and "installing" not in bad.stdout
    for fake, args in ((board("H100", 7), ("H100", "pilot")), (board("H100", 8), ("H100",))):
        r = run(fake, *args)
        assert r.returncode == 0 and "== done" in r.stdout, r.stdout[-3000:] + r.stderr[-2000:]
        assert "== ALL OK" in r.stdout, r.stdout[-2000:]
    archives = list((root / "results").glob("*.tar.gz"))
    assert len(archives) == 2
    r = run(board("H100", 6, extra_step=1), "H100", "round2")
    assert r.returncode == 0 and "== ALL OK" in r.stdout, r.stdout[-3000:] + r.stderr[-2000:]
    second = next((root / "results").glob("round2-*.tar.gz"))
    folder = root / "results" / second.name[:-7]
    assert {f.stem for f in folder.iterdir()} == {"short", "sync", "long", "qwen"}
    shutil.rmtree(folder)
    second.unlink()
    for a in archives:
        shutil.rmtree(root / "results" / a.name[:-7])
    r = analysis(root, "analysis/collect.py")
    assert r.returncode == 0 and "'H100': 1" in r.stdout, r.stdout + r.stderr
    known = json.loads((root / "data/known_boards.json").read_text())
    assert "GPU-fake-H100-8" in known and "GPU-fake-H100-7" not in known  # the pilot board may still be scored

    # A crash partway keeps what finished, still makes the archive, skips block C, and reports failure.
    time.sleep(1.1)  # run names carry the second, and a simulated run takes less than one
    crashed = run(board("H100", 9, crash_after=20), "H100")
    assert crashed.returncode == 1 and "CHECK FAILED" in crashed.stdout and "measuring long" not in crashed.stdout
    name = next(a.name for a in (root / "results").glob("*.tar.gz") if a not in archives)
    assert protocol.read_trials(root / "results" / name[:-7] / "grid/trials.jsonl")
    r = analysis(root, "analysis/collect.py")
    assert r.returncode == 0 and "can be rented again" in r.stdout and "'H100': 1" in r.stdout, r.stdout + r.stderr


def test_rental_image_settings_are_overridden():
    """RunPod images preset hf_transfer, which is not among the pinned packages, and another HF_HOME."""
    script = (ROOT / "pod_run.sh").read_text()
    assert "HF_HUB_ENABLE_HF_TRANSFER=0" in script and 'HF_HOME="$PWD/.hf"' in script
    assert script.index("HF_HUB_ENABLE_HF_TRANSFER=0") < script.index("fetch_weights.py")


def test_weak_hosts_are_refused():
    import preflight
    assert not preflight.host_problems("12.4", 8) and not preflight.host_problems("13.0", 24)
    assert preflight.host_problems("12.2", 8) and preflight.host_problems("12.4", 6) and preflight.host_problems(None, 8)


def test_bad_block_c_keeps_the_grid_and_is_reported(project, tmp_path):
    root = tmp_path / "p"
    shutil.copytree(project, root)
    shutil.rmtree(root / "results/h100-0/long")
    path = root / "results/a100-1/grid/trials.jsonl"
    path.write_text(path.read_text().replace('"trial":1', '"trial":2', 1))
    r = analysis(root, "analysis/evaluate.py")
    assert r.returncode == 0, r.stderr
    held = {(x["gpu"], x["boards"]) for x in csv.DictReader((root / "tables/timing.csv").open()) if x["test"].startswith("T2")}
    assert held == {("A100", "3"), ("H100", "4"), ("H200", "4")}
    out = {(x["run"], x["plan"]) for x in csv.DictReader((root / "tables/excluded.csv").open())}
    assert out == {("h100-0", "long"), ("a100-1", "grid")} and "Excluded runs" in (root / "tables/REPORT.md").read_text()


def test_a_slow_host_is_visible_and_separated(tmp_path):
    """An extra 8 ms of host time breaks frozen prefill but not the version with the board's own overhead."""
    root = tmp_path / "p"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("results", "tables", ".venv", ".hf", "__pycache__", ".pytest_cache"))
    k = FROZEN["H100"]["timing"]["M2"]
    slow = board("H100", 1, phi=k["phi"], beta=k["beta"], overhead_prefill=k["overhead_prefill"] + 0.008, reasons=0x20)
    assert measure(root, slow, "grid", "results/h100-1/grid").returncode == 0
    r = analysis(root, "analysis/evaluate.py")
    assert r.returncode == 0, r.stderr
    row = next(csv.DictReader((root / "tables/hosts.csv").open()))
    own = next(csv.DictReader((root / "tables/own_overhead.csv").open()))
    assert float(row["held_out_prefill_mape_pct"]) > 8 and row["slowdowns"] == "software thermal"
    assert float(own["mape_pct"]) < 0.5 and abs(float(own["own_overhead_max_ms"]) - 1e3 * k["overhead_prefill"] - 8) < 0.1
