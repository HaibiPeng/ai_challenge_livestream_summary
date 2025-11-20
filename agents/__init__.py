"""
Agent Framework Package
"""
from .base_agent import BaseAgent
from .agent_result import AgentResult, AgentStatus
from .agent_logger import AgentLogger
from .agent_factory import AgentFactory
from .agent_orchestrator import AgentOrchestrator
from .custom_prompt_summary_agent import CustomPromptSummaryAgent
from .report_templates import JSON_TEMPLATE, MARKDOWN_TEMPLATE, TEXT_TEMPLATE
from .optimized_video_processor import OptimizedVideoProcessor
from .qwen_video_analysis_agent import QwenVideoAnalysisAgent
from .qwen_audio_transcription_agent import QwenAudioTranscriptionAgent
from .download_agent import DownloadAgent

__all__ = [
    "BaseAgent",
    "AgentResult",
    "AgentStatus",
    "AgentLogger",
    "AgentFactory",
    "AgentOrchestrator",
    "CustomPromptSummaryAgent",
    "OptimizedVideoProcessor",
    "QwenVideoAnalysisAgent",
    "QwenAudioTranscriptionAgent",
    "DownloadAgent",
    "JSON_TEMPLATE",
    "MARKDOWN_TEMPLATE",
    "TEXT_TEMPLATE"
]