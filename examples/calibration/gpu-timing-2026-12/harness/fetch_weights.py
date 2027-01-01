"""Download the pinned weights of the named plans (default grid) and check every shard against the plan's SHA-256."""
import hashlib
import json
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

plans = [json.loads((Path(__file__).resolve().parents[1] / f"plans/{name}.json").read_text()) for name in sys.argv[1:] or ["grid"]]
for spec in (w for plan in plans for w in plan["workloads"].values()):
    path = Path(snapshot_download(spec["hf_model"], revision=spec["hf_revision"],
                                  allow_patterns=["*.json", "*.safetensors", "tokenizer.model"],
                                  ignore_patterns=["original/*"]))
    for name, expected in spec["weights_sha256"].items():
        digest = hashlib.sha256()
        with open(path / name, "rb") as handle:
            for block in iter(lambda: handle.read(1 << 24), b""):
                digest.update(block)
        if digest.hexdigest() != expected:
            raise SystemExit(f"{name}: SHA-256 does not match the plan")
    print(f"weights verified: {path}")
