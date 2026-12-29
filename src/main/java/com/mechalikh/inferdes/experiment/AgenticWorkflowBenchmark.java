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
package com.mechalikh.inferdes.experiment;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import com.mechalikh.inferdes.agent.AgentEntity;
import com.mechalikh.inferdes.agent.AgentState;
import com.mechalikh.inferdes.agent.InfrastructureTier;
import com.mechalikh.inferdes.agent.ToolService;
import com.mechalikh.inferdes.agent.Workflow;
import com.mechalikh.inferdes.agent.WorkflowStep;
import com.mechalikh.inferdes.config.Scenario;
import com.mechalikh.inferdes.config.Settings;
import com.mechalikh.inferdes.cost.RooflineAnalyticalCostModel;
import com.mechalikh.inferdes.engine.InferenceService;
import com.mechalikh.inferdes.metrics.RequestRecorder;
import com.mechalikh.inferdes.policy.CacheCapacityAdmission;
import com.mechalikh.inferdes.policy.FirstComeFirstServed;
import com.mechalikh.inferdes.policy.RoundRobinRouting;
import com.mechalikh.pureedgesim.simulationengine.PureEdgeSim;

/**
 * Runs reproducible agentic-workflow experiments (DAG topologies, tier placement,
 * tool-service contention, state-transfer bandwidth, context accumulation,
 * concurrent arrival rates, and simulator scalability) and writes results to
 * {@code paper_agentic/results/agentic_workflow_experiments.csv}.
 */
public class AgenticWorkflowBenchmark {

	public static void main(String[] args) throws IOException {
		Path p = Paths.get("scenarios/single-gpu-poisson.properties");
		Scenario base = Scenario.load(Settings.fromFile(p, "", List.of()), p.getParent());
		List<String> lines = new ArrayList<>();
		lines.add("experiment,topology,tool_tier,tool_concurrency,num_agents,interarrival_s,transfer_bytes,bandwidth_mbps,init_ctx,tool_result_tok,completed_agents,mean_duration_s,p95_duration_s,mean_inf_s,mean_tool_s,mean_tx_s,tool_queue_wait_s,final_context_tokens,wall_ms");

		// 1. Topology & Infrastructure Tier Placement
		for (String topology : List.of("sequential", "parallel", "diamond_fanout")) {
			for (InfrastructureTier tier : List.of(InfrastructureTier.GATEWAY, InfrastructureTier.EDGE, InfrastructureTier.CLOUD)) {
				double rtt = (tier == InfrastructureTier.GATEWAY) ? 0.004 : (tier == InfrastructureTier.EDGE ? 0.015 : 0.080);
				lines.add(runCase(base, "topology_placement", topology, tier, 4, 8, 0.05, 500_000L, 100.0, 64, 100, rtt));
			}
		}

		// 2. ToolService Contention & Concurrency Sweep
		for (int conc : List.of(1, 2, 4, 8)) {
			for (int n : List.of(1, 4, 8, 16, 32)) {
				lines.add(runCase(base, "tool_contention", "parallel", InfrastructureTier.EDGE, conc, n, 0.05, 500_000L, 100.0, 64, 100, 0.015));
			}
		}

		// 3. State-Transfer Payload & Bandwidth Sweep
		for (long bytes : List.of(100_000L, 500_000L, 2_000_000L, 10_000_000L)) {
			for (double bw : List.of(10.0, 50.0, 100.0, 1000.0)) {
				lines.add(runCase(base, "state_transfer", "parallel", InfrastructureTier.EDGE, 4, 4, 0.05, bytes, bw, 64, 100, 0.015));
			}
		}

		// 4. Context Initialization & Tool Result Accumulation Sweep
		for (int initCtx : List.of(32, 64, 128, 256)) {
			for (int toolTok : List.of(25, 75, 150, 300)) {
				lines.add(runCase(base, "context_growth", "parallel", InfrastructureTier.EDGE, 4, 4, 0.05, 500_000L, 100.0, initCtx, toolTok, 0.015));
			}
		}

		// 5. Concurrent Multi-Agent Arrival Rate Sweep
		for (double ia : List.of(0.01, 0.05, 0.10, 0.25, 0.50)) {
			lines.add(runCase(base, "arrival_rate", "parallel", InfrastructureTier.EDGE, 4, 20, ia, 500_000L, 100.0, 64, 100, 0.015));
		}

		// 6. Simulator Scalability Sweep
		for (int n : List.of(10, 25, 50, 100, 200, 400, 600)) {
			lines.add(runCase(base, "scalability", "parallel", InfrastructureTier.EDGE, 16, n, 0.05, 500_000L, 100.0, 64, 100, 0.015));
		}

		Path out = Paths.get("paper_agentic/results/agentic_workflow_experiments.csv");
		Files.createDirectories(out.getParent());
		Files.write(out, lines);
		System.out.println("Wrote " + out + " (" + (lines.size() - 1) + " rows)");
	}

	private static String runCase(Scenario base, String experiment, String topology,
			InfrastructureTier toolTier, int toolConcurrency, int numAgents,
			double interarrivalSeconds, long transferBytes, double bandwidthMbps,
			int initCtx, int toolResultTok, double toolRtt) {
		long t0 = System.nanoTime();
		PureEdgeSim simulation = new PureEdgeSim();
		InferenceService service = new InferenceService(
				simulation,
				"tiny-124m",
				base.getReplicas(),
				new RooflineAnalyticalCostModel(),
				new CacheCapacityAdmission(100000),
				new RoundRobinRouting(),
				new FirstComeFirstServed(),
				new RequestRecorder(Map.of(
						"experiment", experiment,
						"seed", "1",
						"repetition", "0",
						"cost_model", "roofline")),
				null);

		ToolService toolSvc = new ToolService(simulation, "rag-tool", toolTier, toolConcurrency, toolRtt);
		List<AgentEntity> agents = new ArrayList<>();
		for (int i = 0; i < numAgents; i++) {
			Workflow wf = new Workflow("wf-" + i, initCtx)
					.addStep(WorkflowStep.inference("inf-1", 32, 64).build());
			if ("sequential".equals(topology)) {
				wf.addStep(WorkflowStep.toolCall("tool-1", "rag-tool", 0.5, toolResultTok).dependsOn("inf-1").build())
						.addStep(WorkflowStep.toolCall("tool-2", "rag-tool", 0.5, toolResultTok / 2).dependsOn("tool-1").build())
						.addStep(WorkflowStep.stateTransfer("tx-1", toolTier, transferBytes, bandwidthMbps, 0.01)
								.dependsOn("tool-2").build())
						.addStep(WorkflowStep.inference("inf-2", 16, 32).dependsOn("tx-1").build());
			} else if ("diamond_fanout".equals(topology)) {
				wf.addStep(WorkflowStep.toolCall("tool-1", "rag-tool", 0.5, toolResultTok).dependsOn("inf-1").build())
						.addStep(WorkflowStep.toolCall("tool-2", "rag-tool", 0.5, toolResultTok / 2).dependsOn("inf-1").build())
						.addStep(WorkflowStep.toolCall("tool-3", "rag-tool", 0.5, toolResultTok / 2).dependsOn("inf-1").build())
						.addStep(WorkflowStep.stateTransfer("tx-1", toolTier, transferBytes, bandwidthMbps, 0.01)
								.dependsOn("tool-1", "tool-2", "tool-3").build())
						.addStep(WorkflowStep.inference("inf-2", 16, 32).dependsOn("tx-1").build());
			} else {
				wf.addStep(WorkflowStep.toolCall("tool-1", "rag-tool", 0.5, toolResultTok).dependsOn("inf-1").build())
						.addStep(WorkflowStep.toolCall("tool-2", "rag-tool", 0.5, toolResultTok / 2).dependsOn("inf-1").build())
						.addStep(WorkflowStep.stateTransfer("tx-1", toolTier, transferBytes, bandwidthMbps, 0.01)
								.dependsOn("tool-1", "tool-2").build())
						.addStep(WorkflowStep.inference("inf-2", 16, 32).dependsOn("tx-1").build());
			}

			AgentEntity agent = new AgentEntity(
					simulation,
					"agent-" + i,
					InfrastructureTier.DEVICE,
					wf,
					service,
					Map.of("rag-tool", toolSvc),
					i * interarrivalSeconds).setModelId("tiny-124m");
			agents.add(agent);
		}

		simulation.start();
		double wallMs = (System.nanoTime() - t0) / 1_000_000.0;

		List<Double> durs = new ArrayList<>();
		double sumInf = 0.0;
		double sumTool = 0.0;
		double sumTx = 0.0;
		int finalCtx = 0;
		for (AgentEntity a : agents) {
			if (a.getState() == AgentState.COMPLETED) {
				durs.add(a.getWorkflowDurationSeconds());
				sumInf += a.getTotalInferenceSeconds();
				sumTool += a.getTotalToolSeconds();
				sumTx += a.getTotalTransferSeconds();
				finalCtx = a.getWorkflow().getTotalContextTokens();
			}
		}
		durs.sort(Double::compareTo);
		int completed = durs.size();
		double meanDur = completed > 0 ? durs.stream().mapToDouble(Double::doubleValue).average().orElse(0.0) : 0.0;
		double p95Dur = completed > 0 ? durs.get(Math.min(completed - 1, (int) Math.ceil(0.95 * completed) - 1)) : 0.0;
		double meanInf = completed > 0 ? sumInf / completed : 0.0;
		double meanTool = completed > 0 ? sumTool / completed : 0.0;
		double meanTx = completed > 0 ? sumTx / completed : 0.0;

		return String.format(Locale.ROOT,
				"%s,%s,%s,%d,%d,%.3f,%d,%.1f,%d,%d,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%d,%.2f",
				experiment, topology, toolTier.name(), toolConcurrency, numAgents,
				interarrivalSeconds, transferBytes, bandwidthMbps, initCtx, toolResultTok,
				completed, meanDur, p95Dur, meanInf, meanTool, meanTx,
				toolSvc.getTotalQueueWaitSeconds(), finalCtx, wallMs);
	}
}
