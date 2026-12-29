package com.mechalikh.inferdes.tessera;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Map;

import org.junit.jupiter.api.Test;

import com.mechalikh.inferdes.config.Settings;

/** Correctness gate for the partition modes used by the long-context study. */
class TesseraPartitionTest {

	private static Map<String, String> base(String mode, double overlap) {
		return Map.ofEntries(
				Map.entry("experiment.name", "partition-test"),
				Map.entry("tessera.layout", "POSITION"),
				Map.entry("tessera.workers", "8"),
				Map.entry("tessera.stages", "4"),
				Map.entry("tessera.layers", "28"),
				Map.entry("tessera.qHeads", "28"),
				Map.entry("tessera.kvHeads", "4"),
				Map.entry("tessera.headDim", "128"),
				Map.entry("tessera.hidden", "3584"),
				Map.entry("tessera.intermediate", "18944"),
				Map.entry("tessera.vocab", "152064"),
				Map.entry("tessera.promptTokens", "1000"),
				Map.entry("tessera.decodeTokens", "1"),
				Map.entry("tessera.partitionMode", mode),
				Map.entry("tessera.overlapPct", Double.toString(overlap)));
	}

	@Test
	void disjointOwnershipDoesNotDuplicatePositions() {
		TesseraGraph graph = TesseraGraph.build(TesseraScenario.from(Settings.of(base("DISJOINT", 0))));
		assertEquals(1001, graph.uniquePositions);
		assertEquals(0, graph.duplicatedPositions);
		assertTrue(graph.kvPerWorkerBytes > 0);
	}

	@Test
	void overlapChargesDuplicatedKvButKeepsPositionsUnique() {
		TesseraGraph graph = TesseraGraph.build(TesseraScenario.from(Settings.of(base("OVERLAP", 50))));
		assertEquals(1001, graph.uniquePositions);
		assertEquals(501, graph.duplicatedPositions);
		double disjoint = TesseraGraph.build(
				TesseraScenario.from(Settings.of(base("DISJOINT", 0)))).kvPerWorkerBytes;
		assertEquals(disjoint * 1.5, graph.kvPerWorkerBytes, 1.0);
	}

	@Test
	void queryReplicationStoresFullKvOnEveryWorker() {
		TesseraGraph graph = TesseraGraph.build(
				TesseraScenario.from(Settings.of(base("QUERY_REPLICATED", 0))));
		assertEquals(1001, graph.uniquePositions);
		assertEquals(7 * 1001, graph.duplicatedPositions);
		double disjoint = TesseraGraph.build(
				TesseraScenario.from(Settings.of(base("DISJOINT", 0)))).kvPerWorkerBytes;
		assertEquals(disjoint * 8.0, graph.kvPerWorkerBytes, 1.0);
	}
}
