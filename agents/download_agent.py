from typing import Any, Dict, Optional
from pathlib import Path
from .base_agent import BaseAgent
from .agent_result import AgentResult

class DownloadAgent(BaseAgent):
    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        super().__init__(name, config or {})
        self.output_dir = (config or {}).get("output_dir", "downloads")

    async def initialize(self) -> bool:
        try:
            Path(self.output_dir).mkdir(parents=True, exist_ok=True)
            self.is_initialized = True
            return True
        except Exception:
            return False

    async def execute(self, input_data: Any, **kwargs) -> AgentResult:
        try:
            if not isinstance(input_data, dict) or not input_data.get("url"):
                return AgentResult.failure(
                    error_message="url is required",
                    metadata={"agent": self.name}
                )
            url = input_data["url"].strip()
            base_name = kwargs.get("name") or input_data.get("name") or "video"
            base_name = str(Path(base_name).stem)
            out_dir = Path(self.output_dir)
            out_dir.mkdir(parents=True, exist_ok=True)

            if url.endswith(".m3u8"):
                try:
                    from agents.utils.simple_downloader import SimpleM3U8Downloader
                    from agents.utils.convert_ts_to_mp4 import TSToMP4Converter
                except Exception as e:
                    return AgentResult.failure(
                        error_message=f"utils import failed: {str(e)}",
                        metadata={"agent": self.name}
                    )
                dl = SimpleM3U8Downloader(output_dir=str(out_dir))
                ts_ok = dl.download_and_merge(url, base_name)
                if not ts_ok:
                    return AgentResult.failure(
                        error_message="m3u8 download failed",
                        metadata={"agent": self.name}
                    )
                ts_path = out_dir / f"{base_name}.ts"
                mp4_path = out_dir / f"{base_name}.mp4"
                conv = TSToMP4Converter()
                info = conv.get_video_info(ts_path)
                if not info:
                    return AgentResult.failure(
                        error_message="ffprobe failed",
                        metadata={"agent": self.name}
                    )
                target_bitrate = conv.calculate_target_bitrate(info["duration"], kwargs.get("target_size_mb", 500), info.get("audio_bitrate", 128000) // 1000)
                w, h = conv.get_optimal_resolution(info["width"], info["height"], target_bitrate)
                audio_kbps = max(96, min(192, info.get("audio_bitrate", 128000) // 1000 or 128))
                conv.convert_with_progress(ts_path, mp4_path, target_bitrate, audio_kbps, w, h, info["duration"])
                return AgentResult.success(
                    data={"output_file": str(mp4_path), "source": str(ts_path)},
                    metadata={"agent": self.name}
                )
            else:
                try:
                    from agents.utils.split_video import download_video
                except Exception as e:
                    return AgentResult.failure(
                        error_message=f"utils import failed: {str(e)}",
                        metadata={"agent": self.name}
                    )
                target = out_dir / f"{base_name}.mp4"
                ok = download_video(url, str(target))
                if not ok:
                    return AgentResult.failure(
                        error_message="http download failed",
                        metadata={"agent": self.name}
                    )
                return AgentResult.success(
                    data={"output_file": str(target)},
                    metadata={"agent": self.name}
                )
        except Exception as e:
            return AgentResult.failure(
                error_message=f"download failed: {str(e)}",
                metadata={"agent": self.name}
            )