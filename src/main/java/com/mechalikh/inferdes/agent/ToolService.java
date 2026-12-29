/**
 *     InferDES: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of InferDES.
 *
 *     InferDES is free software: you can redistribute it and/or modify
 *     it under the terms of the GNU General Public License as published by
 *     the Free Software Foundation, either version 3 of the License, or
 *     (at your option) any later version.
 **/
package com.mechalikh.inferdes.agent;

import java.util.LinkedList;
import java.util.Objects;
import java.util.Queue;

import com.mechalikh.pureedgesim.simulationengine.Event;
import com.mechalikh.pureedgesim.simulationengine.PureEdgeSim;
import com.mechalikh.pureedgesim.simulationengine.SimEntity;

/**
 * Modeled tool execution service hosted on an {@link InfrastructureTier}.
 * Supports bounded concurrency, queuing under contention, compute duration,
 * and cross-tier round-trip latency.
 */
public class ToolService extends SimEntity {

	public static final int TOOL_CALL_ARRIVED = 301;
	public static final int TOOL_CALL_FINISHED = 302;

	private final String toolName;
	private final InfrastructureTier hostTier;
	private final int maxConcurrentCalls;
	private final double baseRttSeconds;

	private int activeCalls = 0;
	private long totalCallsServed = 0;
	private double totalQueueWaitSeconds = 0.0;
	private double totalComputeSeconds = 0.0;
	private final Queue<ToolInvocation> queue = new LinkedList<>();

	public ToolService(PureEdgeSim simulation, String toolName, InfrastructureTier hostTier,
			int maxConcurrentCalls, double baseRttSeconds) {
		super(simulation);
		this.toolName = Objects.requireNonNull(toolName, "toolName");
		this.hostTier = Objects.requireNonNull(hostTier, "hostTier");
		this.maxConcurrentCalls = Math.max(1, maxConcurrentCalls);
		this.baseRttSeconds = Math.max(0.0, baseRttSeconds);
	}

	public String getToolName() {
		return toolName;
	}

	public InfrastructureTier getHostTier() {
		return hostTier;
	}

	public int getMaxConcurrentCalls() {
		return maxConcurrentCalls;
	}

	public long getTotalCallsServed() {
		return totalCallsServed;
	}

	public double getTotalQueueWaitSeconds() {
		return totalQueueWaitSeconds;
	}

	public double getTotalComputeSeconds() {
		return totalComputeSeconds;
	}

	public void invoke(AgentEntity caller, WorkflowStep step) {
		ToolInvocation inv = new ToolInvocation(caller, step, simulation.clock());
		schedule(this, 0.0, TOOL_CALL_ARRIVED, inv);
	}

	@Override
	public void processEvent(Event evt) {
		if (evt.getTag() == TOOL_CALL_ARRIVED) {
			ToolInvocation inv = (ToolInvocation) evt.getData();
			if (activeCalls < maxConcurrentCalls) {
				startExecution(inv);
			} else {
				queue.add(inv);
			}
		} else if (evt.getTag() == TOOL_CALL_FINISHED) {
			ToolInvocation inv = (ToolInvocation) evt.getData();
			activeCalls--;
			totalCallsServed++;
			// Notify caller agent
			schedule(inv.caller, 0.0, AgentEntity.EVENT_TOOL_DONE, inv.step);
			if (!queue.isEmpty() && activeCalls < maxConcurrentCalls) {
				startExecution(queue.poll());
			}
		}
	}

	private void startExecution(ToolInvocation inv) {
		activeCalls++;
		double now = simulation.clock();
		double qWait = Math.max(0.0, now - inv.arrivalTime);
		totalQueueWaitSeconds += qWait;
		double compute = Math.max(0.0, inv.step.getToolComputeSeconds());
		totalComputeSeconds += compute;
		double totalDelay = compute + baseRttSeconds;
		schedule(this, totalDelay, TOOL_CALL_FINISHED, inv);
	}

	private static class ToolInvocation {
		final AgentEntity caller;
		final WorkflowStep step;
		final double arrivalTime;

		ToolInvocation(AgentEntity caller, WorkflowStep step, double arrivalTime) {
			this.caller = caller;
			this.step = step;
			this.arrivalTime = arrivalTime;
		}
	}
}
