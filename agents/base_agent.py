"""
Base Agent Class and Interface Standards
"""
import abc
import asyncio
from typing import Any, Dict, List, Optional, Union
from .agent_result import AgentResult
from .agent_logger import AgentLogger


class BaseAgent(abc.ABC):
    """
    Abstract base class for all agents.
    Defines the standard interface that all agents must implement.
    """

    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the agent with a name and optional configuration.

        Args:
            name (str): The name of the agent
            config (Dict[str, Any], optional): Configuration parameters for the agent
        """
        self.name = name
        self.config = config or {}
        self.logger = AgentLogger.get_logger(self.__class__.__name__)
        self.is_initialized = False

    async def initialize(self) -> bool:
        """
        Initialize the agent. This method should be called before executing any tasks.

        Returns:
            bool: True if initialization was successful, False otherwise
        """
        try:
            self.is_initialized = True
            self.logger.info(f"Agent {self.name} initialized successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize agent {self.name}: {str(e)}")
            return False

    @abc.abstractmethod
    async def execute(self, input_data: Any, **kwargs) -> AgentResult:
        """
        Execute the agent's main task with the provided input data.

        Args:
            input_data (Any): The input data for the agent to process
            **kwargs: Additional arguments for the execution

        Returns:
            AgentResult: The result of the agent's execution
        """
        pass

    async def cleanup(self) -> None:
        """
        Clean up any resources used by the agent.
        """
        self.logger.info(f"Cleaning up agent {self.name}")
        self.is_initialized = False

    def get_info(self) -> Dict[str, Any]:
        """
        Get information about the agent.

        Returns:
            Dict[str, Any]: Information about the agent including name, type, and config
        """
        return {
            "name": self.name,
            "type": self.__class__.__name__,
            "config": self.config,
            "is_initialized": self.is_initialized
        }

    def update_config(self, new_config: Dict[str, Any]) -> None:
        """
        Update the agent's configuration.

        Args:
            new_config (Dict[str, Any]): New configuration parameters
        """
        self.config.update(new_config)
        self.logger.info(f"Updated configuration for agent {self.name}")