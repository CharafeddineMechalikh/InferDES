/**
 *     InferDES: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of InferDES.
 *
 *     InferDES is free software: you can redistribute it and/or modify
 *     it under the terms of the GNU General Public License as published by
 *     the Free Software Foundation, either version 3 of the License, or
 *     (at your option) any later version.
 *
 *     InferDES is distributed in the hope that it will be useful,
 *     but WITHOUT ANY WARRANTY; without even the implied warranty of
 *     MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *     GNU General Public License for more details.
 *
 *     You should have received a copy of the GNU General Public License
 *     along with InferDES. If not, see <http://www.gnu.org/licenses/>.
 **/
package com.mechalikh.inferdes.integration;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

import com.mechalikh.inferdes.experiment.Experiment;
import com.mechalikh.inferdes.experiment.RunResult.ReplicaStats;
import com.mechalikh.inferdes.support.ScenarioTestSupport;

/**
 * The cache pool of a replica whose model is split over several devices.
 * <p>
 * Each device stores an equal share of the weights and of every cached token. The expected blocks
 * follow from this formula, for the 7B model on a 24 GiB device:
 * {@code (24 GiB * 0.95 - 14 GB / devices) / (524288 B / devices * 16)}, rounded down.
 */
class ShardedCachePoolTest {

	@Test
	void onOneDeviceThePoolHoldsTheWholeCacheOfEachToken() {
		assertPool(1, 1, 1249);
	}

	@Test
	void theTwoWaysToUseTwoDevicesGiveTheSamePool() {
		assertPool(2, 1, 4167);
		assertPool(1, 2, 4167);
	}

	@Test
	void fourDevicesEachHoldAQuarterOfEachToken() {
		assertPool(2, 2, 10004);
	}

	private static void assertPool(int tensorSize, int stages, int blocks) {
		ReplicaStats replica = new Experiment(ScenarioTestSupport.load(ScenarioTestSupport.LOADED,
				"model.tensorParallelSize=" + tensorSize, "model.pipelineStages=" + stages)).runRepetition(1)
						.getReplicaStats().get(0);
		assertEquals(blocks, replica.totalBlocks);
		assertEquals(blocks * 16, replica.capacityTokens);
	}
}
