/**
 *     InferDES: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of InferDES, licensed under the GNU General Public License v3
 *     or later. See the LICENSE file in the repository root.
 **/
package com.mechalikh.inferdes.tessera;

import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Locale;

import com.mechalikh.inferdes.config.Settings;

/**
 * Validated configuration of one Tessera execution-graph experiment.
 * <p>
 * Unlike the serving scenario, this scenario describes one model split across
 * several independent simulated devices. Every key is read here so that a
 * misspelled or unused key is reported instead of silently changing the model.
 */
public final class TesseraScenario {

	/** The three Tessera execution layouts. */
	public enum Layout { POSITION, PIPELINE, HYBRID }

	/** What a worker owns when the context is partitioned. */
	public enum PartitionMode { DISJOINT, OVERLAP, QUERY_REPLICATED }

	/** Dense full attention, or the documented dual-chunk style sensitivity profile. */
	public enum AttentionProfile { DENSE, DCA_STYLE }

	public final String name;
	public final Layout layout;
	public final int workers;
	public final int stages;
	public final int layers;
	public final int qHeads;
	public final int kvHeads;
	public final int headDim;
	public final int hidden;
	public final int intermediate;
	public final int vocab;
	public final int weightBytes;
	public final int kvBytes;
	/** Bytes per scalar on the serialized worker channel (may exceed resident KV dtype). */
	public final int wireBytes;
	public final int mergeBytes;
	public final int deviceCount;
	public final double deviceMemoryGiB;
	public final double deviceComputeTflops;
	public final double deviceMemBwGBs;
	public final double deviceOverheadMs;
	/** Relative compute rate of each stage device; 1 is the baseline profile. */
	public final double[] stageSpeeds;
	public final double linkBandwidthGbps;
	public final double linkLatencyMs;
	public final int promptTokens;
	public final int decodeTokens;
	public final int chunkTokens;
	public final int microbatch;
	public final double keptFraction;
	/** Fraction of context positions duplicated by the overlap mode, in percent. */
	public final double overlapPct;
	public final PartitionMode partitionMode;
	public final AttentionProfile attentionProfile;
	/** Documented dual-chunk-attention parameters, used only by DCA_STYLE. */
	public final int dcaChunkTokens;
	public final int dcaLocalTokens;
	public final String traceSource;
	public final long seed;
	public final int repetitions;
	public final double durationSeconds;
	public final Path outputDir;
	public final Settings settings;

	private TesseraScenario(Settings s) {
		this.name = s.text("experiment.name", "tessera");
		this.layout = Layout.valueOf(s.text("tessera.layout").toUpperCase(Locale.ROOT));
		this.workers = s.integer("tessera.workers", 1);
		this.stages = s.integer("tessera.stages", 1);
		this.layers = s.integer("tessera.layers");
		this.qHeads = s.integer("tessera.qHeads");
		this.kvHeads = s.integer("tessera.kvHeads");
		this.headDim = s.integer("tessera.headDim");
		this.hidden = s.integer("tessera.hidden");
		this.intermediate = s.integer("tessera.intermediate");
		this.vocab = s.integer("tessera.vocab");
		this.weightBytes = s.integer("tessera.weightBytes", 2);
		this.kvBytes = s.integer("tessera.kvBytes", 4);
		this.wireBytes = s.integer("tessera.wireBytes", this.kvBytes);
		this.mergeBytes = s.integer("tessera.mergeBytes", 8);
		this.deviceCount = s.integer("tessera.deviceCount", 1 + Math.max(workers, stages));
		this.deviceMemoryGiB = s.number("tessera.device.memoryGiB", 24.0);
		this.deviceComputeTflops = s.number("tessera.device.computeTflops", 10.0);
		this.deviceMemBwGBs = s.number("tessera.device.memBwGBs", 100.0);
		this.deviceOverheadMs = s.number("tessera.device.overheadMs", 0.05);
		String speeds = s.text("tessera.stage.speeds", "");
		if (speeds.isEmpty())
			this.stageSpeeds = new double[] { 1.0 };
		else {
			String[] parts = speeds.split(",");
			this.stageSpeeds = new double[parts.length];
			for (int i = 0; i < parts.length; i++)
				this.stageSpeeds[i] = Double.parseDouble(parts[i].trim());
		}
		this.linkBandwidthGbps = s.number("tessera.link.bandwidthGbps", 25.0);
		this.linkLatencyMs = s.number("tessera.link.latencyMs", 0.1);
		this.promptTokens = s.integer("tessera.promptTokens");
		this.decodeTokens = s.integer("tessera.decodeTokens", 1);
		this.chunkTokens = s.integer("tessera.chunkTokens", 512);
		this.microbatch = s.integer("tessera.microbatch", 1);
		this.keptFraction = s.number("tessera.keptFraction", 1.0);
		this.overlapPct = s.number("tessera.overlapPct", 0.0);
		this.partitionMode = PartitionMode.valueOf(
				s.text("tessera.partitionMode", "DISJOINT").toUpperCase(Locale.ROOT));
		this.attentionProfile = AttentionProfile.valueOf(
				s.text("tessera.attentionProfile", "DENSE").toUpperCase(Locale.ROOT).replace("-", "_"));
		this.dcaChunkTokens = s.integer("tessera.dcaChunkTokens", 262144);
		this.dcaLocalTokens = s.integer("tessera.dcaLocalTokens", 8192);
		this.traceSource = s.text("tessera.traceSource", "none");
		this.seed = (long) s.number("experiment.seed", 1L);
		this.repetitions = s.integer("experiment.repetitions", 1);
		this.durationSeconds = s.number("experiment.durationSeconds", 3600.0);
		String dir = s.text("experiment.outputDir", "output");
		this.outputDir = Paths.get(dir);
		this.settings = s;
		validate();
	}

	/** Builds and validates a scenario from settings. */
	public static TesseraScenario from(Settings settings) {
		if (settings == null)
			throw new IllegalArgumentException("A Tessera scenario needs settings");
		return new TesseraScenario(settings);
	}

	private void validate() {
		if (qHeads % kvHeads != 0)
			throw new IllegalArgumentException("tessera.qHeads must be divisible by tessera.kvHeads");
		if (layers < 1 || kvHeads < 1 || headDim < 1 || hidden < 1 || intermediate < 1)
			throw new IllegalArgumentException("model dimensions must be positive");
		if (workers < 1 || stages < 1 || deviceCount < 1)
			throw new IllegalArgumentException("worker, stage and device counts must be positive");
		if (promptTokens < 1 || decodeTokens < 1 || chunkTokens < 1 || microbatch < 1)
			throw new IllegalArgumentException("workload sizes must be positive");
		if (keptFraction <= 0.0 || keptFraction > 1.0)
			throw new IllegalArgumentException("tessera.keptFraction must be in (0, 1]");
		if (overlapPct < 0.0 || overlapPct > 50.0)
			throw new IllegalArgumentException("tessera.overlapPct must be in [0, 50]");
		if (partitionMode != PartitionMode.OVERLAP && overlapPct > 0.0)
			throw new IllegalArgumentException("overlapPct requires tessera.partitionMode=OVERLAP");
		if (dcaChunkTokens < 1 || dcaLocalTokens < 1)
			throw new IllegalArgumentException("dual-chunk parameters must be positive");
		if (deviceComputeTflops <= 0.0 || deviceMemBwGBs <= 0.0 || linkBandwidthGbps <= 0.0)
			throw new IllegalArgumentException("throughput and bandwidth must be positive");
		for (double speed : stageSpeeds)
			if (speed <= 0.0)
				throw new IllegalArgumentException("stage speeds must be positive");
		if (layout == Layout.HYBRID && workers < 1)
			throw new IllegalArgumentException("hybrid layout needs attention workers");
	}

	/** Number of layers in a contiguous stage range. */
	public int layersInStage(int stage) {
		int base = layers / stages, extra = layers % stages;
		return base + (stage < extra ? 1 : 0);
	}

	/** Bytes of one layer's weight tensors at the configured storage precision. */
	public double layerWeightBytes() {
		double perHead = (double) headDim * weightBytes;
		double attention = hidden * (qHeads * perHead + 2L * kvHeads * perHead + qHeads * perHead);
		double mlp = 3.0 * hidden * intermediate * weightBytes;
		return attention + mlp;
	}
}
