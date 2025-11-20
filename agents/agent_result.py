"""
Standard Agent Result Format
"""
from typing import Any, Dict, List, Optional
from enum import Enum
from datetime import datetime
import json


class AgentStatus(Enum):
    """Enumeration of possible agent execution statuses."""
    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL_SUCCESS = "partial_success"
    IN_PROGRESS = "in_progress"
    CANCELLED = "cancelled"


class AgentResult:
    """
    Standard result format for all agent executions.
    """

    def __init__(
        self,
        status: AgentStatus,
        data: Any = None,
        error_message: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        execution_time: Optional[float] = None
    ):
        """
        Initialize an AgentResult.

        Args:
            status (AgentStatus): The status of the agent execution
            data (Any, optional): The result data
            error_message (str, optional): Error message if execution failed
            metadata (Dict[str, Any], optional): Additional metadata
            execution_time (float, optional): Execution time in seconds
        """
        self.status = status
        self.data = data
        self.error_message = error_message
        self.metadata = metadata or {}
        self.execution_time = execution_time
        self.timestamp = datetime.now()

    def is_success(self) -> bool:
        """Check if the agent execution was successful."""
        return self.status == AgentStatus.SUCCESS

    def is_failure(self) -> bool:
        """Check if the agent execution failed."""
        return self.status == AgentStatus.FAILURE

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the result to a dictionary.

        Returns:
            Dict[str, Any]: Dictionary representation of the result
        """
        return {
            "status": self.status.value,
            "data": self.data,
            "error_message": self.error_message,
            "metadata": self.metadata,
            "execution_time": self.execution_time,
            "timestamp": self.timestamp.isoformat()
        }

    def to_json(self) -> str:
        """
        Convert the result to a JSON string.

        Returns:
            str: JSON representation of the result
        """
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def success(
        cls,
        data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        execution_time: Optional[float] = None
    ) -> 'AgentResult':
        """
        Create a success result.

        Args:
            data (Any, optional): The result data
            metadata (Dict[str, Any], optional): Additional metadata
            execution_time (float, optional): Execution time in seconds

        Returns:
            AgentResult: A success result
        """
        return cls(
            status=AgentStatus.SUCCESS,
            data=data,
            metadata=metadata,
            execution_time=execution_time
        )

    @classmethod
    def failure(
        cls,
        error_message: str,
        data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        execution_time: Optional[float] = None
    ) -> 'AgentResult':
        """
        Create a failure result.

        Args:
            error_message (str): Error message
            data (Any, optional): The result data (if any)
            metadata (Dict[str, Any], optional): Additional metadata
            execution_time (float, optional): Execution time in seconds

        Returns:
            AgentResult: A failure result
        """
        return cls(
            status=AgentStatus.FAILURE,
            data=data,
            error_message=error_message,
            metadata=metadata,
            execution_time=execution_time
        )

    @classmethod
    def partial_success(
        cls,
        data: Any = None,
        error_message: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        execution_time: Optional[float] = None
    ) -> 'AgentResult':
        """
        Create a partial success result.

        Args:
            data (Any, optional): The result data
            error_message (str, optional): Error message for partial failure
            metadata (Dict[str, Any], optional): Additional metadata
            execution_time (float, optional): Execution time in seconds

        Returns:
            AgentResult: A partial success result
        """
        return cls(
            status=AgentStatus.PARTIAL_SUCCESS,
            data=data,
            error_message=error_message,
            metadata=metadata,
            execution_time=execution_time
        )