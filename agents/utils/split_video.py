#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频拆分工具
将指定的视频文件拆分为指定数量的相等时长的MP4片段
支持本地文件和网络URL
"""

import os
import subprocess
import sys
import argparse
import tempfile
import requests
from pathlib import Path
from urllib.parse import urlparse

def download_video(url, output_path):
    """
    从网络URL下载视频文件
    
    Args:
        url (str): 视频URL
        output_path (str): 输出文件路径
    
    Returns:
        bool: 下载是否成功
    """
    try:
        print(f"🌐 正在下载视频: {url}")
        
        # 发送HTTP请求
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        # 获取文件大小
        total_size = int(response.headers.get('content-length', 0))
        downloaded_size = 0
        
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded_size += len(chunk)
                    
                    # 显示下载进度
                    if total_size > 0:
                        progress = (downloaded_size / total_size) * 100
                        print(f"\r📥 下载进度: {progress:.1f}% ({downloaded_size/1024/1024:.1f}MB/{total_size/1024/1024:.1f}MB)", end='')
        
        print(f"\n✅ 视频下载完成: {output_path}")
        return True
        
    except requests.RequestException as e:
        print(f"\n❌ 视频下载失败: {e}")
        return False
    except Exception as e:
        print(f"\n❌ 下载过程中发生错误: {e}")
        return False

def get_video_duration(video_file):
    """
    获取视频文件的总时长（秒）
    """
    try:
        cmd = [
            'ffprobe', '-v', 'quiet', 
            '-show_entries', 'format=duration', 
            '-of', 'csv=p=0', 
            video_file
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())
        return duration
    except subprocess.CalledProcessError as e:
        print(f"❌ 获取视频时长失败: {e}")
        return None
    except ValueError as e:
        print(f"❌ 解析视频时长失败: {e}")
        return None

def get_video_info(video_file):
    """
    获取视频文件的详细信息
    """
    try:
        cmd = [
            'ffprobe', '-v', 'quiet', 
            '-show_entries', 'stream=width,height,codec_name,bit_rate:format=duration,size', 
            '-of', 'csv=p=0', 
            video_file
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return None

def format_time(seconds):
    """
    将秒数转换为时:分:秒格式
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"

def format_file_size(size_bytes):
    """
    格式化文件大小显示
    """
    if size_bytes < 1024:
        return f"{size_bytes}B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes/1024:.1f}KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes/1024/1024:.1f}MB"
    else:
        return f"{size_bytes/1024/1024/1024:.1f}GB"

def split_video(input_file, num_segments=10, output_format='mp4', start_segment=1):
    """
    将视频文件拆分为指定数量的相等时长片段
    
    Args:
        input_file (str): 输入视频文件路径
        num_segments (int): 拆分的片段数量，默认10
        output_format (str): 输出格式，默认mp4
        start_segment (int): 起始段号，默认1
    
    Returns:
        bool: 拆分是否成功
    """
    print("🎬 视频拆分工具")
    print("=" * 60)
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"❌ 错误: 文件 '{input_file}' 不存在")
        return False
    
    # 获取视频总时长
    print(f"📁 输入文件: {input_file}")
    print("⏱️  正在获取视频信息...")
    
    total_duration = get_video_duration(input_file)
    if total_duration is None:
        return False
    
    # 获取文件大小
    file_size = os.path.getsize(input_file)
    print(f"📊 视频总时长: {format_time(total_duration)} ({total_duration:.3f}秒)")
    print(f"📦 文件大小: {format_file_size(file_size)}")
    
    # 计算每个片段的时长
    segment_duration = total_duration / num_segments
    print(f"✂️  将拆分为 {num_segments} 个片段，每个片段时长: {format_time(segment_duration)} ({segment_duration:.3f}秒)")
    
    # 计算实际要处理的片段范围
    end_segment = start_segment + num_segments - 1
    if start_segment > 1:
        print(f"🎯 从第 {start_segment} 段开始，到第 {end_segment} 段结束")
    
    # 创建输出目录
    input_path = Path(input_file)
    base_name = input_path.stem  # 不包含扩展名的文件名
    output_dir = input_path.parent / f"{base_name}_segments"
    output_dir.mkdir(exist_ok=True)
    
    print(f"📂 输出目录: {output_dir}")
    print(f"🎯 输出格式: {output_format.upper()}")
    print("\n🚀 开始拆分视频...")
    
    # 拆分视频
    success_count = 0
    total_output_size = 0
    
    for i in range(num_segments):
        segment_number = start_segment + i  # 实际的段号
        start_time = (segment_number - 1) * segment_duration  # 基于实际段号计算开始时间
        
        # 输出文件名：视频_序号.格式
        output_file = output_dir / f"{base_name}_{segment_number:02d}.{output_format}"
        
        # 检查文件是否已存在
        if output_file.exists():
            print(f"  ⏭️  跳过片段 {segment_number:2d}/{num_segments + start_segment - 1}: {output_file.name} (已存在)")
            success_count += 1
            total_output_size += output_file.stat().st_size
            continue
        
        print(f"  📝 正在处理片段 {segment_number:2d}/{num_segments + start_segment - 1}: {output_file.name}")
        print(f"     ⏰ 开始时间: {format_time(start_time)}")
        print(f"     ⏱️  片段时长: {format_time(segment_duration)}")
        
        # 构建ffmpeg命令
        cmd = [
            'ffmpeg', '-y',  # -y 覆盖输出文件
            '-i', input_file,  # 输入文件
            '-ss', str(start_time),  # 开始时间
            '-t', str(segment_duration),  # 持续时间
            '-c:v', 'libx264',  # 视频编码器
            '-c:a', 'aac',  # 音频编码器
            '-preset', 'medium',  # 编码预设
            '-crf', '23',  # 视频质量
            '-avoid_negative_ts', 'make_zero',  # 避免负时间戳
            str(output_file)
        ]
        
        try:
            # 执行ffmpeg命令
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                check=True
            )
            
            # 验证输出文件是否存在
            if output_file.exists():
                file_size = output_file.stat().st_size
                total_output_size += file_size
                print(f"     ✅ 完成 (文件大小: {format_file_size(file_size)})")
                success_count += 1
            else:
                print(f"     ❌ 失败: 输出文件未生成")
                
        except subprocess.CalledProcessError as e:
            print(f"     ❌ 失败: {e}")
            if e.stderr:
                print(f"     错误信息: {e.stderr}")
    
    print("\n" + "=" * 60)
    print(f"🎉 拆分完成!")
    print(f"📊 成功: {success_count}/{num_segments} 个片段")
    print(f"📂 输出目录: {output_dir}")
    print(f"📦 总输出大小: {format_file_size(total_output_size)}")
    
    if success_count == num_segments:
        print("✅ 所有片段拆分成功!")
        return True
    else:
        print(f"⚠️  有 {num_segments - success_count} 个片段拆分失败")
        return False

def is_url(string):
    """
    判断字符串是否为URL
    """
    try:
        result = urlparse(string)
        return all([result.scheme, result.netloc])
    except:
        return False

def main():
    """
    主函数
    """
    parser = argparse.ArgumentParser(
        description='视频拆分工具 - 将视频文件拆分为指定数量的相等时长片段',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 拆分本地视频文件为10个片段
  python3 split_video.py video.mp4 -n 10
  
  # 从第7段开始拆分3个片段（第7、8、9段）
  python3 split_video.py video.mp4 -n 3 -s 7
  
  # 从URL下载并拆分视频为5个片段
  python3 split_video.py https://example.com/video.mp4 -n 5
  
  # 指定输出格式为AVI
  python3 split_video.py video.mp4 -n 8 -f avi
  
  # 使用默认设置（10个片段，MP4格式）
  python3 split_video.py video.mp4
        """
    )
    
    parser.add_argument('input', 
                       help='输入视频文件路径或URL')
    parser.add_argument('-n', '--num-segments', 
                       type=int, 
                       default=10,
                       help='拆分的片段数量 (默认: 10)')
    parser.add_argument('-f', '--format', 
                       default='mp4',
                       choices=['mp4', 'avi', 'mkv', 'mov'],
                       help='输出视频格式 (默认: mp4)')
    parser.add_argument('-s', '--start-segment', 
                       type=int, 
                       default=1,
                       help='起始段号 (默认: 1)')
    parser.add_argument('--keep-temp', 
                       action='store_true',
                       help='保留临时下载文件')
    
    args = parser.parse_args()
    
    # 检查ffmpeg是否可用
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ 错误: 未找到ffmpeg，请确保已安装ffmpeg并添加到PATH")
        print("💡 安装提示:")
        print("   macOS: brew install ffmpeg")
        print("   Ubuntu: sudo apt install ffmpeg")
        print("   Windows: 下载并安装 https://ffmpeg.org/download.html")
        return False
    
    # 处理输入文件
    input_file = args.input
    temp_file = None
    
    # 如果是URL，先下载
    if is_url(input_file):
        # 创建临时文件
        temp_dir = tempfile.mkdtemp()
        filename = os.path.basename(urlparse(input_file).path) or "downloaded_video.mp4"
        temp_file = os.path.join(temp_dir, filename)
        
        # 下载视频
        if not download_video(input_file, temp_file):
            return False
        
        input_file = temp_file
    
    try:
        # 执行拆分
        success = split_video(input_file, args.num_segments, args.format, args.start_segment)
        
        if success:
            print("\n🎊 任务完成!")
        else:
            print("\n💥 任务失败!")
            return False
            
    finally:
        # 清理临时文件
        if temp_file and os.path.exists(temp_file) and not args.keep_temp:
            try:
                os.remove(temp_file)
                os.rmdir(os.path.dirname(temp_file))
                print(f"🗑️  已清理临时文件: {temp_file}")
            except:
                pass
    
    return True

if __name__ == "__main__":
    main()