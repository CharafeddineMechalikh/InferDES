/**
 *     InferDES: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of InferDES, licensed under the GNU General Public License v3
 *     or later. See the LICENSE file in the repository root.
 **/
package com.mechalikh.inferdes.tessera;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;

import com.mechalikh.inferdes.config.Settings;
import com.mechalikh.pureedgesim.simulationengine.PureEdgeSim;

/** Dependency, exclusivity and determinism checks for the Tessera execution graph. */
class TesseraEngineTest {

	static Map<String, String> settings(String layout, double memoryGiB) {
		Map<String, String> values = new LinkedHashMap<>();
		values.put("experiment.name", "test");
		values.put("tessera.layout", layout);
		values.put("tessera.workers", "2");
		values.put("tessera.stages", "2");
		values.put("tessera.layers", "8");
		values.put("tessera.qHeads", "8");
		values.put("tessera.kvHeads", "2");
		values.put("tessera.headDim", "64");
		values.put("tessera.hidden", "512");
		values.put("tessera.intermediate", "1024");
		values.put("tessera.vocab", "4096");
		values.put("tessera.device.memoryGiB", Double.toString(memoryGiB));
		values.put("tessera.promptTokens", "32");
		values.put("tessera.decodeTokens", "2");
		values.put("tessera.chunkTokens", "16");
		values.put("tessera.microbatch", "2");
		return values;
	}

	static TesseraEngine run(String layout, double memoryGiB) {
		TesseraScenario scenario = TesseraScenario.from(Settings.of(settings(layout, memoryGiB)));
		TesseraGraph graph = TesseraGraph.build(scenario);
		PureEdgeSim simulation = new PureEdgeSim();
		TesseraEngine engine = new TesseraEngine(simulation, scenario, graph, 1, 0.0);
		simulation.addEntity(engine);
		engine.release();
		simulation.start();
		assertTrue(engine.isFinished(), "engine must reach a terminal state");
		return engine;
	}

	@Test
	void everyOperationRespectsItsDependencies() {
		for (String layout : new String[] { "position", "pipeline", "hybrid" }) {
			TesseraEngine engine = run(layout, 24.0);
			assertEquals(TesseraEngine.Outcome.COMPLETED, engine.outcome, layout);
			TesseraGraph graph = engine.graph;
			assertEquals(graph.ops.size(), engine.records.size(), layout);
			for (TesseraGraph.Op op : graph.ops) {
				TesseraEngine.Record record = engine.record(op.id);
				for (int dependency : op.deps) {
					TesseraEngine.Record predecessor = engine.record(dependency);
					assertTrue(record.start >= predecessor.finish - 1e-9,
							layout + ": op " + op.id + " started before dependency " + dependency);
				}
			}
		}
	}

	@Test
	void noDeviceOrLinkRunsTwoOperationsAtOnce() {
		TesseraEngine engine = run("hybrid", 24.0);
		Map<String, List<TesseraEngine.Record>> byDevice = new LinkedHashMap<>();
		Map<String, List<TesseraEngine.Record>> byLink = new LinkedHashMap<>();
		for (TesseraEngine.Record record : engine.records) {
			TesseraGraph.Op op = engine.graph.ops.get(record.id);
			if (op.link == null)
				byDevice.computeIfAbsent(op.device, key -> new ArrayList<>()).add(record);
			else
				byLink.computeIfAbsent(op.link, key -> new ArrayList<>()).add(record);
		}
		for (List<TesseraEngine.Record> rows : byDevice.values())
			assertExclusive(rows);
		for (List<TesseraEngine.Record> rows : byLink.values())
			assertExclusive(rows);
	}

	private void assertExclusive(List<TesseraEngine.Record> rows) {
		rows.sort(Comparator.comparingDouble(r -> r.start));
		for (int i = 1; i < rows.size(); i++)
			assertTrue(rows.get(i).start >= rows.get(i - 1).finish - 1e-9,
					"overlapping use of one exclusive resource");
	}

	@Test
	void fixedInputsAreDeterministic() {
		TesseraEngine first = run("hybrid", 24.0);
		TesseraEngine second = run("hybrid", 24.0);
		assertEquals(first.records.size(), second.records.size());
		for (int i = 0; i < first.records.size(); i++) {
			assertEquals(first.records.get(i).id, second.records.get(i).id);
			assertEquals(first.records.get(i).start, second.records.get(i).start, 1e-12);
			assertEquals(first.records.get(i).finish, second.records.get(i).finish, 1e-12);
		}
	}

	@Test
	void memoryCapacityIsEnforced() {
		TesseraEngine engine = run("hybrid", 0.0001);
		assertEquals(TesseraEngine.Outcome.INSUFFICIENT_MEMORY, engine.outcome);
		assertTrue(engine.records.isEmpty());
		assertFalse(engine.memoryFailure.isEmpty());
	}

	@Test
	void graphByteCountsComeFromGeometry() {
		TesseraScenario scenario = TesseraScenario.from(Settings.of(settings("hybrid", 24.0)));
		TesseraGraph graph = TesseraGraph.build(scenario);
		// One decode step plus two prefill chunks: at least one K/V upload per stage per worker.
		long uploads = graph.ops.stream()
				.filter(op -> op.kind == TesseraGraph.Kind.KV_UPLOAD).count();
		assertTrue(uploads > 0);
		assertTrue(graph.totalNetBytes > 0.0);
		assertTrue(graph.totalFlops > 0.0);
		double expectedKv = (scenario.promptTokens + scenario.decodeTokens) * 2.0
				* scenario.layers * scenario.kvHeads * scenario.headDim * scenario.kvBytes;
		assertEquals(expectedKv, graph.totalKvBytes, 1e-9);
	}
}
