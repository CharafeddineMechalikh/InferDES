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
 * Infrastructure tiers across the edge–cloud continuum where agents,
 * inference replicas, and tool services can be hosted.
 */
public enum InfrastructureTier {
	DEVICE,
	GATEWAY,
	EDGE,
	CLOUD
}
