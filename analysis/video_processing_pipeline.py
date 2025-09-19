#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频处理流程集成脚本
完整流程：下载视频 → 格式转换 → 提取音频 → 音频拆分

整合了以下功能：
1. M3U8视频下载 (simple_downloader.py)
2. TS转MP4格式转换 (convert_ts_to_mp4.py)
3. 音频提取 (extract_audio.py)
4. 音频拆分 (split_audio.py)
"""

import os
import sys
import subprocess
import json
import re
import time
import signal
import requests
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from typing import Dict, List, Optional, Tuple


class VideoProcessingPipeline:
    """视频处理流程管道"""
    
    def __init__(self, output_dir: str = "pipeline_output"):
        """
        初始化视频处理流程
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # 创建子目录
        self.downloads_dir = self.output_dir / "downloads"
        self.videos_dir = self.output_dir / "videos"
        self.audio_dir = self.output_dir / "audio"
        self.segments_dir = self.output_dir / "audio_segments"
        
        for dir_path in [self.downloads_dir, self.videos_dir, self.audio_dir, self.segments_dir]:
            dir_path.mkdir(exist_ok=True)
        
        # 初始化session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        # 检查FFmpeg
        self.check_ffmpeg()
    
    def check_ffmpeg(self):
        """检查FFmpeg是否可用"""
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                  capture_output=True, text=True, check=True)
            print("✅ FFmpeg已就绪")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("❌ 错误: 未找到FFmpeg")
            print("请安装FFmpeg:")
            print("  macOS: brew install ffmpeg")
            print("  Ubuntu: sudo apt install ffmpeg")
            print("  Windows: 从 https://ffmpeg.org/download.html 下载")
            sys.exit(1)
    
    def log_step(self, step: str, message: str):
        """记录步骤日志"""
        timestamp = time.strftime("%H:%M:%S")
        print(f"[{timestamp}] {step}: {message}")
    
    # ==================== 步骤1: M3U8视频下载 ====================
    
    def download_segment(self, segment_url: str, segment_path: Path, retries: int = 3) -> bool:
        """下载单个视频片段"""
        for attempt in range(retries):
            try:
                response = self.session.get(segment_url, timeout=30)
                response.raise_for_status()
                
                with open(segment_path, 'wb') as f:
                    f.write(response.content)
                return True
            except Exception as e:
                if attempt == retries - 1:
                    print(f"下载失败 {segment_url}: {e}")
                    return False
                time.sleep(1)
        return False
    
    def parse_m3u8(self, m3u8_url: str) -> List[str]:
        """解析m3u8文件"""
        try:
            response = self.session.get(m3u8_url)
            response.raise_for_status()
            content = response.text
            
            base_url = m3u8_url.rsplit('/', 1)[0] + '/'
            segments = []
            
            for line in content.strip().split('\n'):
                line = line.strip()
                if line and not line.startswith('#'):
                    if line.startswith('http'):
                        segments.append(line)
                    else:
                        segments.append(base_url + line)
            
            return segments
        except Exception as e:
            print(f"解析m3u8失败: {e}")
            return []
    
    def download_video(self, m3u8_url: str, output_name: str, max_workers: int = 8) -> Optional[Path]:
        """
        下载M3U8视频
        
        Args:
            m3u8_url: M3U8播放列表URL
            output_name: 输出文件名（不含扩展名）
            max_workers: 最大并发数
            
        Returns:
            下载的TS文件路径，失败返回None
        """
        self.log_step("下载", f"开始下载视频: {output_name}")
        
        # 解析m3u8
        segments = self.parse_m3u8(m3u8_url)
        if not segments:
            print("❌ 未找到视频片段")
            return None
        
        self.log_step("下载", f"找到 {len(segments)} 个视频片段")
        
        # 下载片段
        temp_dir = self.downloads_dir / f"{output_name}_temp"
        temp_dir.mkdir(exist_ok=True)
        
        downloaded_segments = []
        
        def download_worker(segment_info):
            index, url = segment_info
            segment_path = temp_dir / f"segment_{index:04d}.ts"
            if self.download_segment(url, segment_path):
                return segment_path
            return None
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(download_worker, (i, url)): i 
                      for i, url in enumerate(segments)}
            
            for future in as_completed(futures):
                result = future.result()
                if result:
                    downloaded_segments.append(result)
                
                progress = len(downloaded_segments) / len(segments) * 100
                print(f"\r下载进度: {progress:.1f}% ({len(downloaded_segments)}/{len(segments)})", end="")
        
        print()  # 换行
        
        if len(downloaded_segments) != len(segments):
            print(f"⚠️  部分片段下载失败: {len(downloaded_segments)}/{len(segments)}")
        
        # 合并片段
        output_path = self.downloads_dir / f"{output_name}.ts"
        self.log_step("下载", "正在合并视频片段...")
        
        try:
            with open(output_path, 'wb') as output_file:
                for i in range(len(segments)):
                    segment_path = temp_dir / f"segment_{i:04d}.ts"
                    if segment_path.exists():
                        with open(segment_path, 'rb') as segment_file:
                            output_file.write(segment_file.read())
            
            # 清理临时文件
            import shutil
            shutil.rmtree(temp_dir)
            
            self.log_step("下载", f"✅ 视频下载完成: {output_path}")
            return output_path
            
        except Exception as e:
            print(f"❌ 合并失败: {e}")
            return None
    
    # ==================== 步骤2: TS转MP4格式转换 ====================
    
    def get_video_info(self, input_path: Path) -> Dict:
        """获取视频文件信息"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', str(input_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)
            
            video_stream = None
            audio_stream = None
            
            for stream in info['streams']:
                if stream['codec_type'] == 'video' and not video_stream:
                    video_stream = stream
                elif stream['codec_type'] == 'audio' and not audio_stream:
                    audio_stream = stream
            
            return {
                'format': info.get('format', {}),
                'video_stream': video_stream,
                'audio_stream': audio_stream,
                'duration': float(info['format'].get('duration', 0))
            }
        except Exception as e:
            print(f"获取视频信息失败: {e}")
            return {}
    
    def convert_to_mp4(self, input_path: Path, target_size_mb: int = 100) -> Optional[Path]:
        """
        将TS文件转换为指定大小的MP4文件
        
        Args:
            input_path: 输入TS文件路径
            target_size_mb: 目标文件大小(MB)
            
        Returns:
            转换后的MP4文件路径，失败返回None
        """
        self.log_step("转换", f"开始转换为MP4格式，目标大小: {target_size_mb}MB")
        
        # 获取视频信息
        video_info = self.get_video_info(input_path)
        if not video_info:
            return None
        
        duration = video_info['duration']
        if duration <= 0:
            print("❌ 无法获取视频时长")
            return None
        
        # 计算目标比特率
        target_size_bits = target_size_mb * 8 * 1024 * 1024
        target_bitrate = int(target_size_bits / duration * 0.9)  # 留10%余量
        
        # 输出文件路径
        output_name = input_path.stem + f"_{target_size_mb}MB.mp4"
        output_path = self.videos_dir / output_name
        
        self.log_step("转换", f"目标比特率: {target_bitrate} bps")
        
        # FFmpeg转换命令
        cmd = [
            'ffmpeg', '-i', str(input_path),
            '-c:v', 'libx264',
            '-b:v', str(target_bitrate),
            '-c:a', 'aac',
            '-b:a', '128k',
            '-movflags', '+faststart',
            '-y',  # 覆盖输出文件
            str(output_path)
        ]
        
        try:
            self.log_step("转换", "正在执行FFmpeg转换...")
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            # 检查输出文件
            if output_path.exists():
                actual_size = output_path.stat().st_size / (1024 * 1024)
                self.log_step("转换", f"✅ 转换完成，实际大小: {actual_size:.1f}MB")
                return output_path
            else:
                print("❌ 转换失败：输出文件不存在")
                return None
                
        except subprocess.CalledProcessError as e:
            print(f"❌ FFmpeg转换失败: {e}")
            print(f"错误输出: {e.stderr}")
            return None
    
    # ==================== 步骤3: 音频提取 ====================
    
    def extract_audio(self, input_path: Path, audio_format: str = "mp3", 
                     quality: str = "192k") -> Optional[Path]:
        """
        从视频文件中提取音频
        
        Args:
            input_path: 输入视频文件路径
            audio_format: 音频格式 (mp3, wav, aac等)
            quality: 音频质量 (128k, 192k, 320k等)
            
        Returns:
            提取的音频文件路径，失败返回None
        """
        self.log_step("提取", f"开始提取音频，格式: {audio_format}, 质量: {quality}")
        
        # 输出文件路径
        output_name = input_path.stem + f"_audio.{audio_format}"
        output_path = self.audio_dir / output_name
        
        # FFmpeg提取命令
        cmd = [
            'ffmpeg', '-i', str(input_path),
            '-vn',  # 不包含视频
            '-acodec', 'libmp3lame' if audio_format == 'mp3' else 'copy',
            '-ab', quality,
            '-y',  # 覆盖输出文件
            str(output_path)
        ]
        
        try:
            self.log_step("提取", "正在执行音频提取...")
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            if output_path.exists():
                file_size = output_path.stat().st_size / (1024 * 1024)
                self.log_step("提取", f"✅ 音频提取完成，大小: {file_size:.1f}MB")
                return output_path
            else:
                print("❌ 音频提取失败：输出文件不存在")
                return None
                
        except subprocess.CalledProcessError as e:
            print(f"❌ 音频提取失败: {e}")
            print(f"错误输出: {e.stderr}")
            return None
    
    # ==================== 步骤4: 音频拆分 ====================
    
    def get_audio_duration(self, audio_file: Path) -> Optional[float]:
        """获取音频文件时长"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', 
                '-show_entries', 'format=duration', 
                '-of', 'csv=p=0', 
                str(audio_file)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            duration = float(result.stdout.strip())
            return duration
        except Exception as e:
            print(f"❌ 获取音频时长失败: {e}")
            return None
    
    def format_time(self, seconds: float) -> str:
        """将秒数转换为时:分:秒格式"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
    
    def split_audio(self, input_path: Path, num_segments: int = 20) -> Optional[List[Path]]:
        """
        将音频文件拆分为指定数量的片段
        
        Args:
            input_path: 输入音频文件路径
            num_segments: 拆分的片段数量
            
        Returns:
            拆分后的音频文件路径列表，失败返回None
        """
        self.log_step("拆分", f"开始拆分音频为 {num_segments} 个片段")
        
        # 获取音频时长
        duration = self.get_audio_duration(input_path)
        if duration is None:
            return None
        
        segment_duration = duration / num_segments
        self.log_step("拆分", f"总时长: {self.format_time(duration)}, 每段时长: {self.format_time(segment_duration)}")
        
        # 创建输出目录
        base_name = input_path.stem
        output_dir = self.segments_dir / f"{base_name}_segments"
        output_dir.mkdir(exist_ok=True)
        
        # 拆分音频
        output_files = []
        
        for i in range(num_segments):
            start_time = i * segment_duration
            output_file = output_dir / f"{base_name}_{i+1:02d}.mp3"
            
            cmd = [
                'ffmpeg', '-i', str(input_path),
                '-ss', str(start_time),
                '-t', str(segment_duration),
                '-c', 'copy',
                '-y',
                str(output_file)
            ]
            
            try:
                subprocess.run(cmd, capture_output=True, text=True, check=True)
                if output_file.exists():
                    output_files.append(output_file)
                    print(f"\r拆分进度: {len(output_files)}/{num_segments}", end="")
                else:
                    print(f"\n⚠️  片段 {i+1} 生成失败")
            except subprocess.CalledProcessError as e:
                print(f"\n❌ 拆分片段 {i+1} 失败: {e}")
        
        print()  # 换行
        
        if output_files:
            self.log_step("拆分", f"✅ 音频拆分完成，生成 {len(output_files)} 个片段")
            return output_files
        else:
            print("❌ 音频拆分失败")
            return None
    
    # ==================== 主流程 ====================
    
    def process_video(self, m3u8_url: str, video_name: str, 
                     target_size_mb: int = 100, num_segments: int = 20) -> Dict:
        """
        完整的视频处理流程
        
        Args:
            m3u8_url: M3U8播放列表URL
            video_name: 视频名称（用作文件名前缀）
            target_size_mb: 目标MP4文件大小(MB)
            num_segments: 音频拆分片段数
            
        Returns:
            处理结果字典
        """
        start_time = time.time()
        result = {
            'success': False,
            'video_name': video_name,
            'steps_completed': [],
            'output_files': {},
            'errors': [],
            'processing_time': 0
        }
        
        try:
            # 步骤1: 下载视频
            self.log_step("流程", "=" * 50)
            self.log_step("流程", f"开始处理视频: {video_name}")
            self.log_step("流程", "=" * 50)
            
            ts_file = self.download_video(m3u8_url, video_name)
            if not ts_file:
                result['errors'].append("视频下载失败")
                return result
            
            result['steps_completed'].append("download")
            result['output_files']['ts_file'] = str(ts_file)
            
            # 步骤2: 转换为MP4
            mp4_file = self.convert_to_mp4(ts_file, target_size_mb)
            if not mp4_file:
                result['errors'].append("MP4转换失败")
                return result
            
            result['steps_completed'].append("convert")
            result['output_files']['mp4_file'] = str(mp4_file)
            
            # 步骤3: 提取音频
            audio_file = self.extract_audio(mp4_file)
            if not audio_file:
                result['errors'].append("音频提取失败")
                return result
            
            result['steps_completed'].append("extract")
            result['output_files']['audio_file'] = str(audio_file)
            
            # 步骤4: 拆分音频
            audio_segments = self.split_audio(audio_file, num_segments)
            if not audio_segments:
                result['errors'].append("音频拆分失败")
                return result
            
            result['steps_completed'].append("split")
            result['output_files']['audio_segments'] = [str(f) for f in audio_segments]
            
            # 完成
            result['success'] = True
            result['processing_time'] = time.time() - start_time
            
            self.log_step("流程", "=" * 50)
            self.log_step("流程", f"✅ 视频处理完成！总耗时: {result['processing_time']:.1f}秒")
            self.log_step("流程", f"输出目录: {self.output_dir}")
            self.log_step("流程", "=" * 50)
            
            return result
            
        except Exception as e:
            result['errors'].append(f"处理过程中发生错误: {str(e)}")
            result['processing_time'] = time.time() - start_time
            print(f"❌ 处理失败: {e}")
            return result


def main():
    """主函数"""
    print("🎬 视频处理流程集成脚本")
    print("功能：下载视频 → 格式转换 → 提取音频 → 音频拆分")
    print()
    
    # 示例配置
    config = {
        "m3u8_url": "https://example.com/playlist.m3u8",  # 替换为实际URL
        "video_name": "AI安全全球挑战赛-完整版-BCO-0917_LD",
        "target_size_mb": 100,
        "num_segments": 20,
        "output_dir": "pipeline_output"
    }
    
    # 从命令行参数获取配置（可选）
    if len(sys.argv) > 1:
        config["m3u8_url"] = sys.argv[1]
    if len(sys.argv) > 2:
        config["video_name"] = sys.argv[2]
    
    # 创建处理器
    processor = VideoProcessingPipeline(config["output_dir"])
    
    # 执行处理流程
    result = processor.process_video(
        m3u8_url=config["m3u8_url"],
        video_name=config["video_name"],
        target_size_mb=config["target_size_mb"],
        num_segments=config["num_segments"]
    )
    
    # 输出结果
    print("\n📊 处理结果:")
    print(f"成功: {'是' if result['success'] else '否'}")
    print(f"完成步骤: {', '.join(result['steps_completed'])}")
    print(f"处理时间: {result['processing_time']:.1f}秒")
    
    if result['errors']:
        print("错误信息:")
        for error in result['errors']:
            print(f"  - {error}")
    
    if result['output_files']:
        print("输出文件:")
        for key, value in result['output_files'].items():
            if isinstance(value, list):
                print(f"  {key}: {len(value)} 个文件")
            else:
                print(f"  {key}: {value}")
    
    return 0 if result['success'] else 1


if __name__ == "__main__":
    exit(main())