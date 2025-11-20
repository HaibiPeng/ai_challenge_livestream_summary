"""
Agent Factory - Creates and manages agent instances
"""
from typing import Any, Dict, Optional, Type, Union
from .base_agent import BaseAgent
from .agent_logger import AgentLogger
import importlib
import inspect


class AgentFactory:
    """
    Factory class for creating and managing agent instances.
    """

    _agent_registry = {}
    _logger = AgentLogger.get_logger("AgentFactory")

    @classmethod
    def register_agent(cls, name: str, agent_class: Type[BaseAgent]) -> None:
        """
        Register an agent class with the factory.

        Args:
            name (str): Name to register the agent under
            agent_class (Type[BaseAgent]): The agent class to register
        """
        if not inspect.isclass(agent_class) or not issubclass(agent_class, BaseAgent):
            raise ValueError("agent_class must be a subclass of BaseAgent")

        cls._agent_registry[name] = agent_class
        cls._logger.info(f"Registered agent '{name}' with class {agent_class.__name__}")

    @classmethod
    def create_agent(cls, name: str, agent_type: str, config: Optional[Dict[str, Any]] = None) -> BaseAgent:
        """
        Create an agent instance.

        Args:
            name (str): Name for the agent instance
            agent_type (str): Type of agent to create (must be registered)
            config (Dict[str, Any], optional): Configuration for the agent

        Returns:
            BaseAgent: Created agent instance

        Raises:
            ValueError: If the agent type is not registered
        """
        if agent_type not in cls._agent_registry:
            raise ValueError(f"Agent type '{agent_type}' is not registered. Available types: {list(cls._agent_registry.keys())}")

        agent_class = cls._agent_registry[agent_type]
        agent = agent_class(name, config)
        cls._logger.info(f"Created agent '{name}' of type '{agent_type}'")
        return agent

    @classmethod
    def register_agents_from_module(cls, module_name: str) -> None:
        """
        Register all agent classes from a module.

        Args:
            module_name (str): Name of the module to import agents from
        """
        try:
            module = importlib.import_module(module_name)
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, BaseAgent) and obj != BaseAgent:
                    cls.register_agent(name, obj)
                    cls._logger.info(f"Registered agent class '{name}' from module '{module_name}'")
        except ImportError as e:
            cls._logger.error(f"Failed to import module '{module_name}': {str(e)}")
            raise

    @classmethod
    def get_registered_agents(cls) -> Dict[str, Type[BaseAgent]]:
        """
        Get all registered agent types.

        Returns:
            Dict[str, Type[BaseAgent]]: Dictionary of registered agent types
        """
        return cls._agent_registry.copy()

    @classmethod
    def unregister_agent(cls, name: str) -> None:
        """
        Unregister an agent type.

        Args:
            name (str): Name of the agent type to unregister
        """
        if name in cls._agent_registry:
            del cls._agent_registry[name]
            cls._logger.info(f"Unregistered agent type '{name}'")
        else:
            cls._logger.warning(f"Attempted to unregister non-existent agent type '{name}'")