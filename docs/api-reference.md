---
description: "The InferDES code map: every package under com.mechalikh.inferdes, the classes it holds, and the responsibility of each, so you know where to make a change or which class to call."
---
# API reference

InferDES is a thin layer over the PureEdgeSim discrete-event engine: the engine supplies the event
queue, the clock, the entity registry and the seeded randomness, and InferDES supplies the domain
objects, the serving entity, the analytical models, the policies and the reporting. This page maps
that layer. It lists each package and the responsibility of every class in it; method-level detail
lives on [Javadoc](https://javadoc.io/doc/io.github.charafeddinemechalikh/inferdes).

All code is under `com.mechalikh.inferdes`.

## `cli`

| Class | Responsibility |
| --- | --- |
| `Main` | The command-line entry point. Parses the flags, loads one scenario file, runs the experiment, writes the artifacts, and returns a stable exit code (`0` ok, `2` usage, `3` scenario, `4` run). |

## `config`

| Class | Responsibility |
| --- | --- |
| `Scenario` | Parses and validates one scenario properties file. The loader is strict: a key that is set but never read is reported, and a missing or malformed value is an error rather than a default. |
| `Settings` | Typed access to scenario properties (models, devices, deployment, replica limits, policies, workload, targets) with their validation rules and units. |
| `TraceLoader` | Reads a recorded trace file into replayable rows, applying the time scaling named in the scenario. |

## `domain`

| Class | Responsibility |
| --- | --- |
| `InferenceRequest` | A single serving request. Extends the engine's `AbstractQueueElement`, so it carries the queue ordering, and holds its state, timings, prompt/response sizes, request metadata and provenance. |
| `ModelProfile` | The model being served: parameter count, context limit, per-token KV bytes, and the terms the roofline reads. |
| `GpuProfile` | A device: compute throughput, memory bandwidth, memory capacity, interconnect bandwidth, and the constant or phase-split power levels. |
| `Parallelism` | Tensor-parallel and pipeline-stage geometry, sharding and collective/hand-off terms read by the roofline. |
| `RequestState` | The request state machine (`CREATED`, `ARRIVED`, `ADMITTED`, `QUEUED`, `PREFILLING`, `DECODING`, `WAITING_TOOL`, `TRANSFERRING`, `PREEMPTED`, `TRUNCATED`, `COMPLETED`, `REJECTED`, `CANCELLED`, `TIMED_OUT`) and its legal transitions. |
| `OutcomeReason` | Why a request ended: completed, truncated, rejected by admission, timed out, cancelled, or stopped at the context limit. |
| `Provenance` | The label on every estimate: `SYNTHETIC`, `LITERATURE`, or `MEASURED`. |
| `TraceRecord` | One row of a replayed trace: arrival instant, prompt length, generated length and optional reasoning/tool-loop fields. |

## `engine`

| Class | Responsibility |
| --- | --- |
| `InferenceService` | The serving entity. A `SimEntity` subclass that drives the clock-by-clock loop, owns the replicas, and applies the policies. |
| `ReplicaServer` | One replica. Role-aware: a prefill replica prices no decode and a decode replica prices no prefill; a colocated replica does both. Holds the running batch and the KV pool and advances one step at a time. |
| `ReplicaSpec` | A replica's configuration: its device profile, its serving limits, its phase role, its execution policy and its cache policy during tool waits. |
| `WorkloadPlan` | How requests arrive: the arrival pattern, the length distributions, or a trace to replay, including reasoning and agentic tool-loop settings. |
| `WorkloadSource` | Generates or replays the arrival stream feeding the service. |

## `cost`

| Class | Responsibility |
| --- | --- |
| `ExecutionCostModel` | The interface that prices a step given the batch, the cache and the device. |
| `RooflineAnalyticalCostModel` | The analytical roofline: the binding term between compute and memory bandwidth for prefill and decode. |
| `CalibratedRooflineCostModel` | The roofline with fitted coefficients, used when `cost.calibration.source` names the fit. |
| `ProfileCostModel` | Measured step-duration interpolation from a profile CSV, with extrapolation and batch-one held-out handling. |
| `CostEstimate` | A priced step, carrying its latency, flops, bytes, binding term, provenance label, calibration flag and warnings. |
| `DecodeBatch` | The set of sequences decoding together in a step and the cost of that step. |

## `quality`

| Class | Responsibility |
| --- | --- |
| `QualityModel` | Maps a terminal request's granted fidelity and delivered tokens to a score in `[0, 1]`. |
| `CurveQualityModel` | Six analytic q(f) families, an optional token blend, and a measured-curve override. |
| `MeasuredQualityCurve` | Validated piecewise-linear interpolation of `fidelity,quality` points from a CSV. |

## `memory`

| Class | Responsibility |
| --- | --- |
| `GpuMemoryManager` | The device memory budget: reserves and releases KV blocks and decides when capacity refuses a request. |
| `KvCachePool` | The paged KV cache: block rounding, allocation per sequence, and the capacity an admission policy checks against. |

## `network`

| Class | Responsibility |
| --- | --- |
| `AccessLink` | One access bearer: a first-in first-out store-and-forward queue in each direction, charged on the prompt and on the response and reported as its own columns. |
| `LinkProfile` | The link's capacity and latency profile. Extends the engine's `LinkProfile`, extracted in PureEdgeSim 6.1. |

## `policy`

Three decision layers, each an interface with shipped implementations. A policy that lives outside
the engine is loaded by name through the class-loading hook; it needs a public no-argument constructor.

**Admission** decides whether a request enters.

| Class | Responsibility |
| --- | --- |
| `AdmissionPolicy` | Interface; returns an `AdmissionDecision` for a request against the current state. |
| `AdmissionDecision` | The admit/reject outcome and its reason. |
| `UnlimitedAdmission` | Admits everything (the baseline). |
| `QueueLimitAdmission` | Rejects once the queue exceeds a bound. |
| `CacheCapacityAdmission` | Rejects when the KV pool cannot hold the prompt. |
| `ContextBudgetAdmission` | Reserves prompt, predicted answer and a workload-level context forecast for reasoning and tool results. |
| `PredictedDeadlineAdmission` | Rejects when the predicted completion would miss the deadline. |
| `CompositeAdmission` | Chains several admission rules. |

**Routing** decides which replica takes a request.

| Class | Responsibility |
| --- | --- |
| `RoutingPolicy` | Interface; picks a replica. |
| `ReplicaLoad` | A read-only view of each replica's queue and batch, used by the load-aware routers. |
| `RoundRobinRouting` | Cycles through replicas. |
| `LeastQueuedRouting` | Sends to the replica with the shortest queue. |
| `LeastPredictedWorkRouting` | Sends to the replica with the least predicted work. |
| `StaticOrderRouting` | Sends to the first feasible replica in declared tier order. |
| `PortfolioRiskRouting` | Scores feasible replicas from resident demand covariance, projected KV pressure and the demand ledger, publishing `placement_decisions.csv`. |
| `OnlineStatistics` | Online mean/variance helper used by the portfolio-risk policy with configurable mode, window and decay. |

**Scheduling** decides the order within a queue.

| Class | Responsibility |
| --- | --- |
| `SchedulingPolicy` | Interface; orders the next batch. |
| `FirstComeFirstServed` | Arrival order (the baseline). |
| `PriorityFirst` | Higher priority first. |
| `ShortestExpectedFirst` | Shortest expected work first. |
| `ShortestOracleFirst` | Shortest actual work first, an oracle upper bound for comparison. |

**Fidelity** decides how much of a request's output budget to grant.

| Class | Responsibility |
| --- | --- |
| `FidelityPolicy` | Interface; returns a granted token budget and fidelity level. |
| `FullFidelity` | Grants the requested output budget. |
| `FidelityLadder` | Ladder of granted budget fractions. |
| `DeadlineLadderFidelity` | Reduces fidelity when the predicted completion threatens a deadline. |

## `power`

| Class | Responsibility |
| --- | --- |
| `GpuPowerModel` | A constant-power model (idle, and active or prefill and decode) integrated over simulated time. Extends the engine's `EnergyModelComputingNode`. |

## `metrics`

| Class | Responsibility |
| --- | --- |
| `LatencyStats` | Aggregates per-request latency into means and percentiles. |
| `RequestRecorder` | Writes `requests.csv`, `requests.jsonl`, `samples.csv` and the optional ledger rows. |
| `ResourceSample` | One device-state sample in the time series. |
| `SloChecks` | Evaluates the per-class service-level targets and the measured goodput. |
| `DemandLedger` | Records the per-request demand series reused by `portfolio-risk` and dumped when `metrics.dumpLedger=true`. |

## `agent`

| Class | Responsibility |
| --- | --- |
| `Workflow` | A DAG of agent workflow steps used by the agentic benchmark and tool-loop experiments. |
| `WorkflowStep` | One step in a workflow, with its tier, dependencies and payload. |
| `ToolService` | A simulated shared tool service with configurable concurrency and latency. |
| `AgentEntity` | An agent entity placed on a tier for workflow experiments. |
| `AgentState` | Lifecycle state of an agent entity. |
| `InfrastructureTier` | Gateway, edge or cloud tier placement label. |

## `experiment`

| Class | Responsibility |
| --- | --- |
| `Experiment` | Runs the repetitions, checks the accounting invariant, and collects the results. |
| `AgenticWorkflowBenchmark` | Runs reproducible workflow DAG, tier placement and tool-contention experiments. |
| `RunResult` | One repetition's aggregated metrics. |
| `Report` | Renders the console report from the finished run. |

## `tessera`

| Class | Responsibility |
| --- | --- |
| `TesseraScenario` | Parses a Tessera execution-graph scenario and its device and link profiles. |
| `TesseraGraph` | Builds the explicit operation graph for position-sharded, pipeline or hybrid layouts. |
| `TesseraEngine` | Schedules graph operations with dependency ordering, exclusive device occupancy and link FIFO ledgers. |
| `TesseraRunner` | Runs Tessera scenarios and writes raw CSV/JSONL artifacts and a SHA-256 manifest. |
| `TesseraVmaxProbe` | Probe used to check makespan behaviour against the in-flight chunk window. |

## The seams into the engine

InferDES extends PureEdgeSim types rather than reimplementing them: its serving entity is a
`SimEntity` subclass, `InferenceRequest` extends `AbstractQueueElement`, `LinkProfile` extends the
engine's bearer-capacity profile, `GpuPowerModel` extends `EnergyModelComputingNode`, and the agent
workflow entities build on PureEdgeSim's mobility, edge and orchestration abstractions. Keeping that
boundary sharp is what makes the tool auditable: the batch loop is one class, the models are pure
functions of their inputs, and the report is a pure function of the finished run. The inheritance
diagram is in [Architecture](architecture.md).
