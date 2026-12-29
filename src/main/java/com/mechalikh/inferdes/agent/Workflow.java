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
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

/**
 * Directed acyclic graph (DAG) of {@link WorkflowStep}s executed by an {@link AgentEntity}.
 * Tracks step completion, dependency satisfaction, and accumulated context tokens.
 */
public class Workflow {

	private final String workflowId;
	private final int initialContextTokens;
	private final Map<String, WorkflowStep> steps = new LinkedHashMap<>();
	private final Set<String> completedSteps = new LinkedHashSet<>();
	private final Set<String> activeSteps = new LinkedHashSet<>();
	private int accumulatedContextTokens;

	public Workflow(String workflowId, int initialContextTokens) {
		this.workflowId = Objects.requireNonNull(workflowId, "workflowId");
		this.initialContextTokens = Math.max(0, initialContextTokens);
		this.accumulatedContextTokens = 0;
	}

	public Workflow addStep(WorkflowStep step) {
		Objects.requireNonNull(step, "step");
		if (steps.containsKey(step.getStepId())) {
			throw new IllegalArgumentException("Duplicate stepId: " + step.getStepId());
		}
		steps.put(step.getStepId(), step);
		return this;
	}

	public String getWorkflowId() {
		return workflowId;
	}

	public int getInitialContextTokens() {
		return initialContextTokens;
	}

	public int getAccumulatedContextTokens() {
		return accumulatedContextTokens;
	}

	public int getTotalContextTokens() {
		return initialContextTokens + accumulatedContextTokens;
	}

	public void addContextTokens(int tokens) {
		if (tokens > 0) {
			this.accumulatedContextTokens += tokens;
		}
	}

	public Map<String, WorkflowStep> getSteps() {
		return Collections.unmodifiableMap(steps);
	}

	public Set<String> getCompletedSteps() {
		return Collections.unmodifiableSet(completedSteps);
	}

	public void markActive(String stepId) {
		activeSteps.add(stepId);
	}

	public void markCompleted(String stepId) {
		activeSteps.remove(stepId);
		completedSteps.add(stepId);
	}

	public boolean isComplete() {
		return completedSteps.size() == steps.size();
	}

	/**
	 * Returns all steps whose dependencies are satisfied and that have not yet started or completed.
	 */
	public List<WorkflowStep> getReadySteps() {
		List<WorkflowStep> ready = new ArrayList<>();
		for (WorkflowStep step : steps.values()) {
			String id = step.getStepId();
			if (completedSteps.contains(id) || activeSteps.contains(id)) {
				continue;
			}
			boolean depsDone = true;
			for (String dep : step.getDependsOn()) {
				if (!completedSteps.contains(dep)) {
					depsDone = false;
					break;
				}
			}
			if (depsDone) {
				ready.add(step);
			}
		}
		return ready;
	}
}
