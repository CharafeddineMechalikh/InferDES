---
description: "The Tessera execution-graph mode: audit of the serving engine, required extension, acceptance checks and implementation status."
---
# Tessera execution model - design, audit and implementation status

This page records the audit of InferDES's serving engine against the needs of the Tessera
manuscript, the design of the extension that prices Tessera's three layouts under explicitly
hypothetical device and network profiles, and its implementation status. Results are not reported
here. They live in `results/tessera/` and in the manuscript.

## 1. Audit result

InferDES (source: `src/main/java/com/mechalikh/inferdes`) supports:

- one model served by one replica on one device (`ReplicaServer` runs a prefill chunk or a decode
  iteration at a time);
- several replicas of that model, routed by `InferenceService`, including heterogeneous fleets and
  prefill/decode disaggregation with a key-value hand-off;
- analytical, calibrated and profile-based cost models (`cost/`), a paged KV cache (`memory/`), an
  access-link FIFO ledger (`network/AccessLink`), pair-wise `topology.*` hand-off bearers, and an
  optional access link from clients to a serving site;
- analytical tensor and pipeline parallelism estimates (`model.tensorParallelSize`,
  `model.pipelineStages`) that shard weights, KV cache and per-step arithmetic and charge
  all-reduce or stage hand-off traffic;
- reasoning-token and agentic tool-call workloads, a simulated tool service, the demand ledger and
  deterministic repetition with request-level artifacts (`experiment/`, `metrics/`).

It does **not** support a general execution graph in the serving path, and the analytical
parallelism estimate does not make one:

- arbitrary inter-worker messages such as query broadcasts, K/V uploads to a separate attention
  cluster, or partial-attention reductions;
- simultaneous occupancy of independent device timelines by one request, or explicit pipeline-stage
  timelines and bubbles;
- arbitrary pair-wise traffic between serving machines beyond the prefill-to-decode cache hand-off
  selected by `deployment.fabric` or `topology.*`.

Therefore modelling Tessera workers as four ordinary InferDES replicas would be scientifically
wrong: it would price four independent serving streams, not one inference execution graph. An
explicit extension is required, and it lives beside the unchanged serving path in `tessera/`.

## 2. Required extension

Introduce a Tessera execution-graph mode, leaving the existing serving path untouched. A request
owns a graph of dependent operations. Every operation is bound to an independent simulated device
and consumes that device's exclusive resource for its priced duration. Communication is an event
on a link object with its own FIFO ledger and bandwidth/propagation accounting.

### Operation types

| Operation | Device | Prerequisite | Produces |
|---|---|---|---|
| `EMBED` | decoder | arrival | hidden rows |
| `LAYER_PROJECT` (norm, QKV, RoPE) | stage owning layer | hidden rows | Q, K, V |
| `KV_UPLOAD` | link to attention worker | K, V | cache append at worker |
| `QUERY_BROADCAST` | link to each attention worker | Q | local attention input |
| `LOCAL_ATTEND` | attention worker | query + owned cache | `(lmax, sumexp, out)` |
| `REDUCE` | stage (hybrid) or decoder (position) | all replies | merged attention output |
| `LAYER_FINISH` (o-proj, MLP) | stage owning layer | merged output | hidden rows |
| `ACTIVATION_TRANSFER` | link to next stage | hidden rows | input on next stage |
| `FINAL_NORM_LOGITS` | decoder | last stage output | next token |

Layouts are graphs, not replicas:

- **position-sharded:** `EMBED -> LAYER_PROJECT -> QUERY_BROADCAST -> LOCAL_ATTEND ->
  REDUCE -> LAYER_FINISH`, KV held on the attention devices;
- **pipeline:** stage-local attention, activations crossing consecutive stages;
- **hybrid:** stage projection, KV upload to the attention cluster, remote attention, reduction
  inside the stage, activation to the next stage.

Prefill micro-pipelining is a schedule over `(chunk, stage)` nodes with edges
`(c,s) -> (c-1,s)` and `(c,s) -> (c,s-1)`. Single-sequence decode stays serial.

### Payload derivation (mandatory)

Transfer sizes must be read from the model geometry and the actual protocol, not invented. The
companion exporter in `distributed_llm/trace_export.py` writes `tessera.trace/v1` JSONL with raw
tensor bytes:

- benchmark shard: `positions * layers * H_kv * d * 8 * 2`;
- generation KV append: `positions * layers * H_kv * d * 4 * 2`;
- query to one worker: `queries * H_q * d * 4`;
- merge reply: `queries * (2 * H_q * 8 + H_q * d * 8)`.

Framing (NPZ/JSON, HTTP headers) and CPU-side copying must be declared as separate overhead terms,
not folded into these raw byte counts.

### Memory accounting

Report both maximum per-device memory and aggregate deployment memory:

- weights per stage from actual checkpoint tensor sizes;
- KV per attention worker or per stage from `M_KV = 2 * L * H_kv * d * N * b`, partitioned by real
  ownership (strided or contiguous), counted once;
- activations, communication buffers and coordinator state;
- feasibility against each device's declared capacity.

### Provenance and limits

Every artifact must state simulator revision, scenario, model geometry, device and link profiles,
seed, repetitions, cost model and calibration status. Categories that must stay separate are
measured laptop results, measured calibration, literature-derived parameters, hypothetical
profiles and simulated outputs. An InferDES run must never be described as a latency measurement
on real hardware.

## 3. Acceptance checks before any result is quoted

1. Three explicit execution graphs, one per layout.
2. A stage or worker cannot start before every input event has completed.
3. A transfer cannot complete before bandwidth and propagation time elapse.
4. Two operations cannot consume one exclusive device at the same instant. Independent devices can
   run concurrently and shared links queue.
5. Memory allocation cannot exceed a device capacity without an explicit failure or admission
   rejection.
6. Fixed input and seed reproduce byte-identical artifacts.
7. Memory accounting matches an independent analytical calculation.
8. All InferDES tests keep passing. New tests cover the graph scheduler, dependency ordering, link
   contention and memory guards.
9. Figures and tables are generated from raw CSV/JSONL artifacts only.

## 4. Status

Audit: complete. Design: recorded above. Implementation: complete in
`src/main/java/com/mechalikh/inferdes/tessera/` (`TesseraScenario`, `TesseraGraph`,
`TesseraEngine`, `TesseraRunner`, plus `TesseraVmaxProbe`) with its own CLI, raw CSV/JSONL
artifacts, SHA-256 manifest and dependency, exclusivity, determinism and memory tests. The existing
InferDES serving path is unchanged by this mode and the full test suite passes, including the
Tessera tests.

Experiments: complete. `scripts/tessera_sweep.py` generated 339 scenarios across five experiments.
Raw CSVs, PDF figures, scenario files and a manifest are in `results/tessera/`. The sweep found
that the first implementation charged all 28 layers to the decoder in every layout and omitted the
query-count factor from attention FLOPs. Both were corrected and the whole sweep regenerated before
any number was quoted. A further run showed that the in-flight chunk window does not change the
makespan with balanced homogeneous stages, which is reported as a negative result rather than
hidden.

Manuscript: the InferDES simulation section in `paper/main.tex` reports these results as modelled
estimates under hypothetical profiles. Tables are generated by `paper/make_tables.py` from the raw
CSVs. No simulated number is presented as a hardware measurement or as a validation of Tessera's
numerical correctness.
