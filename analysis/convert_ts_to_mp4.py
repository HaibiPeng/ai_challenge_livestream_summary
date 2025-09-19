#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FFmpeg TS转MP4转换脚本
将TS文件转换为指定大小的MP4格式
"""

import os
import sys
import subprocess
import json
import re
import time
import signal
from pathlib import Path

class TSToMP4Converter:
    def __init__(self):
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
    
    def get_video_info(self, input_path):
        """获取视频文件详细信息"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', str(input_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)
            
            # 获取视频流信息
            video_stream = None
            audio_stream = None
            
            for stream in info['streams']:
                if stream['codec_type'] == 'video' and video_stream is None:
                    video_stream = stream
                elif stream['codec_type'] == 'audio' and audio_stream is None:
                    audio_stream = stream
            
            if not video_stream:
                raise ValueError("未找到视频流")
            
            # 提取关键信息
            duration = float(info['format']['duration'])
            file_size = int(info['format']['size'])
            width = int(video_stream.get('width', 0))
            height = int(video_stream.get('height', 0))
            
            # 处理帧率
            fps_str = video_stream.get('r_frame_rate', '25/1')
            if '/' in fps_str:
                num, den = fps_str.split('/')
                fps = float(num) / float(den) if float(den) != 0 else 25.0
            else:
                fps = float(fps_str)
            
            current_bitrate = int(info['format'].get('bit_rate', 0))
            
            # 音频信息
            audio_bitrate = 0
            if audio_stream:
                audio_bitrate = int(audio_stream.get('bit_rate', 128000))
            
            return {
                'duration': duration,
                'file_size': file_size,
                'width': width,
                'height': height,
                'fps': fps,
                'current_bitrate': current_bitrate,
                'audio_bitrate': audio_bitrate
            }
            
        except Exception as e:
            print(f"❌ 获取视频信息失败: {e}")
            return None
    
    def calculate_target_bitrate(self, duration, target_size_mb, audio_bitrate_kbps=128):
        """计算目标视频码率"""
        # 目标文件大小（字节）
        target_size_bytes = target_size_mb * 1024 * 1024
        
        # 对于小文件，使用更低的音频码率
        if target_size_mb <= 150:
            audio_bitrate_kbps = min(audio_bitrate_kbps, 96)  # 限制音频码率为96kbps
        
        # 音频大小估算（字节）
        audio_size_bytes = (audio_bitrate_kbps * 1000 / 8) * duration
        
        # 视频可用大小（字节）
        video_size_bytes = target_size_bytes - audio_size_bytes
        
        # 计算视频码率（kbps）
        video_bitrate_kbps = (video_size_bytes * 8) / (duration * 1000)
        
        # 对于小目标文件，留更多余量（减少20%）
        if target_size_mb <= 150:
            video_bitrate_kbps *= 0.80
        else:
            video_bitrate_kbps *= 0.85
        
        return max(int(video_bitrate_kbps), 80)  # 最低80kbps
    
    def get_optimal_resolution(self, width, height, target_bitrate):
        """根据码率获取最优分辨率"""
        # 常见分辨率和推荐码率对应表（kbps）- 针对小文件优化
        resolutions = [
            (1920, 1080, 2500),  # 1080p
            (1280, 720, 1200),   # 720p - 降低要求
            (960, 540, 600),     # 540p - 降低要求
            (854, 480, 350),     # 480p - 降低要求
            (640, 360, 200),     # 360p - 降低要求
            (480, 270, 120),     # 270p - 新增
            (426, 240, 80),      # 240p - 降低要求
        ]
        
        # 如果目标码率很低，选择较小的分辨率
        for res_width, res_height, min_bitrate in resolutions:
            if target_bitrate >= min_bitrate and res_width <= width and res_height <= height:
                return res_width, res_height
        
        # 如果码率太低，使用最小分辨率
        return 426, 240
    
    def format_time(self, seconds):
        """格式化时间显示"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def convert_with_progress(self, input_path, output_path, video_bitrate, audio_bitrate, 
                            width, height, duration):
        """转换视频并显示进度"""
        cmd = [
            'ffmpeg', '-i', str(input_path),
            '-c:v', 'libx264',           # 视频编码器
            '-preset', 'medium',          # 编码预设（平衡速度和质量）
            '-crf', '23',                # 质量参数
            '-maxrate', f'{video_bitrate}k',  # 最大码率
            '-bufsize', f'{video_bitrate * 2}k',  # 缓冲区大小
            '-vf', f'scale={width}:{height}',     # 分辨率
            '-c:a', 'aac',               # 音频编码器
            '-b:a', f'{audio_bitrate}k', # 音频码率
            '-movflags', '+faststart',   # 优化网络播放
            '-y',                        # 覆盖输出文件
            str(output_path)
        ]
        
        print(f"🔄 开始转换...")
        print(f"📊 目标视频码率: {video_bitrate}kbps")
        print(f"📐 输出分辨率: {width}x{height}")
        print(f"🎵 音频码率: {audio_bitrate}kbps")
        print(f"⏱️  预计时长: {self.format_time(duration)}")
        print("=" * 60)
        
        # 启动FFmpeg进程
        process = subprocess.Popen(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT, 
            universal_newlines=True,
            bufsize=1
        )
        
        # 监控进度
        start_time = time.time()
        last_update = 0
        
        while True:
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            
            if output:
                # 解析时间进度
                time_match = re.search(r'time=(\d+):(\d+):(\d+\.\d+)', output)
                if time_match:
                    hours = int(time_match.group(1))
                    minutes = int(time_match.group(2))
                    seconds = float(time_match.group(3))
                    current_time = hours * 3600 + minutes * 60 + seconds
                    
                    # 每秒更新一次进度
                    now = time.time()
                    if now - last_update >= 1.0:
                        last_update = now
                        
                        if duration > 0:
                            progress = min(current_time / duration * 100, 100)
                            elapsed = now - start_time
                            
                            if progress > 0:
                                eta = elapsed * (100 - progress) / progress
                                speed = current_time / elapsed if elapsed > 0 else 0
                                
                                print(f"\r⏳ 进度: {progress:.1f}% | "
                                      f"已处理: {self.format_time(current_time)} | "
                                      f"已用时: {elapsed:.0f}s | "
                                      f"预计剩余: {eta:.0f}s | "
                                      f"速度: {speed:.1f}x", end='', flush=True)
        
        print()  # 换行
        
        # 检查转换结果
        return_code = process.poll()
        if return_code == 0:
            return True
        else:
            print(f"❌ 转换失败，返回码: {return_code}")
            return False
    
    def convert_ts_to_mp4(self, input_path, output_path=None, target_size_mb=500):
        """主转换函数"""
        input_path = Path(input_path)
        
        if not input_path.exists():
            print(f"❌ 输入文件不存在: {input_path}")
            return False
        
        # 设置输出路径
        if output_path is None:
            output_path = input_path.with_suffix('.mp4')
        else:
            output_path = Path(output_path)
        
        print(f"🎬 TS转MP4转换器")
        print("=" * 60)
        print(f"📁 输入文件: {input_path}")
        print(f"📁 输出文件: {output_path}")
        print(f"🎯 目标大小: {target_size_mb}MB")
        print("=" * 60)
        
        # 获取视频信息
        print("📊 分析视频文件...")
        video_info = self.get_video_info(input_path)
        if not video_info:
            return False
        
        duration = video_info['duration']
        current_size_mb = video_info['file_size'] / (1024 * 1024)
        width = video_info['width']
        height = video_info['height']
        fps = video_info['fps']
        current_bitrate_kbps = video_info['current_bitrate'] / 1000
        
        print(f"⏱️  时长: {self.format_time(duration)}")
        print(f"📏 分辨率: {width}x{height}")
        print(f"🎬 帧率: {fps:.1f}fps")
        print(f"💾 当前大小: {current_size_mb:.1f}MB")
        print(f"📊 当前码率: {current_bitrate_kbps:.0f}kbps")
        
        # 计算目标码率 - 根据文件大小调整音频码率
        audio_bitrate = 96 if target_size_mb <= 150 else 128  # 小文件使用96kbps音频码率
        target_video_bitrate = self.calculate_target_bitrate(duration, target_size_mb, audio_bitrate)
        print(f"🎯 计算目标视频码率: {target_video_bitrate}kbps")
        
        # 获取最优分辨率
        optimal_width, optimal_height = self.get_optimal_resolution(width, height, target_video_bitrate)
        if optimal_width != width or optimal_height != height:
            print(f"📐 调整分辨率: {width}x{height} → {optimal_width}x{optimal_height}")
            print(f"💡 原因: 码率较低，降低分辨率以保证质量")
        
        # 显示压缩预估
        compression_ratio = target_size_mb / current_size_mb if current_size_mb > 0 else 1
        print(f"📉 预计压缩比: {compression_ratio:.2f} ({current_size_mb:.1f}MB → {target_size_mb}MB)")
        
        print("=" * 60)
        
        # 执行转换
        success = self.convert_with_progress(
            input_path, output_path, target_video_bitrate, audio_bitrate,
            optimal_width, optimal_height, duration
        )
        
        if success and output_path.exists():
            output_size_mb = output_path.stat().st_size / (1024 * 1024)
            print("=" * 60)
            print(f"✅ 转换完成!")
            print(f"📁 输出文件: {output_path}")
            print(f"💾 输出大小: {output_size_mb:.1f}MB")
            
            if current_size_mb > 0:
                actual_compression = (1 - output_size_mb/current_size_mb) * 100
                print(f"📉 实际压缩率: {actual_compression:.1f}%")
            
            if output_size_mb <= target_size_mb:
                print(f"🎯 ✅ 文件大小符合要求 ({output_size_mb:.1f}MB ≤ {target_size_mb}MB)")
            else:
                print(f"⚠️  文件大小超出目标 ({output_size_mb:.1f}MB > {target_size_mb}MB)")
                print("💡 建议: 可以尝试更低的目标大小重新转换")
            
            print(f"🎉 转换成功! 可以使用任何视频播放器播放MP4文件")
            return True
        else:
            print("❌ 转换失败")
            return False

def main():
    # 指定的输入文件
    input_file = "downloads/AI安全全球挑战赛-完整版-BCO-0917_LD.ts"
    target_size = 100  # 目标大小100MB
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"❌ 输入文件不存在: {input_file}")
        print("请确保文件路径正确")
        sys.exit(1)
    
    # 创建转换器实例
    converter = TSToMP4Converter()
    
    # 生成输出文件名
    input_path = Path(input_file)
    output_file = input_path.stem + "_100MB.mp4"
    
    print(f"🚀 开始转换任务")
    print(f"📂 工作目录: {os.getcwd()}")
    
    # 执行转换
    success = converter.convert_ts_to_mp4(
        input_path=input_file,
        output_path=output_file,
        target_size_mb=target_size
    )
    
    if success:
        print(f"\n🎉 任务完成!")
        print(f"📁 输出文件: {output_file}")
        print(f"💡 提示: 可以使用VLC、QuickTime等播放器播放")
    else:
        print(f"\n💥 转换失败!")
        sys.exit(1)

if __name__ == "__main__":
    main()