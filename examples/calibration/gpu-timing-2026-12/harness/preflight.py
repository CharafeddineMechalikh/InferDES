#!/usr/bin/env python3
"""Check a rented GPU in seconds, before paying to download anything. Needs only nvidia-ml-py.

    python preflight.py --device H100

Exit code 0 means the board can be used. Any other code: delete the instance and rent another.
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_gpu_energy as runner  # noqa: E402


def host_problems(cuda: str | None, cores: float) -> list[str]:
    """The November runs reserved 8 CPU cores; vLLM schedules every decode step on the CPU."""
    problems = []
    if cuda is None or tuple(int(x) for x in cuda.split(".")) < (12, 4):
        problems.append(f"the driver supports CUDA {cuda}, 12.4 or newer is needed")
    if cores < 8:
        problems.append(f"only {cores:g} CPU cores are allowed, 8 are needed")
    return problems


def check(device_key: str, disk: str = "/", need_gb: int = 60, any_board: bool = False) -> list[str]:
    spec = json.loads((ROOT / "plans/grid.json").read_text())["devices"][device_key]
    known = {} if any_board else json.loads((ROOT / "data/known_boards.json").read_text())
    meter = runner.Meter(0, 0.05)
    device = meter.identity()
    print(json.dumps({k: device[k] for k in ("name", "uuid", "driver_version", "enforced_power_limit_mw")}, indent=1))
    cores = runner.usable_cpus()
    print(f"CPU: {runner.cpu_model()}, {cores:g} cores allowed; CUDA {device['cuda_driver_version']}")
    problems = runner.board_problems(device, spec, known) + host_problems(device["cuda_driver_version"], cores)
    if meter.nvml.nvmlDeviceGetCount() != 1:
        problems.append("more than one GPU is visible; rent a single-GPU instance")
    try:
        before = meter.energy_mj()
        time.sleep(1.0)
        if meter.energy_mj() <= before:
            problems.append("the NVML energy counter does not advance")
    except Exception as exc:
        problems.append(f"the NVML energy counter cannot be read: {exc}")
    try:
        busy = meter.nvml.nvmlDeviceGetUtilizationRates(meter.handle).gpu
        if busy > 5:
            problems.append(f"the GPU is already {busy}% busy")
    except Exception as exc:
        problems.append(f"GPU utilization cannot be read: {exc}")
    free = shutil.disk_usage(disk).free / 1e9
    # A second run on the same instance finds the packages and weights already there.
    present = sum(f.lstat().st_size for name in (".hf", ".venv") for f in (Path(disk) / name).rglob("*")
                  if not f.is_symlink() and f.is_file()) / 1e9
    if free + present < need_gb:
        problems.append(f"{free:.0f} GB free on {disk}, {max(need_gb - present, 0):.0f} GB needed")
    return problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", required=True, choices=("A100", "H100", "H200"))
    parser.add_argument("--disk", default="/")
    parser.add_argument("--any-board", action="store_true", help="allow a board that was measured before")
    args = parser.parse_args()
    found = check(args.device, args.disk, any_board=args.any_board)
    print("OK: this board can be used" if not found else "DO NOT USE THIS BOARD:\n  " + "\n  ".join(found))
    raise SystemExit(1 if found else 0)
