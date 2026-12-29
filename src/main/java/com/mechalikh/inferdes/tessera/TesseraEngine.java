/**
 *     InferDES: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of InferDES, licensed under the GNU General Public License v3
 *     or later. See the LICENSE file in the repository root.
 **/
package com.mechalikh.inferdes.tessera;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.mechalikh.pureedgesim.simulationengine.Event;
import com.mechalikh.pureedgesim.simulationengine.PureEdgeSim;
import com.mechalikh.pureedgesim.simulationengine.SimEntity;

/**
 * Dependency-driven executor for one Tessera request.
 * <p>
 * Every device owns an exclusive timeline and every link owns a FIFO timeline.
 * An operation is scheduled only after all of its predecessors have completed,
 * and its start is the later of the simulation clock and the owning timeline's
 * next free instant. No transfer finishes before bandwidth and propagation
 * have been charged, and no device runs two operations at once.
 */
public final class TesseraEngine extends SimEntity {

	/** Tag carrying the arrival of the request. */
	public static final int ARRIVAL = 60;
	/** Tag carrying the completion of one graph operation. */
	public static final int OP_DONE = 61;

	/** One executed operation, with its simulated instants. */
	public static final class Record {
		public final int id;
		public final TesseraGraph.Kind kind;
		public final String device;
		public final double start;
		public final double finish;
		public final double seconds;
		public final double flops;
		public final double memBytes;
		public final double netBytes;

		Record(TesseraGraph.Op op, double start, double finish, double seconds) {
			this.id = op.id;
			this.kind = op.kind;
			this.device = op.device;
			this.start = start;
			this.finish = finish;
			this.seconds = seconds;
			this.flops = op.flops;
			this.memBytes = op.memBytes;
			this.netBytes = op.netBytes;
		}
	}

	/** Terminal outcome of a request. */
	public enum Outcome { COMPLETED, INSUFFICIENT_MEMORY }

	public final TesseraScenario config;
	public final TesseraGraph graph;
	public final long requestId;
	public final double arrival;
	public final List<Record> records = new ArrayList<>();
	public Outcome outcome = null;
	public double completion = Double.NaN;
	public String memoryFailure = "";

	private final Map<String, Double> deviceFree = new LinkedHashMap<>();
	private final Map<String, Double> linkFree = new LinkedHashMap<>();
	private final boolean[] done;
	private final boolean[] scheduled;
	private final Record[] byId;
	private int finishedOps;
	private boolean stopped;

	/** Creates an executor; the request starts at {@code arrival} seconds. */
	public TesseraEngine(PureEdgeSim simulation, TesseraScenario config,
			TesseraGraph graph, long requestId, double arrival) {
		super(simulation);
		this.config = config;
		this.graph = graph;
		this.requestId = requestId;
		this.arrival = arrival;
		this.done = new boolean[graph.ops.size()];
		this.scheduled = new boolean[graph.ops.size()];
		this.byId = new Record[graph.ops.size()];
	}

	/** Schedules the request's arrival; call once after the entity is added. */
	public void release() {
		schedule(this, Math.max(0.0, arrival - simulation.clock()), ARRIVAL);
	}

	/** Whether the executor has reached a terminal state. */
	public boolean isFinished() {
		return outcome != null;
	}

	/** Number of graph operations that have completed. */
	public int finishedOps() {
		return finishedOps;
	}

	/** The record of one operation, indexed by its graph id. */
	public Record record(int id) {
		return byId[id];
	}

	@Override
	protected void processEvent(Event e) {
		if (stopped)
			return;
		if (e.getTag() == ARRIVAL) {
			if (!checkMemory()) {
				outcome = Outcome.INSUFFICIENT_MEMORY;
				completion = simulation.clock();
				stopped = true;
				return;
			}
			releaseReady();
			return;
		}
		if (e.getTag() == OP_DONE) {
			int id = (Integer) e.getData();
			done[id] = true;
			finishedOps++;
			releaseReady();
			if (finishedOps == done.length && outcome == null) {
				outcome = Outcome.COMPLETED;
				completion = simulation.clock();
			}
		}
	}

	/** Checks per-device capacity against the graph's weight and cache footprints. */
	private boolean checkMemory() {
		double capacity = config.deviceMemoryGiB * 1024.0 * 1024.0 * 1024.0;
		Map<String, Double> used = new LinkedHashMap<>();
		double decoderWeights;
		if (config.layout == TesseraScenario.Layout.POSITION)
			decoderWeights = config.layers * config.layerWeightBytes();
		else {
			// Only the embedding, the final norm and the tied LM head stay here;
			// the layer stack lives on the stage devices.
			decoderWeights = 2.0 * config.hidden * config.vocab * config.weightBytes;
		}
		used.put("decoder", decoderWeights);
		for (int s = 0; s < config.stages; s++)
			used.put("stage-" + s, config.layersInStage(s) * config.layerWeightBytes()
					+ (config.layout == TesseraScenario.Layout.PIPELINE ? graph.peakKvBytes : 0.0));
		for (int w = 0; w < config.workers; w++)
			if (config.layout != TesseraScenario.Layout.PIPELINE)
				used.put("worker-" + w, graph.peakKvBytes);
		for (Map.Entry<String, Double> entry : used.entrySet()) {
			if (entry.getValue() > capacity) {
				memoryFailure = entry.getKey() + " needs " + Math.round(entry.getValue())
						+ " bytes but capacity is " + Math.round(capacity);
				return false;
			}
		}
		return true;
	}

	/** Schedules every operation whose predecessors have completed. */
	private void releaseReady() {
		int windowStart = Integer.MAX_VALUE;
		for (TesseraGraph.Op op : graph.ops)
			if (!done[op.id])
				windowStart = Math.min(windowStart, op.step);
		if (windowStart == Integer.MAX_VALUE)
			return;
		for (TesseraGraph.Op op : graph.ops) {
			if (scheduled[op.id])
				continue;
			if (op.step >= windowStart + config.microbatch)
				continue;
			boolean ready = true;
			for (int dependency : op.deps)
				if (!done[dependency]) {
					ready = false;
					break;
				}
			if (ready) {
				scheduled[op.id] = true;
				scheduleOp(op);
			}
		}
	}

	/** Prices one operation and places it on the timeline that owns it. */
	private void scheduleOp(TesseraGraph.Op op) {
		double seconds;
		double start;
		if (op.link != null) {
			double rate = config.linkBandwidthGbps * 1e9 / 8.0;
			seconds = op.netBytes / rate + config.linkLatencyMs / 1000.0;
			start = Math.max(simulation.clock(), linkFree.getOrDefault(op.link, 0.0));
			linkFree.put(op.link, start + seconds);
		} else {
			double speed = 1.0;
			if (op.device.startsWith("stage-")) {
				int stage = Integer.parseInt(op.device.substring("stage-".length()));
				speed = config.stageSpeeds[stage % config.stageSpeeds.length];
			}
			double computeRate = config.deviceComputeTflops * speed * 1e12;
			double memoryRate = config.deviceMemBwGBs * 1e9;
			seconds = Math.max(op.flops / computeRate, op.memBytes / memoryRate)
					+ config.deviceOverheadMs / 1000.0;
			start = Math.max(simulation.clock(), deviceFree.getOrDefault(op.device, 0.0));
			deviceFree.put(op.device, start + seconds);
		}
		Record record = new Record(op, start, start + seconds, seconds);
		byId[op.id] = record;
		records.add(record);
		double delay = Math.max(0.0, start + seconds - simulation.clock());
		schedule(this, delay, OP_DONE, op.id);
	}
}
