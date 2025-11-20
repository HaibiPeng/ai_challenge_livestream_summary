"""
Qwen Video Analysis Agent
Wraps QwenVideoAnalyzer to provide a composable Agent interface.
"""
from typing import Any, Dict, Optional
from .base_agent import BaseAgent
from .agent_result import AgentResult




class QwenVideoAnalysisAgent(BaseAgent):
    input_schema = {"video_url": "str", "fps": "float(optional)"}
    output_schema = {"result": "dict", "success": "bool"}

    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        super().__init__(name, config or {})
        self.fps = (config or {}).get("fps", 2.0)

    async def execute(self, input_data: Any, **kwargs) -> AgentResult:
        try:
            if not isinstance(input_data, dict) or not input_data.get("video_url"):
                return AgentResult.failure(
                    error_message="video_url is required",
                    metadata={"agent": self.name}
                )

            try:
                from agents.utils.video_analysis_qwen import QwenVideoAnalyzer as AnalyzerClass
            except Exception as e:
                return AgentResult.failure(
                    error_message=f"video analysis module import failed: {str(e)}",
                    metadata={"agent": self.name}
                )
            fps = kwargs.get("fps", self.fps)
            analyzer = AnalyzerClass(fps=fps)
            result = analyzer.analyze_video_content(input_data["video_url"])

            if result.get("success"):
                return AgentResult.success(
                    data={
                        "video_url": result.get("video_url"),
                        "raw_response_text": result.get("raw_response_text"),
                        "result_file": result.get("result_file"),
                        "analysis_time": result.get("analysis_time"),
                        "processing_duration": result.get("processing_duration")
                    },
                    metadata={"agent": self.name, "fps": fps}
                )
            else:
                return AgentResult.failure(
                    error_message=result.get("error", "video analysis failed"),
                    data=result,
                    metadata={"agent": self.name, "fps": fps}
                )
        except Exception as e:
            self.logger.error(f"Error in video analysis agent execution: {str(e)}")
            return AgentResult.failure(
                error_message=f"Failed to analyze video: {str(e)}",
                metadata={"agent": self.name}
            )