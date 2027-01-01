"""The second round on simulated boards: python -m pytest tests -q"""
import csv
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "harness"), str(ROOT / "tests")]
import roofline
import round2
from test_rehearsal import analysis, board, python

STAGES = list(round2.PLAN["stages"])


def test_general_equations_match_the_frozen_ones():
    k = {"phi": 6e14, "beta": 2e12, "overhead_prefill": 1e-3, "overhead_decode": 0.0, "read_fraction": 1.0, "extra_bytes": 0.0}
    for key in round2.NEW + round2.ANCHORS + [(16, 8192)]:
        for phase in ("prefill", "decode"):
            assert round2.predict(k, "llama", phase, *key) == pytest.approx(roofline.predict(k, phase, *key), rel=1e-12)


def test_new_configurations_were_never_measured_and_do_not_pad():
    grid = {(c["batch"], c["prompt_tokens"]) for c in json.loads((ROOT / "plans/grid.json").read_text())["configs"]}
    assert not grid & set(round2.NEW) and set(round2.ANCHORS) < grid
    assert all(b in (1, 2, 4, 8, 16) for s in round2.PLAN["stages"].values() for b, _ in s["configs"])


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """Two boards per GPU that follow the frozen coefficients, with the overhead on H100 and H200 only."""
    root = tmp_path_factory.mktemp("round2") / "p"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("results", "tables", "direct", "round2", "rental-logs", ".venv", ".hf",
                                                              "__pycache__", ".pytest_cache", "frozen2"))
    (root / "tables").mkdir()
    r = analysis(root, "analysis/round2.py", "--freeze")
    assert r.returncode == 0, r.stderr
    k = json.loads((root / "frozen2/coefficients.json").read_text())
    jobs = []
    for gpu in ("A100", "H100", "H200"):
        truth = k[gpu]["no overhead" if gpu == "A100" else "small overhead"]
        for i in range(2):
            fake = board(gpu, i, extra_step=1, phi=truth["phi"] * (1 + 0.004 * i), beta=truth["beta"], overhead_prefill=truth["overhead_prefill"], overhead_decode=0.0)
            (root / f"round2/{gpu}-{i}").mkdir(parents=True)
            jobs += [(fake, gpu, stage, f"round2/{gpu}-{i}/{stage}.jsonl") for stage in STAGES]
    with ThreadPoolExecutor(6) as pool:
        for r in pool.map(lambda j: python(root, j[0], "harness/round2.py", "--device", j[1], "--stage", j[2], "--out", j[3]), jobs):
            assert r.returncode == 0, r.stderr[-2000:]
    return root


def test_the_rules_find_what_was_planted(project):
    r = analysis(project, "analysis/round2.py")
    assert r.returncode == 0, r.stderr
    met = {}
    for line in r.stdout.split("## Rules")[1].split("##")[0].splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells[0] in ("A100", "H100", "H200"):
            met[cells[0], cells[1][0]] = cells[3]
    assert [met[g, "1"] for g in ("A100", "H100", "H200")] == ["yes"] * 3
    assert met["A100", "2"] == "no" and met["A100", "3"] == "no" and met["A100", "4"] == "yes"
    rows = list(csv.DictReader((project / "tables/round2_scores.csv").open()))
    small = {x["gpu"]: float(x["mape_pct"]) for x in rows if x["test"] == "new configurations" and x["model"] == "small overhead" and x["phase"] == "prefill"}
    assert small["H100"] < 0.5 and small["H200"] < 0.5
    assert "Boards left out: none" in r.stdout


def test_incomplete_and_repeated_boards_are_left_out(project, tmp_path):
    root = tmp_path / "p"
    shutil.copytree(project, root)
    path = root / "round2/H100-0/qwen.jsonl"
    path.write_text("\n".join(path.read_text().splitlines()[:-1]))
    known = json.loads((root / "data/known_boards.json").read_text())
    (root / "data/known_boards.json").write_text(json.dumps({**known, "GPU-fake-A100-1": "earlier"}))
    out = analysis(root, "analysis/round2.py").stdout
    assert "H100-0 (qwen.jsonl is incomplete)" in out and "A100-1 (this board was measured before)" in out


def test_nothing_is_scored_after_a_change(project, tmp_path):
    root = tmp_path / "p"
    shutil.copytree(project, root)
    path = root / "frozen2/predictions.csv"
    path.write_text(path.read_text().replace("A100", "H100", 1))
    r = analysis(root, "analysis/round2.py")
    assert r.returncode and "changed since the freeze" in r.stderr
