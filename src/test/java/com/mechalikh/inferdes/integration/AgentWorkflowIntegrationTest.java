package com.mechalikh.inferdes.integration;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Map;

import org.junit.jupiter.api.Test;

import com.mechalikh.inferdes.agent.AgentEntity;
import com.mechalikh.inferdes.agent.AgentState;
import com.mechalikh.inferdes.agent.InfrastructureTier;
import com.mechalikh.inferdes.agent.ToolService;
import com.mechalikh.inferdes.agent.Workflow;
import com.mechalikh.inferdes.agent.WorkflowStep;
import com.mechalikh.inferdes.config.Scenario;
import com.mechalikh.inferdes.cost.RooflineAnalyticalCostModel;
import com.mechalikh.inferdes.engine.InferenceService;
import com.mechalikh.inferdes.metrics.RequestRecorder;
import com.mechalikh.inferdes.policy.AdmissionDecision;
import com.mechalikh.inferdes.policy.FirstComeFirstServed;
import com.mechalikh.inferdes.policy.RoundRobinRouting;
import com.mechalikh.inferdes.support.ScenarioTestSupport;
import com.mechalikh.pureedgesim.simulationengine.PureEdgeSim;

class AgentWorkflowIntegrationTest {

	@Test
	void executesDagWorkflowWithParallelToolsStateTransferAndContextGrowth() {
		PureEdgeSim simulation = new PureEdgeSim();
		Scenario scenario = ScenarioTestSupport.load(ScenarioTestSupport.LIGHT);

		InferenceService service = new InferenceService(
				simulation,
				"tiny-124m",
				scenario.getReplicas(),
				new RooflineAnalyticalCostModel(),
				new com.mechalikh.inferdes.policy.CacheCapacityAdmission(100000),
				new RoundRobinRouting(),
				new FirstComeFirstServed(),
				new RequestRecorder(Map.of(
						"experiment", "agent-wf-test",
						"seed", "1",
						"repetition", "0",
						"cost_model", "roofline",
						"cost_provenance", "synthetic",
						"cost_calibrated", "no",
						"output_evidence", "simulated-estimate",
						"model_provenance", "synthetic",
						"device_provenance", "synthetic")),
				null);

		// Edge tool service with concurrency=1 so parallel tool calls experience queuing
		ToolService edgeSearch = new ToolService(simulation, "edge-rag", InfrastructureTier.EDGE, 1, 0.02);

		Workflow wf = new Workflow("wf-1", 64)
				.addStep(WorkflowStep.inference("inf-1", 32, 64).build())
				.addStep(WorkflowStep.toolCall("tool-a", "edge-rag", 0.5, 100).dependsOn("inf-1").build())
				.addStep(WorkflowStep.toolCall("tool-b", "edge-rag", 0.5, 50).dependsOn("inf-1").build())
				.addStep(WorkflowStep.stateTransfer("tx-1", InfrastructureTier.EDGE, 1_000_000L, 100.0, 0.01)
						.dependsOn("tool-a", "tool-b").build())
				.addStep(WorkflowStep.inference("inf-2", 16, 32).dependsOn("tx-1").build());

		AgentEntity agent = new AgentEntity(
				simulation,
				"agent-1",
				InfrastructureTier.DEVICE,
				wf,
				service,
				Map.of("edge-rag", edgeSearch),
				0.0).setModelId("tiny-124m");

		simulation.start();

		assertEquals(AgentState.COMPLETED, agent.getState());
		assertTrue(wf.isComplete());
		assertEquals(InfrastructureTier.EDGE, agent.getHostTier());
		assertEquals(2, agent.getInferenceCount());
		assertEquals(2, agent.getToolCallCount());
		assertEquals(1, agent.getTransferCount());
		// 64 initial + 64 (inf-1) + 100 (tool-a) + 50 (tool-b) + 32 (inf-2) = 310
		assertEquals(310, wf.getTotalContextTokens());
		// Concurrency=1 on edgeSearch means the second parallel call queued >= 0.5s
		assertEquals(2L, edgeSearch.getTotalCallsServed());
		assertTrue(edgeSearch.getTotalQueueWaitSeconds() >= 0.5,
				"Expected queuing delay on single-concurrency ToolService");
		assertTrue(agent.getWorkflowDurationSeconds() > 1.0);
	}
}
