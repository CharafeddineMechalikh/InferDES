/**
 *     InferDES: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of InferDES, licensed under the GNU General Public License v3
 *     or later. See the LICENSE file in the repository root.
 **/
package com.mechalikh.inferdes.tessera;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.mechalikh.inferdes.config.Settings;
import com.mechalikh.pureedgesim.simulationengine.PureEdgeSim;

/**
 * Command line entry point for Tessera execution-graph experiments.
 * <p>
 * Each repetition is a fresh event engine with a fresh graph and fresh device
 * timelines. Raw per-operation rows and per-request rows are written before any
 * aggregate is computed, so a figure can always be regenerated from the raw
 * artifact rather than from a hand-edited summary.
 */
public final class TesseraRunner {

	/** CLI usage. */
	public static final String USAGE = "usage: TesseraRunner <scenario.properties> "
			+ "[-r repetitions] [-s seed] [-o outputDir] [-D key=value ...]";

	private TesseraRunner() {
	}

	/** Runs the experiments described by the scenario file. */
	public static void main(String[] args) throws Exception {
		if (args.length < 1 || args[0].startsWith("-")) {
			System.err.println(USAGE);
			System.exit(2);
		}
		Path scenarioPath = Path.of(args[0]);
		List<String> overrides = new ArrayList<>();
		Path outputOverride = null;
		for (int i = 1; i < args.length; i++) {
			String arg = args[i];
			if ("-r".equals(arg) || "-s".equals(arg) || "-o".equals(arg) || "-D".equals(arg)) {
				if (i + 1 >= args.length) {
					System.err.println(USAGE);
					System.exit(2);
				}
				String value = args[++i];
				if ("-r".equals(arg)) overrides.add("experiment.repetitions=" + value);
				else if ("-s".equals(arg)) overrides.add("experiment.seed=" + value);
				else if ("-o".equals(arg)) outputOverride = Path.of(value);
				else overrides.add(value);
			} else {
				System.err.println(USAGE);
				System.exit(2);
			}
		}
		Settings settings = Settings.fromFile(scenarioPath, scenarioPath.toString(), overrides);
		TesseraScenario scenario = TesseraScenario.from(settings);
		Path output = outputOverride == null ? scenario.outputDir : outputOverride;
		run(scenario, output, scenarioPath);
	}

	/** Runs all repetitions and writes the raw artifacts. */
	public static void run(TesseraScenario scenario, Path output, Path scenarioPath) throws IOException {
		Files.createDirectories(output.resolve(scenario.name));
		Path dir = output.resolve(scenario.name);
		StringBuilder requests = new StringBuilder(
				"experiment,seed,repetition,layout,workers,stages,prompt_tokens,decode_tokens,"
				+ "kept_fraction,partition_mode,attention_profile,overlap_pct,unique_positions,"
				+ "duplicated_positions,physical_positions,kv_per_worker_bytes,wire_bytes,"
				+ "messages,ownership,strategy,"
				+ "outcome,arrival_s,completion_s,e2e_s,operations,"
				+ "peak_kv_bytes,total_kv_bytes,total_net_bytes,total_flops,memory_failure\n");
		StringBuilder operations = new StringBuilder(
				"experiment,seed,repetition,op_id,kind,device,start_s,finish_s,seconds,"
				+ "flops,mem_bytes,net_bytes\n");

		String ownership = "unknown";
		for (int repetition = 1; repetition <= scenario.repetitions; repetition++) {
			long seed = scenario.seed + repetition - 1;
			PureEdgeSim simulation = new PureEdgeSim();
			TesseraGraph graph = TesseraGraph.build(scenario);
			ownership = graph.ownershipDescription;
			TesseraEngine engine = new TesseraEngine(simulation, scenario, graph, repetition, 0.0);
			simulation.addEntity(engine);
			engine.release();
			simulation.start();
			if (!engine.isFinished())
				throw new IllegalStateException("Repetition " + repetition + " did not finish: "
						+ engine.finishedOps() + " of " + graph.ops.size());
			double e2e = engine.completion - engine.arrival;
			requests.append(scenario.name).append(',').append(seed).append(',').append(repetition)
					.append(',').append(scenario.layout).append(',').append(scenario.workers)
					.append(',').append(scenario.stages).append(',').append(scenario.promptTokens)
					.append(',').append(scenario.decodeTokens).append(',').append(scenario.keptFraction)
					.append(',').append(scenario.partitionMode).append(',').append(scenario.attentionProfile)
					.append(',').append(scenario.overlapPct).append(',').append(graph.uniquePositions)
					.append(',').append(graph.duplicatedPositions).append(',')
					.append(graph.physicalPositions).append(',')
					.append(graph.kvPerWorkerBytes).append(',').append(scenario.wireBytes)
					.append(',').append(graph.messages)
					.append(',').append(graph.ownershipDescription.replace(",", ";"))
					.append(',').append(graph.ownershipStrategy.replace(",", ";"))
					.append(',').append(engine.outcome).append(',').append(engine.arrival)
					.append(',').append(engine.completion).append(',').append(e2e)
					.append(',').append(engine.records.size()).append(',').append(graph.peakKvBytes)
					.append(',').append(graph.totalKvBytes).append(',').append(graph.totalNetBytes)
					.append(',').append(graph.totalFlops).append(',')
					.append(engine.memoryFailure.replace(",", " ")).append('\n');
			for (TesseraEngine.Record record : engine.records)
				operations.append(scenario.name).append(',').append(seed).append(',')
						.append(repetition).append(',').append(record.id).append(',')
						.append(record.kind).append(',').append(record.device).append(',')
						.append(record.start).append(',').append(record.finish).append(',')
						.append(record.seconds).append(',').append(record.flops).append(',')
						.append(record.memBytes).append(',').append(record.netBytes).append('\n');
		}
		Files.writeString(dir.resolve("requests.csv"), requests.toString(), StandardCharsets.UTF_8);
		Files.writeString(dir.resolve("operations.csv"), operations.toString(), StandardCharsets.UTF_8);

		Map<String, Object> metadata = new LinkedHashMap<>();
		metadata.put("simulator", "InferDES Tessera execution-graph extension");
		metadata.put("scenario", scenarioPath == null ? "in memory" : scenarioPath.toString());
		metadata.put("scenario_sha256", scenarioPath == null ? null : sha256(scenarioPath));
		metadata.put("model", scenario.layers + " layers, " + scenario.qHeads + " query heads, "
				+ scenario.kvHeads + " KV heads, head_dim " + scenario.headDim);
		metadata.put("layout", scenario.layout.name());
		metadata.put("device_profile", "memoryGiB=" + scenario.deviceMemoryGiB
				+ ", computeTflops=" + scenario.deviceComputeTflops
				+ ", memBwGBs=" + scenario.deviceMemBwGBs);
		metadata.put("network_profile", "bandwidthGbps=" + scenario.linkBandwidthGbps
				+ ", latencyMs=" + scenario.linkLatencyMs);
		metadata.put("pruning", "keptFraction=" + scenario.keptFraction
				+ ", source=" + scenario.traceSource);
		metadata.put("partition", scenario.partitionMode.name() + ", overlapPct="
				+ scenario.overlapPct + ", " + ownership);
		metadata.put("attention_profile", scenario.attentionProfile.name()
				+ (scenario.attentionProfile == TesseraScenario.AttentionProfile.DCA_STYLE
				? " (local 8192 plus one assumed landmark per 262144-token chunk)" : ""));
		metadata.put("dtype", "weights " + scenario.weightBytes + "B, resident KV "
				+ scenario.kvBytes + "B, serialized tensors " + scenario.wireBytes
				+ "B, merge statistics " + scenario.mergeBytes + "B");
		metadata.put("model_profile", scenario.layers + "L-" + scenario.qHeads + "Q-"
				+ scenario.kvHeads + "KV, hidden " + scenario.hidden + ", intermediate "
				+ scenario.intermediate + ", head_dim " + scenario.headDim
				+ ", vocab " + scenario.vocab);
		metadata.put("repetitions", scenario.repetitions);
		metadata.put("seed", scenario.seed);
		Files.writeString(dir.resolve("metadata.json"), toJson(metadata), StandardCharsets.UTF_8);

		Map<String, Object> manifest = new LinkedHashMap<>();
		for (String name : new String[] { "requests.csv", "operations.csv", "metadata.json" })
			manifest.put(name, sha256(dir.resolve(name)));
		Files.writeString(dir.resolve("manifest.json"), toJson(manifest), StandardCharsets.UTF_8);
		System.out.println("Tessera simulation: " + scenario.name + " -> " + dir);
	}

	/** Minimal JSON writer for flat string/value maps. */
	private static String toJson(Map<String, Object> values) {
		StringBuilder out = new StringBuilder("{\n");
		int index = 0;
		for (Map.Entry<String, Object> entry : values.entrySet()) {
			out.append("  \"").append(entry.getKey()).append("\": ");
			Object value = entry.getValue();
			if (value == null)
				out.append("null");
			else if (value instanceof Number)
				out.append(value);
			else
				out.append('"').append(value.toString().replace("\\", "\\\\")
						.replace("\"", "\\\"")).append('"');
			out.append(++index < values.size() ? ",\n" : "\n");
		}
		return out.append("}\n").toString();
	}

	/** SHA-256 of a file. */
	private static String sha256(Path path) {
		try {
			MessageDigest digest = MessageDigest.getInstance("SHA-256");
			StringBuilder hex = new StringBuilder();
			for (byte b : digest.digest(Files.readAllBytes(path)))
				hex.append(String.format("%02x", b));
			return hex.toString();
		} catch (NoSuchAlgorithmException | IOException e) {
			throw new IllegalStateException(e);
		}
	}
}
