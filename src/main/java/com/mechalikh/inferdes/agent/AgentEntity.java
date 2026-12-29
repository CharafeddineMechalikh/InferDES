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

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.concurrent.atomic.AtomicLong;

import com.mechalikh.pureedgesim.simulationengine.Event;
import com.mechalikh.pureedgesim.simulationengine.PureEdgeSim;
import com.mechalikh.pureedgesim.simulationengine.SimEntity;

import com.mechalikh.inferdes.domain.InferenceRequest;
import com.mechalikh.inferdes.domain.RequestState;
import com.mechalikh.inferdes.engine.InferenceService;

/**
 * Autonomous agent entity that executes a {@link Workflow} DAG across
 * {@link InfrastructureTier}s by invoking {@link InferenceService},
 * {@link ToolService}s, and cross-tier state transfers.
 */
public class AgentEntity extends SimEntity {

	public static final int EVENT_AGENT_START = 401;
	public static final int EVENT_CHECK_INFERENCE = 402;
	public static final int EVENT_TOOL_DONE = 403;
	public static final int EVENT_TRANSFER_DONE = 404;

	private static final AtomicLong REQUEST_ID_GEN = new AtomicLong(900_000L);
	private static final double INFERENCE_POLL_INTERVAL_SECONDS = 0.01;

	private final String agentId;
	private InfrastructureTier hostTier;
	private final Workflow workflow;
	private final InferenceService inferenceService;
	private final Map<String, ToolService> toolServices;
	private final double startTimeSeconds;
	private String modelId = "default";

	private AgentState state = AgentState.CREATED;
	private double actualStartTime = -1.0;
	private double completionTime = -1.0;
	private int inferenceCount = 0;
	private int toolCallCount = 0;
	private int transferCount = 0;

	private final Map<String, InferenceRequest> activeInferences = new HashMap<>();
	private final Map<String, Double> stepStartTimes = new HashMap<>();
	private double totalInferenceSeconds = 0.0;
	private double totalToolSeconds = 0.0;
	private double totalTransferSeconds = 0.0;

	public AgentEntity(PureEdgeSim simulation, String agentId, InfrastructureTier hostTier,
			Workflow workflow, InferenceService inferenceService,
			Map<String, ToolService> toolServices, double startTimeSeconds) {
		super(simulation);
		this.agentId = Objects.requireNonNull(agentId, "agentId");
		this.hostTier = Objects.requireNonNull(hostTier, "hostTier");
		this.workflow = Objects.requireNonNull(workflow, "workflow");
		this.inferenceService = Objects.requireNonNull(inferenceService, "inferenceService");
		this.toolServices = toolServices != null ? new HashMap<>(toolServices) : new HashMap<>();
		this.startTimeSeconds = Math.max(0.0, startTimeSeconds);
		schedule(this, this.startTimeSeconds, EVENT_AGENT_START);
	}

	@Override
	public void processEvent(Event evt) {
		if (state.isTerminal()) {
			return;
		}
		switch (evt.getTag()) {
		case EVENT_AGENT_START:
			actualStartTime = simulation.clock();
			state = AgentState.PLANNING;
			dispatchReadySteps();
			break;
		case EVENT_CHECK_INFERENCE:
			onCheckInference((WorkflowStep) evt.getData());
			break;
		case EVENT_TOOL_DONE:
			onToolDone((WorkflowStep) evt.getData());
			break;
		case EVENT_TRANSFER_DONE:
			onTransferDone((WorkflowStep) evt.getData());
			break;
		default:
			break;
		}
	}

	private void dispatchReadySteps() {
		if (workflow.isComplete()) {
			state = AgentState.COMPLETED;
			completionTime = simulation.clock();
			return;
		}
		List<WorkflowStep> ready = workflow.getReadySteps();
		for (WorkflowStep step : ready) {
			workflow.markActive(step.getStepId());
			stepStartTimes.put(step.getStepId(), simulation.clock());
			switch (step.getType()) {
			case INFERENCE:
				dispatchInference(step);
				break;
			case TOOL_CALL:
				dispatchToolCall(step);
				break;
			case STATE_TRANSFER:
				dispatchStateTransfer(step);
				break;
			}
		}
	}

	private void dispatchInference(WorkflowStep step) {
		state = AgentState.EXECUTING_INFERENCE;
		inferenceCount++;
		int totalPrompt = workflow.getTotalContextTokens() + step.getPromptTokens();
		InferenceRequest req = new InferenceRequest(
				REQUEST_ID_GEN.incrementAndGet(),
				modelId,
				totalPrompt)
				.setOutputTokens(Math.max(1, step.getOutputTokens()));
		activeInferences.put(step.getStepId(), req);
		inferenceService.submit(req);
		schedule(this, INFERENCE_POLL_INTERVAL_SECONDS, EVENT_CHECK_INFERENCE, step);
	}

	private void onCheckInference(WorkflowStep step) {
		InferenceRequest req = activeInferences.get(step.getStepId());
		if (req == null) {
			return;
		}
		if (!req.getState().isTerminal()) {
			schedule(this, INFERENCE_POLL_INTERVAL_SECONDS, EVENT_CHECK_INFERENCE, step);
			return;
		}
		activeInferences.remove(step.getStepId());
		double start = stepStartTimes.getOrDefault(step.getStepId(), simulation.clock());
		totalInferenceSeconds += Math.max(0.0, simulation.clock() - start);
		if (req.getState() != RequestState.COMPLETED && req.getState() != RequestState.TRUNCATED) {
			state = AgentState.FAILED;
			completionTime = simulation.clock();
			return;
		}
		workflow.addContextTokens(step.getOutputTokens());
		workflow.markCompleted(step.getStepId());
		state = AgentState.PLANNING;
		dispatchReadySteps();
	}

	private void dispatchToolCall(WorkflowStep step) {
		state = AgentState.WAITING_TOOL;
		toolCallCount++;
		ToolService service = toolServices.get(step.getToolName());
		if (service != null) {
			service.invoke(this, step);
		} else {
			schedule(this, Math.max(0.0, step.getToolComputeSeconds()), EVENT_TOOL_DONE, step);
		}
	}

	private void onToolDone(WorkflowStep step) {
		double start = stepStartTimes.getOrDefault(step.getStepId(), simulation.clock());
		totalToolSeconds += Math.max(0.0, simulation.clock() - start);
		workflow.addContextTokens(step.getToolResultTokens());
		workflow.markCompleted(step.getStepId());
		state = AgentState.PLANNING;
		dispatchReadySteps();
	}

	private void dispatchStateTransfer(WorkflowStep step) {
		state = AgentState.TRANSFERRING_STATE;
		transferCount++;
		double txSeconds = step.getBaseLatencySeconds();
		if (step.getTransferBytes() > 0 && step.getBandwidthMbps() > 0) {
			txSeconds += (step.getTransferBytes() * 8.0) / (step.getBandwidthMbps() * 1_000_000.0);
		}
		schedule(this, Math.max(0.0, txSeconds), EVENT_TRANSFER_DONE, step);
	}

	private void onTransferDone(WorkflowStep step) {
		double start = stepStartTimes.getOrDefault(step.getStepId(), simulation.clock());
		totalTransferSeconds += Math.max(0.0, simulation.clock() - start);
		if (step.getTargetTier() != null) {
			this.hostTier = step.getTargetTier();
		}
		workflow.markCompleted(step.getStepId());
		state = AgentState.PLANNING;
		dispatchReadySteps();
	}

	public AgentEntity setModelId(String modelId) {
		this.modelId = Objects.requireNonNull(modelId, "modelId");
		return this;
	}

	public String getAgentId() {
		return agentId;
	}

	public InfrastructureTier getHostTier() {
		return hostTier;
	}

	public AgentState getState() {
		return state;
	}

	public Workflow getWorkflow() {
		return workflow;
	}

	public double getActualStartTime() {
		return actualStartTime;
	}

	public double getCompletionTime() {
		return completionTime;
	}

	public double getWorkflowDurationSeconds() {
		if (actualStartTime < 0 || completionTime < 0) {
			return -1.0;
		}
		return completionTime - actualStartTime;
	}

	public int getInferenceCount() {
		return inferenceCount;
	}

	public int getToolCallCount() {
		return toolCallCount;
	}

	public int getTransferCount() {
		return transferCount;
	}

	public double getTotalInferenceSeconds() {
		return totalInferenceSeconds;
	}

	public double getTotalToolSeconds() {
		return totalToolSeconds;
	}

	public double getTotalTransferSeconds() {
		return totalTransferSeconds;
	}
}
