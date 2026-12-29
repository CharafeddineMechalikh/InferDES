/**
 *     InferDES: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of InferDES, licensed under the GNU General Public License v3
 *     or later. See the LICENSE file in the repository root.
 **/
package com.mechalikh.inferdes.tessera;

import java.util.ArrayList;
import java.util.List;

import com.mechalikh.inferdes.tessera.TesseraScenario.Layout;

/**
 * One request's Tessera execution graph: a DAG of device and link operations.
 * <p>
 * The graph is built from the model geometry in the scenario, not from an
 * arbitrary per-layout delay. Every operation carries the work it performs
 * (FLOPs), the bytes it reads or writes in device memory, and, for a transfer,
 * the bytes it puts on a link. Dependencies encode both dataflow and the stage
 * order that the real Tessera scheduler enforces.
 */
public final class TesseraGraph {

	/** Kinds of operation in the graph. */
	public enum Kind { EMBED, PROJECT, KV_UPLOAD, BROADCAST, ATTEND, REDUCE, FINISH, ACTIVATION, FINAL }

	/** One operation. */
	public static final class Op {
		public final int id;
		public final Kind kind;
		public final String device;
		public final String link;
		public final double flops;
		public final double memBytes;
		public final double netBytes;
		public final int step;
		public final int stage;
		public final int[] deps;

		Op(int id, Kind kind, String device, String link, double flops, double memBytes,
				double netBytes, int step, int stage, int[] deps) {
			this.id = id;
			this.kind = kind;
			this.device = device;
			this.link = link;
			this.flops = flops;
			this.memBytes = memBytes;
			this.netBytes = netBytes;
			this.step = step;
			this.stage = stage;
			this.deps = deps;
		}
	}

	/** The operations and the peak per-device KV allocation they imply. */
	public final List<Op> ops;
	public final double peakKvBytes;
	public final double totalKvBytes;
	public final double totalNetBytes;
	public final double totalFlops;
	/** KV bytes resident on one attention worker (or one stage, layout dependent). */
	public final double kvPerWorkerBytes;
	public final long uniquePositions;
	public final long duplicatedPositions;
	public final long physicalPositions;
	public final long messages;
	public final String ownershipDescription;
	public final String ownershipStrategy;

	private TesseraGraph(List<Op> ops, double peakKvBytes, double totalKvBytes,
			double totalNetBytes, double totalFlops, double kvPerWorkerBytes,
			long uniquePositions, long duplicatedPositions, long messages,
			String ownershipDescription, String ownershipStrategy) {
		this.ops = ops;
		this.peakKvBytes = peakKvBytes;
		this.totalKvBytes = totalKvBytes;
		this.totalNetBytes = totalNetBytes;
		this.totalFlops = totalFlops;
		this.kvPerWorkerBytes = kvPerWorkerBytes;
		this.uniquePositions = uniquePositions;
		this.duplicatedPositions = duplicatedPositions;
		this.physicalPositions = uniquePositions + duplicatedPositions;
		this.messages = messages;
		this.ownershipDescription = ownershipDescription;
		this.ownershipStrategy = ownershipStrategy;
	}

	private static int[] dedupe(int... ids) {
		List<Integer> out = new ArrayList<>();
		for (int id : ids)
			if (id >= 0 && !out.contains(id))
				out.add(id);
		int[] result = new int[out.size()];
		for (int i = 0; i < result.length; i++)
			result[i] = out.get(i);
		return result;
	}

	/** Builds the graph for one request under the configured layout. */
	/**
	 * Exact causal query-key pair count for a chunk of {@code positions} queries
	 * seeing {@code visible} keys. Triangular, not full-square: query i sees
	 * (visible - positions + i) keys. For a decode step positions=1 this reduces
	 * to {@code visible}.
	 */
	static double causalPairs(int positions, double visible) {
		if (positions <= 0) return 0.0;
		return (double) positions * visible - (double) positions * (positions - 1) / 2.0;
	}

	/** QKV and output projections only; the MLP is charged once by {@link #mlpFlops}. */
	static double projectionFlops(int positions, int layers, TesseraScenario c) {
		return (double) positions * layers * 2.0 * c.hidden
				* (c.qHeads + 2L * c.kvHeads + c.qHeads) * c.headDim;
	}

	/** The three GEMMs of one layer's feed-forward network, charged exactly once. */
	static double mlpFlops(int positions, int layers, TesseraScenario c) {
		return (double) positions * layers * 2.0 * c.hidden * c.intermediate * 3.0;
	}

	/**
	 * QK plus probability-value multiply-adds. Each pair costs 2 FLOPs for the
	 * query-key dot product and 2 for the value aggregation. {@code shardFraction}
	 * is the fraction of the key positions owned by the computing device: 1/W for
	 * KV-partitioned attention, 1 for a device holding the full KV cache.
	 */
	static double attentionFlops(int positions, double visible, int layers,
			TesseraScenario c, double shardFraction) {
		return 4.0 * causalPairs(positions, visible) * c.qHeads * c.headDim
				* layers * c.keptFraction * shardFraction;
	}

	public static TesseraGraph build(TesseraScenario c) {
		List<Op> ops = new ArrayList<>();
		int next = 0;
		double totalNet = 0.0;
		double totalFlops = 0.0;

		int steps = (c.promptTokens + c.chunkTokens - 1) / c.chunkTokens + c.decodeTokens;
		int previousFinal = -1;
		int[] previousStageFinish = new int[c.stages];
		int[] previousStageSameStep = new int[c.stages];
		java.util.Arrays.fill(previousStageFinish, -1);

		double kvPerToken = 2.0 * c.layers * c.kvHeads * c.headDim * c.kvBytes;
		long unique = (long) c.promptTokens + c.decodeTokens;
		long duplicated = 0L;
		double replication;
		String ownership;
		if (c.partitionMode == TesseraScenario.PartitionMode.QUERY_REPLICATED) {
			replication = 1.0;
			duplicated = (long) (c.workers - 1) * unique;
			ownership = "query-partitioned, full KV replicated on every worker";
		} else if (c.partitionMode == TesseraScenario.PartitionMode.OVERLAP) {
			replication = (1.0 + c.overlapPct / 100.0) / c.workers;
			duplicated = Math.round(unique * c.overlapPct / 100.0);
			ownership = "strided KV ownership plus " + c.overlapPct + "% duplicated positions";
		} else {
			replication = 1.0 / c.workers;
			ownership = "disjoint strided KV ownership, p % K == worker";
		}
		String strategy;
		if (c.partitionMode == TesseraScenario.PartitionMode.QUERY_REPLICATED)
			strategy = "full KV replicated, query-head groups partitioned";
		else if (c.workers <= c.kvHeads)
			strategy = "KV-head group partitioning (" + c.workers + " of " + c.kvHeads + " groups)";
		else
			strategy = "sequence/context partitioning; KV-head groups replicated within workers";
		double kvPerTokenWorker = kvPerToken * replication;
		double weightBytes = c.layerWeightBytes();

		for (int step = 0; step < steps; step++) {
			boolean prefill = step < (c.promptTokens + c.chunkTokens - 1) / c.chunkTokens;
			int positions = prefill ? Math.min(c.chunkTokens, c.promptTokens - step * c.chunkTokens) : 1;
			int visible = prefill ? Math.min(c.promptTokens, (step + 1) * c.chunkTokens)
					: c.promptTokens + step - ((c.promptTokens + c.chunkTokens - 1) / c.chunkTokens) + 1;
			// DCA_STYLE is a sensitivity profile, not a faithful model runtime: the
			// documented local window is 8192 keys and one landmark per 262144-token
			// chunk is an explicit simulator assumption.
			double visibleForAttention = visible;
			if (c.attentionProfile == TesseraScenario.AttentionProfile.DCA_STYLE)
				visibleForAttention = Math.min(visible,
						c.dcaLocalTokens + Math.ceil(visible / (double) c.dcaChunkTokens));
			java.util.Arrays.fill(previousStageSameStep, -1);

			// Embedding and the first projection root the step on the previous token.
			// Prefill chunks are independent positions: only decode steps depend on
			// the token produced by the previous step.
			int embed = next++;
			ops.add(new Op(embed, Kind.EMBED, "decoder", null, 0.0,
					c.hidden * c.kvBytes, 0.0, step, -1,
					prefill ? new int[0] : dedupe(previousFinal)));
			totalFlops += 0.0;

			if (c.layout == Layout.POSITION) {
				double projectFlops = projectionFlops(positions, c.layers, c);
				double finishFlops = mlpFlops(positions, c.layers, c);
				int project = next++;
				ops.add(new Op(project, Kind.PROJECT, "decoder", null, projectFlops,
						c.layers * weightBytes, 0.0, step, -1, dedupe(embed)));
				totalFlops += projectFlops;
				int[] ready = new int[c.workers];
				for (int w = 0; w < c.workers; w++) {
					double kvBytes = positions * kvPerTokenWorker;
					// Resident cache uses kvBytes; the serialized channel uses wireBytes.
					double uploadBytes = kvBytes * (double) c.wireBytes / c.kvBytes;
					int upload = next++;
					ops.add(new Op(upload, Kind.KV_UPLOAD, "decoder", "link", 0.0, 0.0,
							uploadBytes, step, -1, dedupe(project)));
					totalNet += uploadBytes;
					double queryBytes = positions * c.qHeads * c.headDim * c.wireBytes;
					int broadcast = next++;
					ops.add(new Op(broadcast, Kind.BROADCAST, "decoder", "link", 0.0, 0.0,
							queryBytes, step, -1, dedupe(project)));
					totalNet += queryBytes;
					double attendFlops = attentionFlops(positions, visibleForAttention, c.layers,
							c, replication);
					int attend = next++;
					ops.add(new Op(attend, Kind.ATTEND, "worker-" + w, null, attendFlops,
							visibleForAttention * kvPerTokenWorker, 0.0, step, -1, dedupe(upload, broadcast)));
					totalFlops += attendFlops;
					double replyBytes = positions * (2L * c.qHeads * c.mergeBytes
							+ (long) c.qHeads * c.headDim * c.mergeBytes);
					int reduce = next++;
					ops.add(new Op(reduce, Kind.REDUCE, "decoder", "link", 0.0, 0.0,
							replyBytes, step, -1, dedupe(attend)));
					totalNet += replyBytes;
					ready[w] = reduce;
				}
				int finish = next++;
				ops.add(new Op(finish, Kind.FINISH, "decoder", null, finishFlops,
						c.layers * weightBytes, 0.0, step, -1, dedupe(ready)));
				totalFlops += finishFlops;
				int finalOp = next++;
				ops.add(new Op(finalOp, Kind.FINAL, "decoder", null,
						2.0 * c.hidden * c.vocab * c.weightBytes, 0.0, 0.0, step, -1,
						dedupe(finish)));
				totalFlops += 2.0 * c.hidden * c.vocab * c.weightBytes;
				previousFinal = finalOp;
			} else {
				int upstream = embed;
				for (int s = 0; s < c.stages; s++) {
					int layerCount = c.layersInStage(s);
					double projectFlops = projectionFlops(positions, layerCount, c);
					double finishFlops = mlpFlops(positions, layerCount, c);
					double kvPerTokenStage = 2.0 * layerCount * c.kvHeads * c.headDim * c.kvBytes;
					int[] stageDeps = dedupe(upstream, previousStageSameStep[s]);
					int project = next++;
					ops.add(new Op(project, Kind.PROJECT, "stage-" + s, null, projectFlops,
							layerCount * weightBytes, 0.0, step, s, stageDeps));
					totalFlops += projectFlops;

					int[] attentionSources;
					if (c.layout == Layout.HYBRID) {
						attentionSources = new int[c.workers];
						for (int w = 0; w < c.workers; w++) {
							double stageKv = layerCount * kvPerToken / c.workers;
							double stageWireKv = positions * stageKv
									* (double) c.wireBytes / c.kvBytes;
							int upload = next++;
							ops.add(new Op(upload, Kind.KV_UPLOAD, "stage-" + s, "link", 0.0, 0.0,
									stageWireKv, step, s, dedupe(project)));
							totalNet += stageWireKv;
							double queryBytes = positions * c.qHeads * c.headDim * c.wireBytes;
							int broadcast = next++;
							ops.add(new Op(broadcast, Kind.BROADCAST, "stage-" + s, "link", 0.0, 0.0,
									queryBytes, step, s, dedupe(project)));
							totalNet += queryBytes;
							double attendFlops = attentionFlops(positions, visibleForAttention,
									layerCount, c, replication);
							int attend = next++;
							ops.add(new Op(attend, Kind.ATTEND, "worker-" + w, null, attendFlops,
									visibleForAttention * stageKv, 0.0, step, s, dedupe(upload, broadcast)));
							totalFlops += attendFlops;
							double replyBytes = positions * (2L * c.qHeads * c.mergeBytes
									+ (long) c.qHeads * c.headDim * c.mergeBytes);
							int reduce = next++;
							ops.add(new Op(reduce, Kind.REDUCE, "stage-" + s, "link", 0.0, 0.0,
									replyBytes, step, s, dedupe(attend)));
							totalNet += replyBytes;
							attentionSources[w] = reduce;
						}
					} else {
						double attendFlops = attentionFlops(positions, visibleForAttention,
								layerCount, c, 1.0);
						int attend = next++;
						ops.add(new Op(attend, Kind.ATTEND, "stage-" + s, null, attendFlops,
								visibleForAttention * kvPerTokenStage, 0.0, step, s, dedupe(project)));
						totalFlops += attendFlops;
						attentionSources = new int[] { attend };
					}

					int finish = next++;
					ops.add(new Op(finish, Kind.FINISH, "stage-" + s, null, finishFlops,
							layerCount * weightBytes, 0.0, step, s, dedupe(attentionSources)));
					totalFlops += finishFlops;
					previousStageSameStep[s] = finish;
					previousStageFinish[s] = finish;

					if (s + 1 < c.stages) {
						double activationBytes = positions * c.hidden * c.kvBytes;
						int transfer = next++;
						ops.add(new Op(transfer, Kind.ACTIVATION, "stage-" + s, "link", 0.0, 0.0,
								activationBytes, step, s, dedupe(finish)));
						totalNet += activationBytes;
						upstream = transfer;
					} else {
						double activationBytes = positions * c.hidden * c.kvBytes;
						int transfer = next++;
						ops.add(new Op(transfer, Kind.ACTIVATION, "stage-" + s, "link", 0.0, 0.0,
								activationBytes, step, s, dedupe(finish)));
						totalNet += activationBytes;
						upstream = transfer;
					}
				}
				int finalOp = next++;
				ops.add(new Op(finalOp, Kind.FINAL, "decoder", null,
						2.0 * c.hidden * c.vocab * c.weightBytes, 0.0, 0.0, step, -1,
						dedupe(upstream)));
				totalFlops += 2.0 * c.hidden * c.vocab * c.weightBytes;
				previousFinal = finalOp;
			}
		}

		double peakKv;
		if (c.layout == Layout.POSITION)
			peakKv = unique * kvPerTokenWorker;
		else if (c.layout == Layout.PIPELINE) {
			int maxStageLayers = 0;
			for (int s = 0; s < c.stages; s++)
				maxStageLayers = Math.max(maxStageLayers, c.layersInStage(s));
			peakKv = (c.promptTokens + c.decodeTokens) * 2.0 * maxStageLayers
					* c.kvHeads * c.headDim * c.kvBytes;
		} else
			peakKv = unique * kvPerTokenWorker;
		double totalKv = unique * kvPerToken;
		long messages = ops.stream().filter(op -> op.link != null).count();
		return new TesseraGraph(ops, peakKv, totalKv, totalNet, totalFlops,
				kvPerTokenWorker, unique, duplicated, messages, ownership, strategy);
	}
}
