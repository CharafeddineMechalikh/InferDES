"""Checks on the second round that were not fixed in advance (exploratory).

    python analysis/round2_checks.py

One A100 prefill step took 4.3 s instead of 1.55 s. The locked score keeps it. Here the median trial is used instead of the mean.
It also raises the locked A100 RMSE. Also: both prefill models over every one-step configuration, and request energy with predicted time. Writes tables/ROUND2_CHECKS.md.
"""
import json
import statistics as st

import round2
from common import GPUS, ROOT
from evaluate import table

LONG = [(1, 4096), (8, 4096), (1, 8192), (4, 8192)]


def median_steps(folder, stage):
    """{(batch, prompt): seconds}, the median over trials of each trial's median prefill step."""
    trials = {}
    for line in (folder / f"{stage}.jsonl").read_text().splitlines()[1:-1]:
        r = json.loads(line)
        if r.get("steps") and not r["warmup"]:
            trials.setdefault((r["batch"], r["prompt"]), []).append(st.median(s[1] for s in r["steps"]))
    return {key: st.median(v) for key, v in trials.items()}


def main():
    k, (used, _) = json.loads((round2.FROZEN / "coefficients.json").read_text()), round2.boards(ROOT / "round2")
    overhead, energy, second, spread, serial = [], [], [], [], []
    cv = lambda v: 100 * st.stdev(v) / st.fmean(v)
    for gpu in GPUS:
        mine = [b for b in used.values() if b["gpu"] == gpu]
        steps = [{**median_steps(ROOT / "round2" / b["run"], "short"),
                  **{key: v for key, v in median_steps(ROOT / "round2" / b["run"], "long").items() if key in LONG}} for b in mine]

        def error(model, keys):
            return [100 * st.fmean(abs(round2.predict(k[gpu][model], "llama", "prefill", *key) / s[key] - 1) for key in keys) for s in steps]

        short = [key for key in round2.NEW + round2.ANCHORS]
        for name, keys in (("eight new configurations", round2.NEW), ("single prompts of 128 and 256", [(1, 128), (1, 256)]),
                           ("up to 2,048 tokens, without those two", [key for key in short if key not in ((1, 128), (1, 256))]),
                           ("4,096 and 8,192 tokens", LONG), ("all 18", short + LONG)):
            a, b = error("no overhead", keys), error("small overhead", keys)
            overhead.append({"gpu": gpu, "configurations": name, "no overhead": st.fmean(a), "small overhead": st.fmean(b),
                             "boards where the overhead is better": f"{sum(y < x for x, y in zip(a, b))} of {len(a)}"})
        plain = k[gpu]["no overhead"]
        one_by_one = lambda b, p: b * round2.predict(plain, "llama", "prefill", 1, p)
        locked = [{key: b["short"][key]["step"] for key in short} for b in mine]
        serial.append({"gpu": gpu, **{f"{name}, {how}": 100 * st.fmean(abs(f(*key) / s[key] - 1) for s in locked for key in keys)
                                      for name, keys in (("eight new", round2.NEW), ("original six", round2.ANCHORS))
                                      for how, f in (("one step", lambda b, p: round2.predict(plain, "llama", "prefill", b, p)), ("one request at a time", one_by_one))}})
        w, errors = k[gpu]["watts"], {True: [], False: []}
        for b in mine:
            for key in short:
                c = b["short"][key]
                for predicted in errors:
                    p, d = ([round2.predict(k[gpu]["no overhead"], "llama", phase, *key) for phase in ("prefill", "decode")]
                            if predicted else (c["rs"] - c["ds"], c["ds"]))
                    errors[predicted].append(100 * abs((w["prefill"] * p + w["decode"] * round2.OUTPUT * d) / (c["rj"] + 511 * c["dj"]) - 1))
        energy.append({"gpu": gpu, "measured time": st.fmean(errors[False]), "predicted time": st.fmean(errors[True])})
        every = [100 * st.fmean(abs(round2.predict(k[gpu]["no overhead"], "qwen", "prefill", *key) / b["qwen"][key]["step"] - 1) for key in short) for b in mine]
        second.append({"gpu": gpu, "prefill error with 1 x 128 included": st.fmean(every)})
        decode = [cv([b["short"][key]["dj"] / b["short"][key]["ds"] for b in mine]) for key in short]
        direct = [cv([b["sync"][key]["rj"] / b["sync"][key]["rs"] for b in mine]) for key in short if key != (1, 128)]
        spread.append({"gpu": gpu, "decode, lowest": min(decode), "decode, highest": max(decode), "prefill without 1 x 128, highest": max(direct),
                       "idle": cv([b["idle_w"] for b in mine]), "idle_w per board": ", ".join(f"{b['idle_w']:.0f}" for b in mine)})
    text = "\n".join(["# Second round: checks added after seeing the results (exploratory)", "",
                      "## Prefill error in %, median trial", "", table(overhead, list(overhead[0])), "",
                      "## Request energy error in %, 512 output tokens, 14 configurations", "", table(energy, list(energy[0])), "",
                      "## Prefill error in % if a batch is prefilled one request at a time, as InferDES does (calculated, not simulated)", "",
                      table(serial, list(serial[0])), "",
                      "## Second model, all 14 configurations, in %", "", table(second, list(second[0])), "",
                      "## Power differences between the four boards, coefficient of variation in %", "", table(spread, list(spread[0])), ""])
    (ROOT / "tables/ROUND2_CHECKS.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
