"""A simulated GPU on a virtual clock, so the real harness runs its full plan in about a second.

FAKE_BOARD holds JSON: gpu, name, uuid, limit_w, and the true phi, beta, overheads and watts.
"""
import json
import os
import time

BOARD = json.loads(os.environ["FAKE_BOARD"])
clock, joules = 100.0, 5000.0


def advance(seconds, watts):
    global clock, joules
    clock += seconds
    joules += seconds * watts


time.perf_counter = lambda: clock
time.sleep = lambda s: advance(s, BOARD["idle_w"])
