#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FFmpeg 音频提取脚本
从视频文件中提取音频并保存为MP3格式

使用方法:
    python3 extract_audio.py input.ts                           # 提取音频到 input_audio.mp3
    python3 extract_audio.py input.ts -o output.mp3             # 指定输出文件名
    python3 extract_audio.py input.ts -q high                   # 使用高质量设置
    python3 extract_audio.py input.ts -o output.mp3 -q medium   # 指定输出文件和质量
    python3 extract_audio.py --show-qualities                   # 显示所有音频质量选项

支持的视频格式: TS, MP4, AVI, MKV, MOV, WMV, FLV 等
输出格式: MP3 (最通用的音频格式)
"""

import os
import sys
import subprocess
import json
import re
import time
import signal
import argparse
from pathlib import Path

class AudioExtractor:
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
    
    def get_audio_info(self, input_path):
        """获取音频流信息"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', str(input_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)
            
            # 查找音频流
            audio_streams = []
            for stream in info['streams']:
                if stream['codec_type'] == 'audio':
                    audio_streams.append(stream)
            
            if not audio_streams:
                raise ValueError("未找到音频流")
            
            # 获取第一个音频流的信息
            audio_stream = audio_streams[0]
            
            # 提取关键信息
            duration = float(info['format']['duration'])
            file_size = int(info['format']['size'])
            
            # 音频信息
            codec = audio_stream.get('codec_name', 'unknown')
            sample_rate = int(audio_stream.get('sample_rate', 44100))
            channels = int(audio_stream.get('channels', 2))
            bitrate = int(audio_stream.get('bit_rate', 0))
            
            return {
                'duration': duration,
                'file_size': file_size,
                'audio_codec': codec,
                'sample_rate': sample_rate,
                'channels': channels,
                'bitrate': bitrate,
                'stream_count': len(audio_streams)
            }
            
        except Exception as e:
            print(f"❌ 获取音频信息失败: {e}")
            return None
    
    def format_time(self, seconds):
        """格式化时间显示"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def format_size(self, bytes_size):
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.1f}{unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.1f}TB"
    
    def get_quality_settings(self, quality='high'):
        """获取不同质量的音频设置"""
        quality_settings = {
            'high': {
                'bitrate': '320k',
                'sample_rate': '44100',
                'description': '高质量 (320kbps, 44.1kHz)'
            },
            'medium': {
                'bitrate': '192k',
                'sample_rate': '44100',
                'description': '中等质量 (192kbps, 44.1kHz)'
            },
            'standard': {
                'bitrate': '128k',
                'sample_rate': '44100',
                'description': '标准质量 (128kbps, 44.1kHz)'
            },
            'low': {
                'bitrate': '96k',
                'sample_rate': '22050',
                'description': '低质量 (96kbps, 22.05kHz)'
            }
        }
        return quality_settings.get(quality, quality_settings['standard'])
    
    def extract_with_progress(self, input_path, output_path, quality_settings, duration):
        """提取音频并显示进度"""
        cmd = [
            'ffmpeg', '-i', str(input_path),
            '-vn',                                    # 不包含视频
            '-acodec', 'libmp3lame',                 # MP3编码器
            '-ab', quality_settings['bitrate'],      # 音频码率
            '-ar', quality_settings['sample_rate'],  # 采样率
            '-ac', '2',                              # 立体声
            '-y',                                    # 覆盖输出文件
            str(output_path)
        ]
        
        print(f"🎵 开始提取音频...")
        print(f"📊 音频码率: {quality_settings['bitrate']}")
        print(f"🔊 采样率: {quality_settings['sample_rate']}Hz")
        print(f"📻 声道: 立体声")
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
                                
                                print(f"\r🎵 进度: {progress:.1f}% | "
                                      f"已处理: {self.format_time(current_time)} | "
                                      f"已用时: {elapsed:.0f}s | "
                                      f"预计剩余: {eta:.0f}s | "
                                      f"速度: {speed:.1f}x", end='', flush=True)
        
        print()  # 换行
        
        # 检查提取结果
        return_code = process.poll()
        if return_code == 0:
            return True
        else:
            print(f"❌ 音频提取失败，返回码: {return_code}")
            return False
    
    def extract_audio(self, input_path, output_path=None, quality='standard'):
        """主提取函数"""
        input_path = Path(input_path)
        
        if not input_path.exists():
            print(f"❌ 输入文件不存在: {input_path}")
            return False
        
        # 设置输出路径
        if output_path is None:
            output_path = input_path.with_suffix('.mp3')
        else:
            output_path = Path(output_path)
        
        # 获取质量设置
        quality_settings = self.get_quality_settings(quality)
        
        print(f"🎵 音频提取器")
        print("=" * 60)
        print(f"📁 输入文件: {input_path}")
        print(f"📁 输出文件: {output_path}")
        print(f"🎯 音频质量: {quality_settings['description']}")
        print("=" * 60)
        
        # 获取音频信息
        print("📊 分析音频流...")
        audio_info = self.get_audio_info(input_path)
        if not audio_info:
            return False
        
        duration = audio_info['duration']
        current_size_mb = audio_info['file_size'] / (1024 * 1024)
        codec = audio_info['audio_codec']
        sample_rate = audio_info['sample_rate']
        channels = audio_info['channels']
        bitrate_kbps = audio_info['bitrate'] / 1000 if audio_info['bitrate'] > 0 else 0
        stream_count = audio_info['stream_count']
        
        print(f"⏱️  时长: {self.format_time(duration)}")
        print(f"🎵 原始编码: {codec}")
        print(f"🔊 采样率: {sample_rate}Hz")
        print(f"📻 声道数: {channels}")
        if bitrate_kbps > 0:
            print(f"📊 原始码率: {bitrate_kbps:.0f}kbps")
        print(f"💾 文件大小: {current_size_mb:.1f}MB")
        if stream_count > 1:
            print(f"🎵 音频流数量: {stream_count} (将提取第一个)")
        
        # 估算输出文件大小
        target_bitrate = int(quality_settings['bitrate'].replace('k', ''))
        estimated_size_mb = (target_bitrate * duration) / (8 * 1024)  # 估算MB
        print(f"📈 预计输出大小: {estimated_size_mb:.1f}MB")
        
        print("=" * 60)
        
        # 执行提取
        success = self.extract_with_progress(
            input_path, output_path, quality_settings, duration
        )
        
        if success and output_path.exists():
            output_size_mb = output_path.stat().st_size / (1024 * 1024)
            print("=" * 60)
            print(f"✅ 音频提取完成!")
            print(f"📁 输出文件: {output_path}")
            print(f"💾 输出大小: {output_size_mb:.1f}MB")
            print(f"🎵 格式: MP3")
            print(f"📊 码率: {quality_settings['bitrate']}")
            print(f"🔊 采样率: {quality_settings['sample_rate']}Hz")
            
            if current_size_mb > 0:
                compression_ratio = output_size_mb / current_size_mb
                print(f"📉 大小比例: {compression_ratio:.2f} ({current_size_mb:.1f}MB → {output_size_mb:.1f}MB)")
            
            print(f"🎉 提取成功! 可以使用任何音频播放器播放MP3文件")
            return True
        else:
            print("❌ 音频提取失败")
            return False

def show_quality_options():
    """显示质量选项"""
    extractor = AudioExtractor()
    print("🎵 可用的音频质量选项:")
    print("=" * 50)
    
    qualities = ['high', 'medium', 'standard', 'low']
    for i, quality in enumerate(qualities, 1):
        settings = extractor.get_quality_settings(quality)
        print(f"{i}. {quality.upper()}: {settings['description']}")
    
    print("=" * 50)

def main():
    # 创建命令行参数解析器
    parser = argparse.ArgumentParser(
        description='FFmpeg 音频提取脚本 - 从视频文件中提取音频并保存为MP3格式',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  %(prog)s input.ts                           # 提取音频到 input_audio.mp3
  %(prog)s input.ts -o output.mp3             # 指定输出文件名
  %(prog)s input.ts -q high                   # 使用高质量设置
  %(prog)s input.ts -o output.mp3 -q medium   # 指定输出文件和质量

音频质量选项:
  high     - 高质量 (320kbps, 44.1kHz)
  medium   - 中等质量 (192kbps, 44.1kHz)
  standard - 标准质量 (128kbps, 44.1kHz) [默认]
  low      - 低质量 (96kbps, 22.05kHz)
        '''
    )
    
    # 添加命令行参数
    parser.add_argument(
        'input_file',
        help='输入视频文件路径 (支持TS、MP4、AVI等格式)'
    )
    
    parser.add_argument(
        '-o', '--output',
        dest='output_file',
        help='输出音频文件路径 (默认: 输入文件名_audio.mp3)'
    )
    
    parser.add_argument(
        '-q', '--quality',
        choices=['high', 'medium', 'standard', 'low'],
        default='standard',
        help='音频质量 (默认: standard)'
    )
    
    parser.add_argument(
        '--show-qualities',
        action='store_true',
        help='显示所有可用的音频质量选项并退出'
    )
    
    # 解析命令行参数
    args = parser.parse_args()
    
    # 如果只是显示质量选项
    if args.show_qualities:
        show_quality_options()
        return
    
    # 获取输入文件路径
    input_file = args.input_file
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"❌ 输入文件不存在: {input_file}")
        print("请确保文件路径正确")
        sys.exit(1)
    
    # 设置输出文件路径
    if args.output_file:
        output_file = args.output_file
    else:
        input_path = Path(input_file)
        output_file = input_path.stem + "_audio.mp3"
    
    # 获取音频质量
    quality = args.quality
    
    print(f"🚀 开始音频提取任务")
    print(f"📂 工作目录: {os.getcwd()}")
    print(f"🎯 使用质量: {quality.upper()}")
    
    # 创建提取器实例
    extractor = AudioExtractor()
    
    # 执行提取
    success = extractor.extract_audio(
        input_path=input_file,
        output_path=output_file,
        quality=quality
    )
    
    if success:
        print(f"\n🎉 任务完成!")
        print(f"📁 输出文件: {output_file}")
        print(f"💡 提示: 可以使用iTunes、VLC、QuickTime等播放器播放")
        print(f"🎵 格式: MP3 (最通用的音频格式)")
    else:
        print(f"\n💥 提取失败!")
        sys.exit(1)

if __name__ == "__main__":
    main()