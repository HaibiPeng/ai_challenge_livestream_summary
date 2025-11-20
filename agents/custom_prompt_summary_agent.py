"""
Custom Prompt Summary Agent - Integrates audio and video analysis results to generate comprehensive reports
with support for custom prompt requirements
"""
import asyncio
import json
import os
import re
from typing import Any, Dict, List, Optional
from datetime import datetime
from pathlib import Path
import dashscope
from dotenv import load_dotenv

from .base_agent import BaseAgent
from .agent_result import AgentResult, AgentStatus
from .report_templates import JSON_TEMPLATE, MARKDOWN_TEMPLATE, TEXT_TEMPLATE


class CustomPromptSummaryAgent(BaseAgent):
    """
    Agent that integrates audio and video analysis results to generate comprehensive reports.
    Supports multiple output formats including JSON, Markdown, and TXT.
    Additionally supports custom prompt requirements for report generation.
    """

    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Custom Prompt Summary Agent.

        Args:
            name (str): The name of the agent
            config (Dict[str, Any], optional): Configuration parameters for the agent
        """
        super().__init__(name, config or {})
        self.output_formats = (config or {}).get("output_formats", ["json", "markdown", "txt"])
        self.output_dir = (config or {}).get("output_dir", "summary_reports")

    async def execute(self, input_data: Any, **kwargs) -> AgentResult:
        """
        Execute the summary generation task with the provided audio and video analysis data.

        Args:
            input_data (Any): Dictionary containing audio_analysis and video_analysis data
            **kwargs: Additional arguments including output_format, output_path, and custom_prompt

        Returns:
            AgentResult: The result of the summary generation execution
        """
        try:
            load_dotenv()
            
            # Validate input data
            if not isinstance(input_data, dict):
                return AgentResult.failure(
                    error_message="Input data must be a dictionary containing audio_analysis and video_analysis data",
                    metadata={"agent": self.name}
                )

            audio_analysis = input_data.get("audio_analysis")
            video_analysis = input_data.get("video_analysis")

            if not audio_analysis or not video_analysis:
                return AgentResult.failure(
                    error_message="Both audio_analysis and video_analysis data are required",
                    metadata={"agent": self.name}
                )

            # Extract information from analysis results
            report_data = self._extract_report_data(audio_analysis, video_analysis)
            report_data = self._redact_person_names(report_data)
            primary_lang = self._decide_output_language(audio_analysis, video_analysis)

            # Generate report in requested format
            output_format = kwargs.get("output_format", "markdown")
            output_path = kwargs.get("output_path")
            custom_prompt = kwargs.get("custom_prompt")

            if output_format not in ["json", "markdown", "txt"]:
                return AgentResult.failure(
                    error_message=f"Unsupported output format: {output_format}. Supported formats: json, markdown, txt",
                    metadata={"agent": self.name}
                )

            # Apply custom prompt if provided
            if custom_prompt:
                report_data = self._apply_custom_prompt(report_data, custom_prompt)

            report_content = self._generate_report(report_data, output_format)

            base_dir = Path(self.output_dir)
            base_dir.mkdir(parents=True, exist_ok=True)

            zh_path = None
            en_path = None
            topic = self._select_topic_for_slug(report_data)
            topic_en = self._translate_text(topic) if topic else "video-analysis"
            slug = self._slugify_en(topic_en)

            if primary_lang == "en":
                en_content = self._translate_text(report_content)
                if output_path:
                    en_base = Path(output_path)
                    en_stem = en_base if en_base.suffix == "" else en_base.with_suffix("")
                    en_path = self._save_report(en_content, str(en_stem) + "_en", output_format)
                else:
                    en_path = self._save_report(en_content, str(base_dir / f"{slug}_en"), output_format)
                return AgentResult.success(
                    data={
                        "report_content_en": en_content,
                        "report_data": report_data,
                        "file_path_en": en_path,
                        "format": output_format
                    },
                    metadata={
                        "agent": self.name,
                        "output_format": output_format,
                        "file_path_en": en_path,
                        "primary_language": "en"
                    }
                )
            else:
                if output_path:
                    zh_path = self._save_report(report_content, output_path, output_format)
                else:
                    zh_path = self._save_report(report_content, str(base_dir / f"{slug}_zh"), output_format)
                en_content = self._translate_text(report_content)
                en_path = self._save_report(en_content, str(base_dir / f"{slug}_en"), output_format)
                return AgentResult.success(
                    data={
                        "report_content": report_content,
                        "report_content_en": en_content,
                        "report_data": report_data,
                        "file_path": zh_path,
                        "file_path_en": en_path,
                        "format": output_format
                    },
                    metadata={
                        "agent": self.name,
                        "output_format": output_format,
                        "file_path": zh_path,
                        "file_path_en": en_path,
                        "primary_language": "zh"
                    }
                )

        except Exception as e:
            self.logger.error(f"Error in custom prompt summary agent execution: {str(e)}")
            return AgentResult.failure(
                error_message=f"Failed to generate summary report: {str(e)}",
                metadata={"agent": self.name}
            )

    def _extract_report_data(self, audio_analysis: Dict[str, Any], video_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract and structure data from audio and video analysis results.

        Args:
            audio_analysis (Dict[str, Any]): Audio analysis results
            video_analysis (Dict[str, Any]): Video analysis results

        Returns:
            Dict[str, Any]: Structured report data
        """
        # Initialize report data with template
        report_data = JSON_TEMPLATE.copy()

        # Update report metadata
        report_data["report_metadata"]["generated_time"] = datetime.now().isoformat()
        report_data["report_metadata"]["video_id"] = video_analysis.get("metadata", {}).get("video_url", "unknown")

        # Extract video information (this would come from actual video metadata in a real implementation)
        report_data["video_info"]["duration"] = "未知"
        report_data["video_info"]["resolution"] = "未知"
        report_data["video_info"]["file_size"] = "未知"
        report_data["video_info"]["format"] = "未知"

        # Extract audio analysis data
        if isinstance(audio_analysis, dict):
            # Handle different audio analysis result structures
            if "transcription_result" in audio_analysis:
                # Batch transcription result format
                transcription_data = audio_analysis.get("transcription_result", {})
                if isinstance(transcription_data, dict) and "transcripts" in transcription_data:
                    transcripts = transcription_data["transcripts"]
                    # Combine all transcripts for summary
                    all_text = "\n".join([t.get("text", "") for t in transcripts if isinstance(t, dict)])
                    report_data["audio_analysis"]["transcription_summary"] = all_text[:500] + "..." if len(all_text) > 500 else all_text

                    # Extract key points (simplified implementation)
                    sentences = all_text.split(".")
                    report_data["audio_analysis"]["key_points"] = [s.strip() + "." for s in sentences[:5] if s.strip()]
            elif "result" in audio_analysis:
                # Single transcription result format
                result_data = audio_analysis.get("result", {})
                # Try to extract transcription text from various possible structures
                if isinstance(result_data, dict):
                    if "text" in result_data:
                        report_data["audio_analysis"]["transcription_summary"] = result_data["text"][:500] + "..." if len(result_data["text"]) > 500 else result_data["text"]
                    elif "transcription" in result_data:
                        report_data["audio_analysis"]["transcription_summary"] = result_data["transcription"][:500] + "..." if len(result_data["transcription"]) > 500 else result_data["transcription"]

            # Extract speakers if available
            if "speakers" in audio_analysis:
                report_data["audio_analysis"]["speakers"] = audio_analysis["speakers"]
            elif "result" in audio_analysis and isinstance(audio_analysis["result"], dict):
                if "speakers" in audio_analysis["result"]:
                    report_data["audio_analysis"]["speakers"] = audio_analysis["result"]["speakers"]

            # Extract quality metrics if available
            if "extraction_quality" in audio_analysis:
                quality_data = audio_analysis["extraction_quality"]
                if isinstance(quality_data, dict):
                    report_data["audio_analysis"]["transcription_quality"] = quality_data.get("confidence_score", 0.0)
            elif "result" in audio_analysis and isinstance(audio_analysis["result"], dict):
                if "extraction_quality" in audio_analysis["result"]:
                    quality_data = audio_analysis["result"]["extraction_quality"]
                    if isinstance(quality_data, dict):
                        report_data["audio_analysis"]["transcription_quality"] = quality_data.get("confidence_score", 0.0)

        # Extract video analysis data
        if isinstance(video_analysis, dict):
            # Handle different video analysis result structures
            result_data = video_analysis.get("result", video_analysis)

            if isinstance(result_data, dict):
                # Extract content summary
                if "content_summary" in result_data:
                    content_summary = result_data["content_summary"]
                    if isinstance(content_summary, dict):
                        # Extract main topics
                        if "topics_list" in content_summary:
                            report_data["video_analysis"]["main_topics"] = content_summary["topics_list"]
                        elif "main_topics" in content_summary:
                            report_data["video_analysis"]["main_topics"] = content_summary["main_topics"]

                        # Extract speakers
                        if "speakers_list" in content_summary:
                            report_data["video_analysis"]["speakers"] = {"speakers": content_summary["speakers_list"]}
                        elif "speakers" in content_summary:
                            report_data["video_analysis"]["speakers"] = content_summary["speakers"]

                        # Extract chapters
                        if "chapters_list" in content_summary:
                            report_data["video_analysis"]["chapters"] = {"chapters": content_summary["chapters_list"]}
                        elif "chapters" in content_summary:
                            report_data["video_analysis"]["chapters"] = content_summary["chapters"]

                # Extract timeline analysis for content summary
                if "timeline_analysis" in result_data:
                    timeline_data = result_data["timeline_analysis"]
                    if isinstance(timeline_data, list) and len(timeline_data) > 0:
                        # Combine content from timeline analysis
                        all_content = []
                        for item in timeline_data:
                            if isinstance(item, dict) and "ppt_content" in item:
                                ppt_content = item["ppt_content"]
                                if isinstance(ppt_content, dict):
                                    if "all_text_content" in ppt_content:
                                        all_content.append(ppt_content["all_text_content"])
                                    elif "structured_content" in ppt_content:
                                        structured = ppt_content["structured_content"]
                                        if isinstance(structured, dict):
                                            content_parts = []
                                            if "headings" in structured:
                                                content_parts.extend(structured["headings"])
                                            if "body_text" in structured:
                                                content_parts.extend(structured["body_text"])
                                            if "bullet_points" in structured:
                                                content_parts.extend(structured["bullet_points"])
                                            all_content.extend(content_parts)

                        if all_content:
                            combined_content = "\n".join(all_content)
                            report_data["video_analysis"]["content_summary"] = combined_content[:1000] + "..." if len(combined_content) > 1000 else combined_content

                # Extract visual elements
                timeline_data = result_data.get("timeline_analysis", [])
                if isinstance(timeline_data, list):
                    charts = []
                    images = []
                    tables = []

                    for item in timeline_data:
                        if isinstance(item, dict) and "ppt_content" in item:
                            ppt_content = item["ppt_content"]
                            if isinstance(ppt_content, dict) and "visual_elements" in ppt_content:
                                visual_elements = ppt_content["visual_elements"]
                                if isinstance(visual_elements, dict):
                                    if visual_elements.get("has_charts") and "chart_details" in visual_elements:
                                        charts.append(visual_elements["chart_details"])
                                    if visual_elements.get("has_images") and "image_descriptions" in visual_elements:
                                        images.append(visual_elements["image_descriptions"])
                                    if visual_elements.get("has_tables") and "table_content" in visual_elements:
                                        tables.append(visual_elements["table_content"])

                    report_data["video_analysis"]["visual_elements"]["charts"] = charts[:5]  # Limit to first 5
                    report_data["video_analysis"]["visual_elements"]["images"] = images[:5]  # Limit to first 5
                    report_data["video_analysis"]["visual_elements"]["tables"] = tables[:5]  # Limit to first 5

        if isinstance(video_analysis, str) or video_analysis.get("raw_response_text"):
            raw_text = video_analysis if isinstance(video_analysis, str) else video_analysis.get("raw_response_text", "")
            report_data["video_analysis"]["content_summary"] = raw_text[:2000] if raw_text else ""
            if not report_data["video_analysis"]["main_topics"]:
                topics = []
                for line in (raw_text or "").splitlines():
                    s = line.strip()
                    if len(s) > 10 and len(topics) < 5:
                        topics.append(s[:60])
                report_data["video_analysis"]["main_topics"] = topics

        audio_summary = report_data["audio_analysis"]["transcription_summary"]
        video_summary = report_data["video_analysis"]["content_summary"]
        report_data["key_insights"]["combined_summary"] = f"音频内容摘要: {audio_summary[:200]}...\n\n视频内容摘要: {video_summary[:200]}..." if audio_summary and video_summary else "无法生成综合摘要"

        # Extract key points from both analyses
        audio_key_points = report_data["audio_analysis"]["key_points"]
        video_main_topics = report_data["video_analysis"]["main_topics"]

        combined_key_points = audio_key_points[:3] + [f"视频主题: {topic}" for topic in video_main_topics[:3]]
        report_data["key_insights"]["key_points"] = combined_key_points

        # Generate simple recommendations
        recommendations = []
        if report_data["audio_analysis"]["transcription_quality"] < 0.7:
            recommendations.append("音频转录质量较低，建议重新处理或使用更高保真度的音频源")

        if len(video_main_topics) == 0:
            recommendations.append("未检测到明确的视频主题，建议检查视频内容质量")

        recommendations.append("建议结合完整的音频转录和视频内容进行深入分析")
        report_data["key_insights"]["recommendations"] = recommendations

        return report_data

    def _select_topic_for_slug(self, report_data: Dict[str, Any]) -> str:
        if report_data.get("video_analysis", {}).get("main_topics"):
            return str(report_data["video_analysis"]["main_topics"][0])
        title = report_data.get("report_metadata", {}).get("video_title")
        if title:
            return str(title)
        return str(report_data.get("report_metadata", {}).get("video_id", "video-analysis"))

    def _slugify_en(self, text: str) -> str:
        s = re.sub(r"[^A-Za-z0-9]+", "-", text.strip())
        s = re.sub(r"-+", "-", s).strip("-")
        return s.lower() or "video-analysis"

    def _translate_text(self, text: str) -> str:
        try:
            api_key = os.getenv("DASHSCOPE_API_KEY")
            if not api_key:
                return text
            dashscope.api_key = api_key
            resp = dashscope.Generation.call(model="qwen3-max", prompt=f"Translate to English:\n\n{text}")
            if hasattr(resp, "output") and resp.output and getattr(resp.output, "text", None):
                return resp.output.text
            return text
        except Exception:
            return text

    def _is_english_text(self, text: str) -> bool:
        if not text:
            return False
        non_ascii = sum(1 for ch in text if ord(ch) > 127)
        chinese = sum(1 for ch in text if '\u4e00' <= ch <= '\u9fff')
        total = len(text)
        if total == 0:
            return False
        return chinese / max(1, total) < 0.05 and non_ascii / max(1, total) < 0.3

    def _decide_output_language(self, audio_analysis: Dict[str, Any], video_analysis: Any) -> str:
        audio_text = ""
        if isinstance(audio_analysis, dict):
            if "transcription_summary" in audio_analysis:
                audio_text = str(audio_analysis.get("transcription_summary", ""))
            elif "result" in audio_analysis and isinstance(audio_analysis["result"], dict):
                if "text" in audio_analysis["result"]:
                    audio_text = str(audio_analysis["result"].get("text", ""))
        video_text = ""
        if isinstance(video_analysis, str):
            video_text = video_analysis
        elif isinstance(video_analysis, dict):
            if "raw_response_text" in video_analysis:
                video_text = str(video_analysis.get("raw_response_text", ""))
            else:
                vres = video_analysis.get("result")
                if isinstance(vres, dict):
                    video_text = str(vres.get("content_summary", ""))
        audio_en = self._is_english_text(audio_text)
        video_en = self._is_english_text(video_text)
        return "en" if audio_en and video_en else "zh"

    def _collect_names(self, report_data: Dict[str, Any]) -> List[str]:
        names = []
        a = report_data.get("audio_analysis", {})
        v = report_data.get("video_analysis", {})
        if isinstance(a.get("speakers"), list):
            names.extend([str(x) for x in a.get("speakers", []) if x])
        if isinstance(v.get("speakers"), dict):
            names.extend([str(x) for x in v.get("speakers", {}).keys() if x])
        return list({n for n in names if n})

    def _redact_person_names(self, report_data: Dict[str, Any]) -> Dict[str, Any]:
        names = self._collect_names(report_data)
        if not names:
            return report_data
        patterns = [re.escape(n) for n in names if n]
        if not patterns:
            return report_data
        rx = re.compile(r"(" + r"|".join(patterns) + r")")
        def redact_text(s: Any) -> Any:
            if isinstance(s, str):
                return rx.sub("", s)
            if isinstance(s, list):
                return [redact_text(x) for x in s]
            if isinstance(s, dict):
                return {k: redact_text(v) for k, v in s.items()}
            return s
        return redact_text(report_data)

    def _apply_custom_prompt(self, report_data: Dict[str, Any], custom_prompt: str) -> Dict[str, Any]:
        """
        Apply custom prompt requirements to the report data.

        Args:
            report_data (Dict[str, Any]): Original report data
            custom_prompt (str): Custom prompt with requirements for report generation

        Returns:
            Dict[str, Any]: Modified report data based on custom prompt
        """
        # Parse custom prompt for specific instructions
        # This is a simplified implementation - in a real scenario, you might use an LLM to interpret the prompt

        # Example: Look for keywords in the custom prompt
        if "重点关注技术细节" in custom_prompt or "technical details" in custom_prompt.lower():
            # Emphasize technical aspects
            report_data["report_metadata"]["report_title"] = "音视频技术分析详细报告"
            if report_data["video_analysis"]["main_topics"]:
                report_data["video_analysis"]["main_topics"] = [f"[技术] {topic}" for topic in report_data["video_analysis"]["main_topics"]]

        if "重点关注业务价值" in custom_prompt or "business value" in custom_prompt.lower():
            # Emphasize business aspects
            report_data["report_metadata"]["report_title"] = "音视频业务价值分析报告"
            # Add business-focused recommendations
            report_data["key_insights"]["recommendations"].append("建议从业务价值角度进一步分析内容")

        if "简洁版" in custom_prompt or "concise" in custom_prompt.lower():
            # Create a more concise report
            report_data["report_metadata"]["report_title"] = "音视频分析简报"
            # Limit key points
            report_data["key_insights"]["key_points"] = report_data["key_insights"]["key_points"][:2]

        if "执行摘要" in custom_prompt or "executive summary" in custom_prompt.lower():
            # Create executive summary format
            report_data["report_metadata"]["report_title"] = "音视频分析执行摘要"
            # Focus on high-level insights
            report_data["key_insights"]["key_points"] = ["关键洞察已根据执行摘要要求优化"]

        # Add custom prompt to report metadata
        report_data["report_metadata"]["custom_prompt"] = custom_prompt

        return report_data

    def _generate_report(self, report_data: Dict[str, Any], format_type: str) -> str:
        """
        Generate report in the specified format.

        Args:
            report_data (Dict[str, Any]): Structured report data
            format_type (str): Output format (json, markdown, txt)

        Returns:
            str: Generated report content
        """
        if format_type == "json":
            return json.dumps(report_data, ensure_ascii=False, indent=2)

        elif format_type == "markdown":
            # Format data for markdown
            metadata = report_data["report_metadata"]
            video_info = report_data["video_info"]
            audio_analysis = report_data["audio_analysis"]
            video_analysis = report_data["video_analysis"]
            key_insights = report_data["key_insights"]

            # Format lists as markdown
            key_points_md = "\n".join([f"- {point}" for point in audio_analysis["key_points"]]) if audio_analysis["key_points"] else "无"
            speakers_md = "\n".join([f"- {speaker}" for speaker in audio_analysis["speakers"]]) if audio_analysis["speakers"] else "未识别到演讲者"
            main_topics_md = "\n".join([f"- {topic}" for topic in video_analysis["main_topics"]]) if video_analysis["main_topics"] else "无"

            # Format speakers info
            speakers_info_md = "无详细信息"
            if video_analysis["speakers"] and isinstance(video_analysis["speakers"], dict):
                if "speakers" in video_analysis["speakers"]:
                    speakers_info_md = "\n".join([f"- {speaker}" for speaker in video_analysis["speakers"]["speakers"]])
                else:
                    speakers_info_md = "\n".join([f"- {speaker}" for speaker in video_analysis["speakers"].keys()])

            # Format chapters
            chapters_md = "无章节信息"
            if video_analysis["chapters"] and isinstance(video_analysis["chapters"], dict):
                if "chapters" in video_analysis["chapters"]:
                    chapters_md = "\n".join([f"- {chapter}" for chapter in video_analysis["chapters"]["chapters"]])
                else:
                    chapters_md = "\n".join([f"- {chapter}" for chapter in video_analysis["chapters"].keys()])

            # Format visual elements
            charts_md = "\n".join([f"- {chart}" for chart in video_analysis["visual_elements"]["charts"]]) if video_analysis["visual_elements"]["charts"] else "无图表"
            images_md = "\n".join([f"- {image}" for image in video_analysis["visual_elements"]["images"]]) if video_analysis["visual_elements"]["images"] else "无图像"
            tables_md = "\n".join([f"- {table}" for table in video_analysis["visual_elements"]["tables"]]) if video_analysis["visual_elements"]["tables"] else "无表格"

            # Format insights
            insights_key_points_md = "\n".join([f"- {point}" for point in key_insights["key_points"]]) if key_insights["key_points"] else "无"
            recommendations_md = "\n".join([f"- {rec}" for rec in key_insights["recommendations"]]) if key_insights["recommendations"] else "无"

            return MARKDOWN_TEMPLATE.format(
                report_title=metadata.get("report_title", "音视频分析综合报告"),
                generated_time=metadata.get("generated_time", ""),
                video_id=metadata.get("video_id", ""),
                video_title=metadata.get("video_title", ""),
                duration=video_info.get("duration", ""),
                resolution=video_info.get("resolution", ""),
                file_size=video_info.get("file_size", ""),
                format=video_info.get("format", ""),
                transcription_summary=audio_analysis.get("transcription_summary", "无"),
                key_points_md=key_points_md,
                speakers_md=speakers_md,
                transcription_quality=audio_analysis.get("transcription_quality", 0.0),
                content_summary=video_analysis.get("content_summary", "无"),
                main_topics_md=main_topics_md,
                speakers_info_md=speakers_info_md,
                chapters_md=chapters_md,
                charts_md=charts_md,
                images_md=images_md,
                tables_md=tables_md,
                combined_summary=key_insights.get("combined_summary", "无"),
                insights_key_points_md=insights_key_points_md,
                recommendations_md=recommendations_md
            )

        elif format_type == "txt":
            # Format data for text
            metadata = report_data["report_metadata"]
            video_info = report_data["video_info"]
            audio_analysis = report_data["audio_analysis"]
            video_analysis = report_data["video_analysis"]
            key_insights = report_data["key_insights"]

            # Format lists as text
            key_points_text = "\n".join([f"  • {point}" for point in audio_analysis["key_points"]]) if audio_analysis["key_points"] else "无"
            speakers_text = "\n".join([f"  • {speaker}" for speaker in audio_analysis["speakers"]]) if audio_analysis["speakers"] else "未识别到演讲者"
            main_topics_text = "\n".join([f"  • {topic}" for topic in video_analysis["main_topics"]]) if video_analysis["main_topics"] else "无"

            # Format speakers info
            speakers_info_text = "无详细信息"
            if video_analysis["speakers"] and isinstance(video_analysis["speakers"], dict):
                if "speakers" in video_analysis["speakers"]:
                    speakers_info_text = "\n".join([f"  • {speaker}" for speaker in video_analysis["speakers"]["speakers"]])
                else:
                    speakers_info_text = "\n".join([f"  • {speaker}" for speaker in video_analysis["speakers"].keys()])

            # Format chapters
            chapters_text = "无章节信息"
            if video_analysis["chapters"] and isinstance(video_analysis["chapters"], dict):
                if "chapters" in video_analysis["chapters"]:
                    chapters_text = "\n".join([f"  • {chapter}" for chapter in video_analysis["chapters"]["chapters"]])
                else:
                    chapters_text = "\n".join([f"  • {chapter}" for chapter in video_analysis["chapters"].keys()])

            # Format visual elements
            charts_text = "\n".join([f"  • {chart}" for chart in video_analysis["visual_elements"]["charts"]]) if video_analysis["visual_elements"]["charts"] else "无图表"
            images_text = "\n".join([f"  • {image}" for image in video_analysis["visual_elements"]["images"]]) if video_analysis["visual_elements"]["images"] else "无图像"
            tables_text = "\n".join([f"  • {table}" for table in video_analysis["visual_elements"]["tables"]]) if video_analysis["visual_elements"]["tables"] else "无表格"

            # Format insights
            insights_key_points_text = "\n".join([f"  • {point}" for point in key_insights["key_points"]]) if key_insights["key_points"] else "无"
            recommendations_text = "\n".join([f"  • {rec}" for rec in key_insights["recommendations"]]) if key_insights["recommendations"] else "无"

            return TEXT_TEMPLATE.format(
                report_title=metadata.get("report_title", "音视频分析综合报告"),
                generated_time=metadata.get("generated_time", ""),
                video_id=metadata.get("video_id", ""),
                video_title=metadata.get("video_title", ""),
                duration=video_info.get("duration", ""),
                resolution=video_info.get("resolution", ""),
                file_size=video_info.get("file_size", ""),
                format=video_info.get("format", ""),
                transcription_summary=audio_analysis.get("transcription_summary", "无"),
                key_points_text=key_points_text,
                speakers_text=speakers_text,
                transcription_quality=audio_analysis.get("transcription_quality", 0.0),
                content_summary=video_analysis.get("content_summary", "无"),
                main_topics_text=main_topics_text,
                speakers_info_text=speakers_info_text,
                chapters_text=chapters_text,
                charts_text=charts_text,
                images_text=images_text,
                tables_text=tables_text,
                combined_summary=key_insights.get("combined_summary", "无"),
                insights_key_points_text=insights_key_points_text,
                recommendations_text=recommendations_text
            )

        else:
            raise ValueError(f"Unsupported format type: {format_type}")

    def _save_report(self, report_content: str, output_path: str, format_type: str) -> str:
        """
        Save report content to a file.

        Args:
            report_content (str): Report content to save
            output_path (str): Output file path
            format_type (str): Format type for file extension

        Returns:
            str: Path to the saved file
        """
        # Ensure output directory exists
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        # Add appropriate extension if not provided
        if not output_path.endswith(f".{format_type}"):
            output_path = f"{output_path}.{format_type}"

        # Write content to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_content)

        self.logger.info(f"Report saved to: {output_path}")
        return output_path

    async def initialize(self) -> bool:
        """
        Initialize the custom prompt summary agent.

        Returns:
            bool: True if initialization was successful, False otherwise
        """
        try:
            # Ensure output directory exists
            Path(self.output_dir).mkdir(parents=True, exist_ok=True)
            return await super().initialize()
        except Exception as e:
            self.logger.error(f"Failed to initialize custom prompt summary agent: {str(e)}")
            return False