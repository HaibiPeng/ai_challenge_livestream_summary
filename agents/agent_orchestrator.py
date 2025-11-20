"""
Agent Orchestrator - Coordinates multiple agents' workflows
"""
import asyncio
import time
from typing import Any, Dict, List, Optional, Union
from .base_agent import BaseAgent
from .agent_result import AgentResult, AgentStatus
from .agent_logger import AgentLogger
from .agent_factory import AgentFactory


class AgentOrchestrator:
    """
    Orchestrator for coordinating multiple agents' workflows.
    """

    def __init__(self, name: str = "AgentOrchestrator"):
        """
        Initialize the orchestrator.

        Args:
            name (str): Name of the orchestrator
        """
        self.name = name
        self.logger = AgentLogger.get_logger(self.__class__.__name__)
        self.agents: Dict[str, BaseAgent] = {}
        self.workflow_history: List[Dict[str, Any]] = []

    async def add_agent(self, agent_name: str, agent: BaseAgent) -> bool:
        """
        Add an agent to the orchestrator.

        Args:
            agent_name (str): Name to reference the agent by
            agent (BaseAgent): The agent instance to add

        Returns:
            bool: True if agent was added successfully
        """
        try:
            if not isinstance(agent, BaseAgent):
                raise ValueError("agent must be an instance of BaseAgent")

            # Initialize the agent if not already initialized
            if not agent.is_initialized:
                init_result = await agent.initialize()
                if not init_result:
                    self.logger.error(f"Failed to initialize agent '{agent_name}'")
                    return False

            self.agents[agent_name] = agent
            self.logger.info(f"Added agent '{agent_name}' to orchestrator")
            return True
        except Exception as e:
            self.logger.error(f"Failed to add agent '{agent_name}': {str(e)}")
            return False

    async def remove_agent(self, agent_name: str) -> bool:
        """
        Remove an agent from the orchestrator.

        Args:
            agent_name (str): Name of the agent to remove

        Returns:
            bool: True if agent was removed successfully
        """
        if agent_name in self.agents:
            agent = self.agents[agent_name]
            await agent.cleanup()
            del self.agents[agent_name]
            self.logger.info(f"Removed agent '{agent_name}' from orchestrator")
            return True
        else:
            self.logger.warning(f"Attempted to remove non-existent agent '{agent_name}'")
            return False

    async def execute_agent(
        self,
        agent_name: str,
        input_data: Any,
        **kwargs
    ) -> AgentResult:
        """
        Execute a specific agent by name.

        Args:
            agent_name (str): Name of the agent to execute
            input_data (Any): Input data for the agent
            **kwargs: Additional arguments for the agent execution

        Returns:
            AgentResult: Result of the agent execution

        Raises:
            ValueError: If the agent is not found
        """
        if agent_name not in self.agents:
            raise ValueError(f"Agent '{agent_name}' not found in orchestrator")

        agent = self.agents[agent_name]
        start_time = time.time()

        try:
            AgentLogger.log_execution_start(agent.name, f"execute_{agent_name}")
            result = await agent.execute(input_data, **kwargs)
            execution_time = time.time() - start_time
            result.execution_time = execution_time

            # Update result with execution time
            if hasattr(result, 'metadata'):
                result.metadata['execution_time'] = execution_time

            AgentLogger.log_execution_end(
                agent.name,
                f"execute_{agent_name}",
                result.is_success(),
                execution_time
            )

            # Record in workflow history
            self.workflow_history.append({
                "agent_name": agent_name,
                "input_data": input_data,
                "result": result,
                "timestamp": time.time()
            })

            return result
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Exception in agent '{agent_name}': {str(e)}"
            self.logger.error(error_msg)

            result = AgentResult.failure(
                error_message=error_msg,
                execution_time=execution_time
            )

            AgentLogger.log_execution_end(
                agent.name,
                f"execute_{agent_name}",
                False,
                execution_time
            )

            # Record in workflow history
            self.workflow_history.append({
                "agent_name": agent_name,
                "input_data": input_data,
                "result": result,
                "timestamp": time.time()
            })

            return result

    async def execute_workflow(
        self,
        workflow: List[Dict[str, Any]],
        initial_data: Any = None
    ) -> AgentResult:
        """
        Execute a sequence of agents as a workflow.

        Args:
            workflow (List[Dict[str, Any]]): List of agent execution steps.
                Each step should have 'agent_name' and optionally 'input_transformer' and 'condition'.
            initial_data (Any): Initial data to pass to the first agent

        Returns:
            AgentResult: Final result of the workflow
        """
        current_data = initial_data
        workflow_results = []

        start_time = time.time()

        try:
            for i, step in enumerate(workflow):
                agent_name = step.get("agent_name")
                if not agent_name:
                    raise ValueError(f"Step {i} missing required 'agent_name'")

                # Check condition if present
                condition = step.get("condition")
                if condition and not condition(current_data):
                    self.logger.info(f"Skipping agent '{agent_name}' due to condition")
                    continue

                # Transform input if transformer is present
                input_transformer = step.get("input_transformer")
                agent_input = input_transformer(current_data) if input_transformer else current_data

                # Execute agent
                self.logger.info(f"Executing step {i+1}/{len(workflow)}: agent '{agent_name}'")
                result = await self.execute_agent(agent_name, agent_input)
                workflow_results.append({
                    "step": i,
                    "agent_name": agent_name,
                    "result": result
                })

                # Stop workflow if agent failed (unless configured to continue)
                if result.is_failure() and not step.get("continue_on_failure", False):
                    self.logger.error(f"Workflow stopped at step {i+1} due to agent failure")
                    execution_time = time.time() - start_time
                    return AgentResult.failure(
                        error_message=f"Workflow failed at step {i+1} (agent '{agent_name}')",
                        data={
                            "failed_step": i+1,
                            "failed_agent": agent_name,
                            "intermediate_results": workflow_results
                        },
                        execution_time=execution_time
                    )

                # Transform output for next step if transformer is present
                output_transformer = step.get("output_transformer")
                current_data = output_transformer(result) if output_transformer else result

            execution_time = time.time() - start_time
            self.logger.info("Workflow completed successfully")

            return AgentResult.success(
                data={
                    "final_output": current_data,
                    "workflow_results": workflow_results
                },
                metadata={
                    "total_steps": len(workflow),
                    "execution_time": execution_time
                },
                execution_time=execution_time
            )
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Exception in workflow execution: {str(e)}"
            self.logger.error(error_msg)

            return AgentResult.failure(
                error_message=error_msg,
                data={"intermediate_results": workflow_results},
                execution_time=execution_time
            )

    async def execute_parallel_agents(
        self,
        agent_inputs: Dict[str, Any],
        **kwargs
    ) -> Dict[str, AgentResult]:
        """
        Execute multiple agents in parallel.

        Args:
            agent_inputs (Dict[str, Any]): Mapping of agent names to their input data
            **kwargs: Additional arguments for all agent executions

        Returns:
            Dict[str, AgentResult]: Results from all agents
        """
        tasks = []
        agent_names = []

        for agent_name, input_data in agent_inputs.items():
            if agent_name not in self.agents:
                raise ValueError(f"Agent '{agent_name}' not found in orchestrator")

            agent_names.append(agent_name)
            task = self.execute_agent(agent_name, input_data, **kwargs)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        result_dict = {}
        for agent_name, result in zip(agent_names, results):
            if isinstance(result, Exception):
                result_dict[agent_name] = AgentResult.failure(
                    error_message=str(result)
                )
            else:
                result_dict[agent_name] = result

        return result_dict

    def get_agent_info(self, agent_name: str) -> Dict[str, Any]:
        """
        Get information about a specific agent.

        Args:
            agent_name (str): Name of the agent

        Returns:
            Dict[str, Any]: Information about the agent

        Raises:
            ValueError: If the agent is not found
        """
        if agent_name not in self.agents:
            raise ValueError(f"Agent '{agent_name}' not found in orchestrator")

        return self.agents[agent_name].get_info()

    def get_all_agents_info(self) -> Dict[str, Dict[str, Any]]:
        """
        Get information about all agents managed by this orchestrator.

        Returns:
            Dict[str, Dict[str, Any]]: Information about all agents
        """
        return {name: agent.get_info() for name, agent in self.agents.items()}

    async def cleanup(self) -> None:
        """
        Clean up all agents managed by this orchestrator.
        """
        for agent_name, agent in self.agents.items():
            try:
                await agent.cleanup()
                self.logger.info(f"Cleaned up agent '{agent_name}'")
            except Exception as e:
                self.logger.error(f"Error cleaning up agent '{agent_name}': {str(e)}")

        self.agents.clear()
        self.workflow_history.clear()
        self.logger.info("Orchestrator cleanup completed")

    async def register_agents_from_config(self, agents_config: List[Dict[str, Any]]) -> Dict[str, bool]:
        results: Dict[str, bool] = {}
        for cfg in agents_config:
            name = cfg.get("name")
            agent_type = cfg.get("type")
            agent_config = cfg.get("config", {})
            if not name or not agent_type:
                results[str(cfg)] = False
                continue
            try:
                agent_instance = AgentFactory.create_agent(name, agent_type, agent_config)
                ok = await self.add_agent(name, agent_instance)
                results[name] = ok
            except Exception:
                results[name] = False
        return results

    def compose_workflow(self, steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        normalized = []
        for step in steps:
            agent_name = step.get("agent_name")
            if not agent_name:
                continue
            entry: Dict[str, Any] = {"agent_name": agent_name}
            if "input_transformer" in step:
                entry["input_transformer"] = step["input_transformer"]
            if "output_transformer" in step:
                entry["output_transformer"] = step["output_transformer"]
            if "condition" in step:
                entry["condition"] = step["condition"]
            if "continue_on_failure" in step:
                entry["continue_on_failure"] = step["continue_on_failure"]
            normalized.append(entry)
        return normalized