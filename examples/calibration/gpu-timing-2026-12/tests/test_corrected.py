"""The extra-step correction: python -m pytest tests -q"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "harness"), str(ROOT / "tests")]
import corrected
import direct_check
import roofline
from common import timing_rows
from test_rehearsal import board, python

TRUTH = {"phi": 6e14, "beta": 2e12, "overhead_prefill": 0.0, "overhead_decode": 0.0}
KEYS = [(b, p) for b in (1, 8, 16) for p in (128, 2048)]


def cells_with_extra_step():
    out = {}
    for key in KEYS:
        step = roofline.predict(TRUTH, "decode", *key)
        out[key] = {"ps": roofline.predict(TRUTH, "prefill", *key) + step, "ds": step, "pj": 1.0, "dj": 0.1}
    return out


def test_the_extra_step_looks_like_an_overhead_until_it_is_removed():
    raw = cells_with_extra_step()
    assert roofline.fit("M2", timing_rows(raw))["overhead_prefill"] > 0.005
    k = roofline.fit("M2", timing_rows(corrected.remove_step(raw)))
    assert k["overhead_prefill"] < 1e-4 and k["phi"] == pytest.approx(TRUTH["phi"], rel=0.01)


@pytest.mark.parametrize("steps, accepted", [(1034, True), (1022, False)])
def test_correction_needs_the_step_counters_to_agree(tmp_path, steps, accepted):
    folder = tmp_path / "run/grid"
    folder.mkdir(parents=True)
    trial = {"warmup": True, "config_id": "x", "graph_steps": {"decode_graph": steps},
             "phases": {"prefill": {"units": 10}, "generate": {"units": 2, "output_tokens": 512}}}
    (folder / "trials.jsonl").write_text(json.dumps(trial) + "\n")
    if accepted:
        assert corrected.count_extra_steps(tmp_path) == 1
    else:
        with pytest.raises(SystemExit):
            corrected.count_extra_steps(tmp_path)


def test_direct_check_finds_the_prefill_time_that_was_planted(tmp_path):
    fake = board("H100", extra_step=1)
    for engine in ("async", "sync"):
        r = python(ROOT, fake, "harness/direct_prefill.py", "--device", "H100", "--engine", engine, "--out", tmp_path / f"{engine}.jsonl")
        assert r.returncode == 0, r.stderr[-2000:]
    _, rows = direct_check.compare(tmp_path)
    assert len(rows) == 14
    for x in rows:
        truth = 1e3 * roofline.predict(fake, "prefill", x["batch"], x["prompt_tokens"])
        assert x["timed_step_ms"] == pytest.approx(truth, rel=1e-3) and x["sync_request_ms"] == pytest.approx(truth, rel=1e-3)
        assert x["request_ms"] > truth * 1.001 and x["subtracted_ms"] == pytest.approx(truth, rel=0.02)


def test_direct_check_refuses_an_engine_without_the_extra_step(tmp_path):
    for engine in ("async", "sync"):
        assert python(ROOT, board("H100"), "harness/direct_prefill.py", "--device", "H100", "--engine", engine,
                      "--out", tmp_path / f"{engine}.jsonl").returncode == 0
    with pytest.raises(SystemExit):
        direct_check.compare(tmp_path)
