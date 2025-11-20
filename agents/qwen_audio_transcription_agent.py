"""
Qwen Audio Transcription Agent
Wraps QwenAudioTranscriber to provide a composable Agent interface.
"""
from typing import Any, Dict, Optional, List
from .base_agent import BaseAgent
from .agent_result import AgentResult

 


class QwenAudioTranscriptionAgent(BaseAgent):
    input_schema = {"audio_urls": "List[str]"}
    output_schema = {"transcription_result": "dict", "success": "bool"}

    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        super().__init__(name, config or {})

    async def execute(self, input_data: Any, **kwargs) -> AgentResult:
        try:
            if not isinstance(input_data, dict) or not isinstance(input_data.get("audio_urls"), list):
                return AgentResult.failure(
                    error_message="audio_urls list is required",
                    metadata={"agent": self.name}
                )

            try:
                from agents.utils.audio_analysis_qwen import QwenAudioTranscriber as TranscriberClass
            except Exception as e:
                return AgentResult.failure(
                    error_message=f"audio transcription module import failed: {str(e)}",
                    metadata={"agent": self.name}
                )
            transcriber = TranscriberClass()
            result = transcriber.batch_transcribe_all(input_data["audio_urls"])

            if result.get("success"):
                return AgentResult.success(
                    data=result,
                    metadata={"agent": self.name}
                )
            else:
                return AgentResult.failure(
                    error_message=result.get("error", "audio transcription failed"),
                    data=result,
                    metadata={"agent": self.name}
                )
        except Exception as e:
            self.logger.error(f"Error in audio transcription agent execution: {str(e)}")
            return AgentResult.failure(
                error_message=f"Failed to transcribe audio: {str(e)}",
                metadata={"agent": self.name}
            )