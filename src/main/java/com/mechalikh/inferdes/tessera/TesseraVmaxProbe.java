/**
 *     InferDES: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of InferDES, licensed under the GNU General Public License v3
 *     or later. See the LICENSE file in the repository root.
 */
package com.mechalikh.inferdes.tessera;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.mechalikh.inferdes.config.Settings;

/**
 * SIMULATED probe for the cost of maintaining the value-norm maximum v_max under
 * a growing KV cache. It is deliberately separate from the authoritative graph
 * sweep: it does not change any committed scenario result.
 *
 * Two strategies are priced with InferDES's roofline parameters:
 *   incremental : scan only the newly appended value vector per decode step;
 *   recompute   : rescan the entire resident V cache at every decode step.
 *
 * The per-step norm costs 2 FLOP per scalar (d multiplies, d adds) and reads
 * d scalars per (layer, KV head). The max reduction is a scalar compare and is
 * reported as a count, not charged as bandwidth.
 */
public final class TesseraVmaxProbe {

	public static void main(String[] args) throws Exception {
		if (args.length < 1 || args[0].startsWith("-")) {
			System.err.println("usage: TesseraVmaxProbe <scenario.properties> [-D key=value ...]");
			System.exit(2);
		}
		Path scenarioPath = Path.of(args[0]);
		List<String> overrides = new ArrayList<>();
		for (int i = 1; i < args.length; i++) {
			if (args[i].startsWith("-D")) overrides.add(args[i].substring(2));
			else {
				System.err.println("unexpected argument: " + args[i]);
				System.exit(2);
			}
		}
		Settings settings = Settings.fromFile(scenarioPath, scenarioPath.toString(), overrides);
		TesseraScenario c = TesseraScenario.from(settings);
		double phi = c.deviceComputeTflops * 1e12;
		double beta = c.deviceMemBwGBs * 1e9;
		double delta = c.deviceOverheadMs / 1000.0;
		int steps = c.decodeTokens;
		int n = c.promptTokens;

		for (String mode : new String[] { "incremental", "recompute" }) {
			double flops = 0.0;
			double bytes = 0.0;
			double seconds = 0.0;
			long maxUpdates = 0L;
			for (int t = 1; t <= steps; t++) {
				long positions = "incremental".equals(mode) ? 1L : (long) n + t;
				double f = 2.0 * positions * c.layers * c.kvHeads * c.headDim;
				double b = positions * c.layers * c.kvHeads * c.headDim * (double) c.kvBytes;
				double step = Math.max(f / phi, b / beta) + delta;
				flops += f;
				bytes += b;
				seconds += step;
				maxUpdates += (long) c.layers * c.kvHeads;
			}
			System.out.printf(Locale.ROOT, "%s,%s,%d,%d,%d,%d,%d,%.0f,%.0f,%.6f,%.6f,%.6f,%.0f,SIMULATED%n",
					mode + "_" + c.name, c.layout, c.workers, n, steps, c.kvBytes, c.headDim,
					flops, bytes, seconds, seconds / steps,
					c.deviceOverheadMs, (double) maxUpdates);
		}
	}

	private TesseraVmaxProbe() {
	}
}
