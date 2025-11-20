"""
Agent Logger - Standardized logging for all agents
"""
import logging
import sys
from typing import Optional
from datetime import datetime


class AgentLogger:
    """
    Standardized logger for all agents.
    Provides consistent logging format and levels across all agents.
    """

    _loggers = {}

    @classmethod
    def get_logger(cls, name: str, level: int = logging.INFO) -> logging.Logger:
        """
        Get a logger instance with the specified name.
        If the logger doesn't exist, it will be created.

        Args:
            name (str): Name of the logger
            level (int): Logging level (default: INFO)

        Returns:
            logging.Logger: Configured logger instance
        """
        if name in cls._loggers:
            return cls._loggers[name]

        # Create logger
        logger = logging.getLogger(name)
        logger.setLevel(level)

        # Prevent adding multiple handlers if logger already exists
        if logger.handlers:
            cls._loggers[name] = logger
            return logger

        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        # Create console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)

        # Add handler to logger
        logger.addHandler(console_handler)

        # Prevent propagation to root logger
        logger.propagate = False

        cls._loggers[name] = logger
        return logger

    @classmethod
    def set_level(cls, name: str, level: int) -> None:
        """
        Set the logging level for a specific logger.

        Args:
            name (str): Name of the logger
            level (int): Logging level
        """
        if name in cls._loggers:
            logger = cls._loggers[name]
            logger.setLevel(level)
            for handler in logger.handlers:
                handler.setLevel(level)

    @classmethod
    def log_execution_start(cls, agent_name: str, task_description: str) -> None:
        """
        Log the start of an agent execution.

        Args:
            agent_name (str): Name of the agent
            task_description (str): Description of the task being executed
        """
        logger = cls.get_logger("AgentExecution")
        logger.info(f"Starting execution of '{task_description}' by agent '{agent_name}'")

    @classmethod
    def log_execution_end(cls, agent_name: str, task_description: str, success: bool,
                         execution_time: Optional[float] = None) -> None:
        """
        Log the end of an agent execution.

        Args:
            agent_name (str): Name of the agent
            task_description (str): Description of the task that was executed
            success (bool): Whether the execution was successful
            execution_time (float, optional): Execution time in seconds
        """
        logger = cls.get_logger("AgentExecution")
        status = "SUCCESS" if success else "FAILURE"
        time_info = f" in {execution_time:.2f}s" if execution_time else ""
        logger.info(f"Completed execution of '{task_description}' by agent '{agent_name}' with status {status}{time_info}")