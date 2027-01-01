"""Unpack results/*.tar.gz, check each run, and add its board to data/known_boards.json.

Run after every batch of rentals and re-upload this folder, so a later instance refuses a repeated board.
"""
import json
import tarfile

from common import GPUS, ROOT, check_run

RESULTS, KNOWN = ROOT / "results", ROOT / "data/known_boards.json"
known, counts = json.loads(KNOWN.read_text()), dict.fromkeys(GPUS, 0)
for archive in sorted(RESULTS.glob("*.tar.gz")):
    if not (RESULTS / archive.name[:-7]).exists():
        with tarfile.open(archive) as tar:
            tar.extractall(RESULTS, filter="data")
for run in sorted(p for p in RESULTS.glob("*/")):
    path = run / "grid/manifest.json"
    if not path.exists():
        print(run.name, "UNUSABLE: stopped before any configuration finished; the board can be rented again")
        continue
    manifest = json.loads(path.read_text())
    if run.name.startswith("pilot"):
        print(run.name, "pilot, not scored")
        continue
    problems = {n: check_run.run_problems(run / n) for n in ("grid", "long")}
    if problems["grid"]:  # not recorded as known, so the same board can be measured again
        print(run.name, "UNUSABLE, the board can be rented again\n  " + "\n  ".join(problems["grid"]))
        continue
    known[manifest["device"]["uuid"]] = run.name
    counts[manifest["device_key"]] += 1
    print(run.name, "OK" if not problems["long"] else "grid OK, block C unusable\n  " + "\n  ".join(problems["long"]))
KNOWN.write_text(json.dumps(known, indent=1))
print("usable boards:", counts, "(target: 4 each)")
