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

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Objects;

/**
 * A single operation node within an agentic {@link Workflow} DAG.
 */
public class WorkflowStep {

	public enum Type {
		INFERENCE,
		TOOL_CALL,
		STATE_TRANSFER
	}

	private final String stepId;
	private final Type type;
	private final List<String> dependsOn;

	// Inference parameters
	private final int promptTokens;
	private final int outputTokens;

	// Tool-call parameters
	private final String toolName;
	private final double toolComputeSeconds;
	private final int toolResultTokens;

	// State-transfer parameters
	private final InfrastructureTier targetTier;
	private final long transferBytes;
	private final double bandwidthMbps;
	private final double baseLatencySeconds;

	private WorkflowStep(Builder builder) {
		this.stepId = Objects.requireNonNull(builder.stepId, "stepId");
		this.type = Objects.requireNonNull(builder.type, "type");
		this.dependsOn = Collections.unmodifiableList(new ArrayList<>(builder.dependsOn));
		this.promptTokens = builder.promptTokens;
		this.outputTokens = builder.outputTokens;
		this.toolName = builder.toolName;
		this.toolComputeSeconds = builder.toolComputeSeconds;
		this.toolResultTokens = builder.toolResultTokens;
		this.targetTier = builder.targetTier;
		this.transferBytes = builder.transferBytes;
		this.bandwidthMbps = builder.bandwidthMbps;
		this.baseLatencySeconds = builder.baseLatencySeconds;
	}

	public String getStepId() {
		return stepId;
	}

	public Type getType() {
		return type;
	}

	public List<String> getDependsOn() {
		return dependsOn;
	}

	public int getPromptTokens() {
		return promptTokens;
	}

	public int getOutputTokens() {
		return outputTokens;
	}

	public String getToolName() {
		return toolName;
	}

	public double getToolComputeSeconds() {
		return toolComputeSeconds;
	}

	public int getToolResultTokens() {
		return toolResultTokens;
	}

	public InfrastructureTier getTargetTier() {
		return targetTier;
	}

	public long getTransferBytes() {
		return transferBytes;
	}

	public double getBandwidthMbps() {
		return bandwidthMbps;
	}

	public double getBaseLatencySeconds() {
		return baseLatencySeconds;
	}

	public static Builder inference(String stepId, int promptTokens, int outputTokens) {
		return new Builder(stepId, Type.INFERENCE).promptTokens(promptTokens).outputTokens(outputTokens);
	}

	public static Builder toolCall(String stepId, String toolName, double computeSeconds, int resultTokens) {
		return new Builder(stepId, Type.TOOL_CALL)
				.toolName(toolName)
				.toolComputeSeconds(computeSeconds)
				.toolResultTokens(resultTokens);
	}

	public static Builder stateTransfer(String stepId, InfrastructureTier targetTier, long transferBytes,
			double bandwidthMbps, double baseLatencySeconds) {
		return new Builder(stepId, Type.STATE_TRANSFER)
				.targetTier(targetTier)
				.transferBytes(transferBytes)
				.bandwidthMbps(bandwidthMbps)
				.baseLatencySeconds(baseLatencySeconds);
	}

	public static class Builder {
		private final String stepId;
		private final Type type;
		private final List<String> dependsOn = new ArrayList<>();
		private int promptTokens;
		private int outputTokens;
		private String toolName;
		private double toolComputeSeconds;
		private int toolResultTokens;
		private InfrastructureTier targetTier;
		private long transferBytes;
		private double bandwidthMbps = 100.0;
		private double baseLatencySeconds = 0.01;

		private Builder(String stepId, Type type) {
			this.stepId = stepId;
			this.type = type;
		}

		public Builder dependsOn(String... stepIds) {
			Collections.addAll(this.dependsOn, stepIds);
			return this;
		}

		public Builder promptTokens(int promptTokens) {
			this.promptTokens = promptTokens;
			return this;
		}

		public Builder outputTokens(int outputTokens) {
			this.outputTokens = outputTokens;
			return this;
		}

		public Builder toolName(String toolName) {
			this.toolName = toolName;
			return this;
		}

		public Builder toolComputeSeconds(double toolComputeSeconds) {
			this.toolComputeSeconds = toolComputeSeconds;
			return this;
		}

		public Builder toolResultTokens(int toolResultTokens) {
			this.toolResultTokens = toolResultTokens;
			return this;
		}

		public Builder targetTier(InfrastructureTier targetTier) {
			this.targetTier = targetTier;
			return this;
		}

		public Builder transferBytes(long transferBytes) {
			this.transferBytes = transferBytes;
			return this;
		}

		public Builder bandwidthMbps(double bandwidthMbps) {
			this.bandwidthMbps = bandwidthMbps;
			return this;
		}

		public Builder baseLatencySeconds(double baseLatencySeconds) {
			this.baseLatencySeconds = baseLatencySeconds;
			return this;
		}

		public WorkflowStep build() {
			return new WorkflowStep(this);
		}
	}
}
