"""
Optimized Video Processor Agent
Automatically detects whether conversion and splitting are needed, and performs both operations simultaneously when required.
"""
import asyncio
import json
import os
import subprocess
import math
import sys
from typing import Any, Dict, List, Optional, Union
from pathlib import Path
from .base_agent import BaseAgent
from .agent_result import AgentResult, AgentStatus
from .agent_logger import AgentLogger


class OptimizedVideoProcessor(BaseAgent):
    """
    Agent that automatically detects whether video conversion and splitting are needed,
    and performs both operations simultaneously when required.
    """

    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the optimized video processor agent.

        Args:
            name (str): The name of the agent
            config (Dict[str, Any], optional): Configuration parameters for the agent
        """
        super().__init__(name, config or {})
        self.output_dir = (config or {}).get("output_dir", "processed_videos")
        self.target_segments = (config or {}).get("target_segments", 10)
        self.max_segment_seconds = (config or {}).get("max_segment_seconds", 1200)
        self.target_size_mb = (config or {}).get("target_size_mb", 500)
        self.ffmpeg_path = (config or {}).get("ffmpeg_path", "ffmpeg")
        self.ffprobe_path = (config or {}).get("ffprobe_path", "ffprobe")

    async def initialize(self) -> bool:
        """
        Initialize the agent and check for required dependencies.

        Returns:
            bool: True if initialization was successful, False otherwise
        """
        try:
            # Check if FFmpeg is available
            if not await self._check_ffmpeg():
                self.logger.error("FFmpeg is not available. Please install FFmpeg.")
                return False

            # Ensure output directory exists
            Path(self.output_dir).mkdir(parents=True, exist_ok=True)

            self.is_initialized = True
            self.logger.info(f"Agent {self.name} initialized successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize agent {self.name}: {str(e)}")
            return False

    async def execute(self, input_data: Any, **kwargs) -> AgentResult:
        """
        Execute the video processing task with automatic detection of conversion and splitting needs.

        Args:
            input_data (Any): Dictionary containing video_file_path and processing parameters
            **kwargs: Additional arguments including output_dir, target_segments, target_size_mb

        Returns:
            AgentResult: The result of the video processing execution
        """
        try:
            # Validate input data
            if not isinstance(input_data, dict):
                return AgentResult.failure(
                    error_message="Input data must be a dictionary containing video_file_path",
                    metadata={"agent": self.name}
                )

            video_file_path = input_data.get("video_file_path")
            if not video_file_path:
                return AgentResult.failure(
                    error_message="video_file_path is required in input data",
                    metadata={"agent": self.name}
                )

            # Update configuration with any provided kwargs
            if "output_dir" in kwargs:
                self.output_dir = kwargs["output_dir"]
            if "target_segments" in kwargs:
                self.target_segments = kwargs["target_segments"]
            if "target_size_mb" in kwargs:
                self.target_size_mb = kwargs["target_size_mb"]

            # Ensure output directory exists
            Path(self.output_dir).mkdir(parents=True, exist_ok=True)

            self.logger.info(f"🎬 Processing video: {video_file_path}")

            # Get video information
            video_info = await self._get_video_info(video_file_path)
            if not video_info:
                return AgentResult.failure(
                    error_message="Failed to get video information",
                    metadata={"agent": self.name}
                )

            self.logger.info(f"📊 Video Info - Duration: {video_info['duration']:.2f}s, "
                           f"Format: {video_info['format']}, "
                           f"Size: {video_info['file_size']/1024/1024:.1f}MB")

            # Determine what processing is needed
            needs_conversion = await self._needs_conversion(video_file_path, video_info)
            needs_splitting = await self._needs_splitting(video_file_path, video_info)

            self.logger.info(f"🔍 Processing Requirements - Conversion: {needs_conversion}, Splitting: {needs_splitting}")

            # Perform processing based on requirements
            if needs_conversion and needs_splitting:
                # Both conversion and splitting needed
                result = await self._convert_and_split_video(video_file_path, video_info)
            elif needs_conversion:
                # Only conversion needed
                result = await self._convert_video_only(video_file_path, video_info)
            elif needs_splitting:
                # Only splitting needed
                result = await self._split_video_only(video_file_path, video_info)
            else:
                # No processing needed, just copy the file
                result = await self._copy_video_without_processing(video_file_path, video_info)

            return result

        except Exception as e:
            self.logger.error(f"Error in video processing agent execution: {str(e)}")
            return AgentResult.failure(
                error_message=f"Failed to process video: {str(e)}",
                metadata={"agent": self.name}
            )

    async def _check_ffmpeg(self) -> bool:
        """
        Check if FFmpeg is available.

        Returns:
            bool: True if FFmpeg is available, False otherwise
        """
        try:
            process = await asyncio.create_subprocess_exec(
                self.ffmpeg_path, "-version",
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            await process.communicate()
            return process.returncode == 0
        except Exception:
            return False

    async def _get_video_info(self, video_file_path: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about the video file.

        Args:
            video_file_path (str): Path to the video file

        Returns:
            Dict[str, Any]: Video information or None if failed
        """
        try:
            # Get basic format information
            cmd = [
                self.ffprobe_path, "-v", "quiet", "-print_format", "json",
                "-show_format", "-show_streams", video_file_path
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                self.logger.error(f"Failed to get video info: {stderr.decode()}")
                return None

            info = json.loads(stdout.decode())

            # Extract key information
            format_info = info.get("format", {})
            streams = info.get("streams", [])

            # Find video and audio streams
            video_stream = None
            audio_stream = None

            for stream in streams:
                if stream.get("codec_type") == "video" and video_stream is None:
                    video_stream = stream
                elif stream.get("codec_type") == "audio" and audio_stream is None:
                    audio_stream = stream

            if not video_stream:
                self.logger.error("No video stream found")
                return None

            # Calculate duration and file size
            duration = float(format_info.get("duration", 0))
            file_size = int(format_info.get("size", 0))

            # Get video dimensions
            width = int(video_stream.get("width", 0))
            height = int(video_stream.get("height", 0))

            # Get frame rate
            fps_str = video_stream.get("r_frame_rate", "25/1")
            if "/" in fps_str:
                num, den = fps_str.split("/")
                fps = float(num) / float(den) if float(den) != 0 else 25.0
            else:
                fps = float(fps_str)

            # Get bitrates
            current_bitrate = int(format_info.get("bit_rate", 0))
            audio_bitrate = 0
            if audio_stream:
                audio_bitrate = int(audio_stream.get("bit_rate", 128000))

            video_codec = video_stream.get("codec_name", "")
            audio_codec = audio_stream.get("codec_name", "") if audio_stream else ""

            return {
                "duration": duration,
                "file_size": file_size,
                "width": width,
                "height": height,
                "fps": fps,
                "current_bitrate": current_bitrate,
                "audio_bitrate": audio_bitrate,
                "format": format_info.get("format_name", "unknown"),
                "video_codec": video_codec,
                "audio_codec": audio_codec
            }

        except Exception as e:
            self.logger.error(f"Error getting video info: {str(e)}")
            return None

    async def _needs_conversion(self, video_file_path: str, video_info: Dict[str, Any]) -> bool:
        """
        Determine if video conversion is needed.

        Args:
            video_file_path (str): Path to the video file
            video_info (Dict[str, Any]): Video information

        Returns:
            bool: True if conversion is needed, False otherwise
        """
        try:
            # Check if it's already MP4
            if "mp4" in video_info.get("format", ""):
                self.logger.info("✅ Video is already in MP4 format, no conversion needed")
                # Still check codecs for compatibility
                if video_info.get("video_codec") not in ("h264",) or video_info.get("audio_codec") not in ("aac", "mp3", ""):
                    self.logger.info("🔄 MP4 container with incompatible codecs, conversion needed")
                    return True
                return False

            # Check if it's TS format (requires conversion)
            if "mpegts" in video_info.get("format", "") or video_file_path.endswith(".ts"):
                self.logger.info("🔄 Video is in TS format, conversion needed")
                return True

            # For other formats, check if conversion might be beneficial
            # (e.g., very high bitrate, unusual container)
            target_bitrate = self._calculate_target_bitrate(
                video_info["duration"],
                self.target_size_mb,
                video_info["audio_bitrate"] // 1000
            )

            # If current bitrate is much higher than target, conversion might help
            if video_info["current_bitrate"] > target_bitrate * 2 * 1000:
                self.logger.info("🔄 Video bitrate is very high, conversion recommended")
                return True

            self.logger.info("✅ Video format is acceptable, no conversion needed")
            return False

        except Exception as e:
            self.logger.warning(f"Error determining conversion needs: {str(e)}, assuming conversion needed")
            return True

    async def _needs_splitting(self, video_file_path: str, video_info: Dict[str, Any]) -> bool:
        """
        Determine if video splitting is needed.

        Args:
            video_file_path (str): Path to the video file
            video_info (Dict[str, Any]): Video information

        Returns:
            bool: True if splitting is needed, False otherwise
        """
        try:
            # Check video duration
            duration = video_info.get("duration", 0)

            # If duration is greater than configured max per segment seconds, splitting is recommended
            if duration > self.max_segment_seconds:
                self.logger.info(f"✂️ Video duration ({duration/60:.1f} minutes) exceeds {self.max_segment_seconds/60:.0f} minutes, splitting recommended")
                return True

            # If file size is very large, splitting might be beneficial
            file_size_mb = video_info.get("file_size", 0) / 1024 / 1024
            if file_size_mb > self.target_size_mb * 2:
                self.logger.info(f"✂️ Video file size ({file_size_mb:.1f}MB) is very large, splitting recommended")
                return True

            self.logger.info("✅ Video size and duration are acceptable, no splitting needed")
            return False

        except Exception as e:
            self.logger.warning(f"Error determining splitting needs: {str(e)}, assuming no splitting needed")
            return False

    def _calculate_target_bitrate(self, duration: float, target_size_mb: int, audio_bitrate_kbps: int = 128) -> int:
        """
        Calculate target video bitrate based on desired file size.

        Args:
            duration (float): Video duration in seconds
            target_size_mb (int): Target file size in MB
            audio_bitrate_kbps (int): Audio bitrate in kbps

        Returns:
            int: Target video bitrate in kbps
        """
        # Convert target size to bits
        target_size_bits = target_size_mb * 8 * 1024 * 1024

        # Subtract audio bitrate contribution
        audio_bits = audio_bitrate_kbps * 1000 * duration

        # Calculate target video bitrate
        if duration > 0:
            target_video_bits = target_size_bits - audio_bits
            target_video_bitrate = int(target_video_bits / duration / 1000)
            # Ensure minimum bitrate of 500 kbps
            return max(target_video_bitrate, 500)
        else:
            return 1000  # Default bitrate

    async def _convert_and_split_video(self, video_file_path: str, video_info: Dict[str, Any]) -> AgentResult:
        """
        Convert and split video simultaneously.

        Args:
            video_file_path (str): Path to the video file
            video_info (Dict[str, Any]): Video information

        Returns:
            AgentResult: Result of the conversion and splitting operation
        """
        try:
            self.logger.info("🔄 Converting and splitting video simultaneously...")

            # Generate output filename
            input_path = Path(video_file_path)
            output_base_name = input_path.stem
            output_dir = Path(self.output_dir) / output_base_name

            # Ensure output directory exists
            output_dir.mkdir(parents=True, exist_ok=True)

            # Calculate target bitrate
            target_bitrate = self._calculate_target_bitrate(
                video_info["duration"],
                self.target_size_mb,
                video_info["audio_bitrate"] // 1000
            )

            # Calculate segment count and duration (cap per segment length)
            duration_total = video_info["duration"]
            segment_count = max(self.target_segments, math.ceil(duration_total / self.max_segment_seconds))
            segment_duration = duration_total / segment_count
            gop = max(1, int(video_info.get("fps", 25) * segment_duration))

            self.logger.info(f"🎯 Target bitrate: {target_bitrate} kbps, Segment count: {segment_count}, Segment duration: {segment_duration:.1f}s (≤ {self.max_segment_seconds}s)")

            # Build FFmpeg command for simultaneous conversion and splitting
            cmd = [
                self.ffmpeg_path,
                "-i", video_file_path,
                "-c:v", "libx264",
                "-b:v", f"{target_bitrate}k",
                "-preset", "medium",
                "-crf", "23",
                "-sc_threshold", "0",
                "-g", str(gop),
                "-c:a", "aac",
                "-b:a", "128k",
                "-movflags", "+faststart",
                "-f", "segment",
                "-segment_time", str(int(segment_duration)),
                "-reset_timestamps", "1",
                "-segment_format", "mp4",
                str(output_dir / f"{output_base_name}_%03d.mp4")
            ]

            self.logger.info(f"🎬 Executing FFmpeg command: {' '.join(cmd)}")

            # Execute FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                self.logger.error(f"❌ Conversion and splitting failed: {error_msg}")
                return AgentResult.failure(
                    error_message=f"Conversion and splitting failed: {error_msg}",
                    metadata={"agent": self.name}
                )

            # Collect output files
            output_files = list(output_dir.glob("*.mp4"))
            output_files.sort()

            self.logger.info(f"✅ Successfully converted and split video into {len(output_files)} segments")

            return AgentResult.success(
                data={
                    "output_directory": str(output_dir),
                    "output_files": [str(f) for f in output_files],
                    "segment_count": len(output_files),
                    "conversion_performed": True,
                    "splitting_performed": True
                },
                metadata={
                    "agent": self.name,
                    "input_file": video_file_path,
                    "target_bitrate": target_bitrate,
                    "segment_duration": segment_duration
                }
            )

        except Exception as e:
            self.logger.error(f"Error in convert and split operation: {str(e)}")
            return AgentResult.failure(
                error_message=f"Failed to convert and split video: {str(e)}",
                metadata={"agent": self.name}
            )

    async def _convert_video_only(self, video_file_path: str, video_info: Dict[str, Any]) -> AgentResult:
        """
        Convert video only (no splitting).

        Args:
            video_file_path (str): Path to the video file
            video_info (Dict[str, Any]): Video information

        Returns:
            AgentResult: Result of the conversion operation
        """
        try:
            self.logger.info("🔄 Converting video only...")

            # Generate output filename
            input_path = Path(video_file_path)
            output_filename = f"{input_path.stem}.mp4"
            output_path = Path(self.output_dir) / output_filename

            # Calculate target bitrate
            target_bitrate = self._calculate_target_bitrate(
                video_info["duration"],
                self.target_size_mb,
                video_info["audio_bitrate"] // 1000
            )

            self.logger.info(f"🎯 Target bitrate: {target_bitrate} kbps")

            # Build FFmpeg command for conversion only
            cmd = [
                self.ffmpeg_path,
                "-i", video_file_path,
                "-c:v", "libx264",
                "-b:v", f"{target_bitrate}k",
                "-preset", "medium",
                "-crf", "23",
                "-c:a", "aac",
                "-b:a", "128k",
                "-movflags", "+faststart",
                str(output_path)
            ]

            self.logger.info(f"🎬 Executing FFmpeg command: {' '.join(cmd)}")

            # Execute FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                self.logger.error(f"❌ Conversion failed: {error_msg}")
                return AgentResult.failure(
                    error_message=f"Conversion failed: {error_msg}",
                    metadata={"agent": self.name}
                )

            self.logger.info(f"✅ Successfully converted video to {output_path}")

            return AgentResult.success(
                data={
                    "output_file": str(output_path),
                    "conversion_performed": True,
                    "splitting_performed": False
                },
                metadata={
                    "agent": self.name,
                    "input_file": video_file_path,
                    "target_bitrate": target_bitrate
                }
            )

        except Exception as e:
            self.logger.error(f"Error in convert operation: {str(e)}")
            return AgentResult.failure(
                error_message=f"Failed to convert video: {str(e)}",
                metadata={"agent": self.name}
            )

    async def _split_video_only(self, video_file_path: str, video_info: Dict[str, Any]) -> AgentResult:
        """
        Split video only (no conversion).

        Args:
            video_file_path (str): Path to the video file
            video_info (Dict[str, Any]): Video information

        Returns:
            AgentResult: Result of the splitting operation
        """
        try:
            self.logger.info("✂️ Splitting video only...")

            # Generate output filename
            input_path = Path(video_file_path)
            output_base_name = input_path.stem
            output_dir = Path(self.output_dir) / output_base_name

            # Ensure output directory exists
            output_dir.mkdir(parents=True, exist_ok=True)

            # Calculate segment count and duration (cap per segment length)
            duration_total = video_info["duration"]
            segment_count = max(self.target_segments, math.ceil(duration_total / self.max_segment_seconds))
            segment_duration = duration_total / segment_count

            self.logger.info(f"🎯 Segment count: {segment_count}, Segment duration: {segment_duration:.1f}s (≤ {self.max_segment_seconds}s)")

            # Build FFmpeg command for splitting only
            cmd = [
                self.ffmpeg_path,
                "-i", video_file_path,
                "-c", "copy",
                "-f", "segment",
                "-segment_time", str(int(segment_duration)),
                "-reset_timestamps", "1",
                "-segment_format", "mp4",
                str(output_dir / f"{output_base_name}_%03d.mp4")
            ]

            self.logger.info(f"🎬 Executing FFmpeg command: {' '.join(cmd)}")

            # Execute FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                self.logger.error(f"❌ Splitting failed: {error_msg}")
                return AgentResult.failure(
                    error_message=f"Splitting failed: {error_msg}",
                    metadata={"agent": self.name}
                )

            # Collect output files
            output_files = list(output_dir.glob("*.mp4"))
            output_files.sort()

            self.logger.info(f"✅ Successfully split video into {len(output_files)} segments")

            return AgentResult.success(
                data={
                    "output_directory": str(output_dir),
                    "output_files": [str(f) for f in output_files],
                    "segment_count": len(output_files),
                    "conversion_performed": False,
                    "splitting_performed": True
                },
                metadata={
                    "agent": self.name,
                    "input_file": video_file_path,
                    "segment_duration": segment_duration
                }
            )

        except Exception as e:
            self.logger.error(f"Error in split operation: {str(e)}")
            return AgentResult.failure(
                error_message=f"Failed to split video: {str(e)}",
                metadata={"agent": self.name}
            )

    async def _copy_video_without_processing(self, video_file_path: str, video_info: Dict[str, Any]) -> AgentResult:
        """
        Copy video without any processing.

        Args:
            video_file_path (str): Path to the video file
            video_info (Dict[str, Any]): Video information

        Returns:
            AgentResult: Result of the copy operation
        """
        try:
            self.logger.info("📋 Copying video without processing...")

            # Generate output filename
            input_path = Path(video_file_path)
            output_filename = f"{input_path.stem}_processed{input_path.suffix}"
            output_path = Path(self.output_dir) / output_filename

            # Simply copy the file
            import shutil
            shutil.copy2(video_file_path, output_path)

            self.logger.info(f"✅ Successfully copied video to {output_path}")

            return AgentResult.success(
                data={
                    "output_file": str(output_path),
                    "conversion_performed": False,
                    "splitting_performed": False
                },
                metadata={
                    "agent": self.name,
                    "input_file": video_file_path
                }
            )

        except Exception as e:
            self.logger.error(f"Error in copy operation: {str(e)}")
            return AgentResult.failure(
                error_message=f"Failed to copy video: {str(e)}",
                metadata={"agent": self.name}
            )