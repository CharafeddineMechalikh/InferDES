package com.mechalikh.inferdes.tessera;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Map;

import org.junit.jupiter.api.Test;

import com.mechalikh.inferdes.config.Settings;

/** Hand-verifiable FLOP references for the corrected Tessera cost model. */
class TesseraFlopTest {

	private static Map<String, String> base(String layout, int workers) {
		return Map.ofEntries(
				Map.entry("experiment.name", "flop-test"),
				Map.entry("tessera.layout", layout),
				Map.entry("tessera.workers", Integer.toString(workers)),
				Map.entry("tessera.stages", "1"),
				Map.entry("tessera.layers", "1"),
				Map.entry("tessera.qHeads", "2"),
				Map.entry("tessera.kvHeads", "1"),
				Map.entry("tessera.headDim", "3"),
				Map.entry("tessera.hidden", "4"),
				Map.entry("tessera.intermediate", "6"),
				Map.entry("tessera.vocab", "10"),
				Map.entry("tessera.promptTokens", "1"),
				Map.entry("tessera.decodeTokens", "1"),
				Map.entry("tessera.chunkTokens", "1"),
				Map.entry("tessera.partitionMode", "DISJOINT"));
	}

	private static TesseraScenario scenario(String layout, int workers) {
		return TesseraScenario.from(Settings.of(base(layout, workers)));
	}

	@Test
	void causalPairsAreTriangularNotFullSquare() {
		assertEquals(1.0, TesseraGraph.causalPairs(1, 1), 1e-9);
		assertEquals(10.0, TesseraGraph.causalPairs(4, 4), 1e-9); // 1+2+3+4
		assertEquals(1001.0, TesseraGraph.causalPairs(1, 1001), 1e-9); // decode
		// Eight 512-token chunks of a 4096-token prefix sum to the exact triangular total.
		double sum = 0;
		for (int chunk = 1; chunk <= 8; chunk++) {
			sum += TesseraGraph.causalPairs(512, chunk * 512L);
		}
		assertEquals(4096L * 4097L / 2, (long) sum);
	}

	@Test
	void projectionAndMlpAreChargedSeparately() {
		TesseraScenario c = scenario("PIPELINE", 1);
		assertEquals(144.0, TesseraGraph.projectionFlops(1, 1, c), 1e-9);
		// 2*hidden*intermediate*3 = 2*4*6*3 = 144
		assertEquals(144.0, TesseraGraph.mlpFlops(1, 1, c), 1e-9);
	}

	@Test
	void attentionScalesWithOwnedKeyShare() {
		TesseraScenario c = scenario("POSITION", 2);
		assertEquals(120.0, TesseraGraph.attentionFlops(1, 5, 1, c, 1.0), 1e-9);
		assertEquals(60.0, TesseraGraph.attentionFlops(1, 5, 1, c, 0.5), 1e-9);
	}

	@Test
	void graphDoesNotDoubleCountMlpOrFullAttentionPerWorker() {
		TesseraScenario sc = scenario("POSITION", 2);
		assertEquals(2, sc.workers);
		assertEquals(TesseraScenario.PartitionMode.DISJOINT, sc.partitionMode);
		TesseraGraph g = TesseraGraph.build(sc);
		double project = 0, finish = 0, attend = 0;
		for (TesseraGraph.Op op : g.ops) {
			switch (op.kind) {
				case PROJECT: project += op.flops; break;
				case FINISH: finish += op.flops; break;
				case ATTEND: attend += op.flops; break;
				default: break;
			}
		}
		// Two steps: prefill positions=1 visible=1; decode positions=1 visible=2.
		assertEquals(288.0, project, 1e-6);  // 2 * 144
		assertEquals(288.0, finish, 1e-6);   // 2 * 144, MLP charged once
		// Two workers each get half the keys; summed over workers the aggregate is one dense pass.
		assertEquals(72.0, attend, 1e-6);
		assertEquals(project + finish + attend + 320.0, g.totalFlops, 1e-6);
	}

	@Test
	void doublingKvWorkersHalvesAttentionButNotProjection() {
		TesseraGraph g1 = TesseraGraph.build(scenario("POSITION", 1));
		TesseraGraph g2 = TesseraGraph.build(scenario("POSITION", 2));
		double a1 = 0, a2 = 0, p1 = 0, p2 = 0, max1 = 0, max2 = 0;
		for (TesseraGraph.Op op : g1.ops) {
			if (op.kind == TesseraGraph.Kind.ATTEND) { a1 += op.flops; max1 = Math.max(max1, op.flops); }
			if (op.kind == TesseraGraph.Kind.PROJECT) p1 += op.flops;
		}
		for (TesseraGraph.Op op : g2.ops) {
			if (op.kind == TesseraGraph.Kind.ATTEND) { a2 += op.flops; max2 = Math.max(max2, op.flops); }
			if (op.kind == TesseraGraph.Kind.PROJECT) p2 += op.flops;
		}
		// Aggregate exact-global attention work is invariant to KV worker count.
		assertEquals(a1, a2, 1e-6);
		// Per-worker work halves; projection is unchanged.
		assertEquals(max1 / 2.0, max2, 1e-6);
		assertEquals(p1, p2, 1e-6);
		assertTrue(g2.totalFlops < g1.totalFlops + 1e-6);
	}
}
