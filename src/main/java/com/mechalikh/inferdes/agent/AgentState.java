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

/**
 * Lifecycle states of an autonomous {@link AgentEntity} executing a {@link Workflow}.
 */
public enum AgentState {
	CREATED,
	PLANNING,
	EXECUTING_INFERENCE,
	WAITING_TOOL,
	TRANSFERRING_STATE,
	COMPLETED,
	FAILED;

	public boolean isTerminal() {
		return this == COMPLETED || this == FAILED;
	}
}
