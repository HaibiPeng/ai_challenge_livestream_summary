#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频拆分工具
将指定的音频文件拆分为20个相等时长的MP3片段
"""

import os
import subprocess
import sys
from pathlib import Path

def get_audio_duration(audio_file):
    """
    获取音频文件的总时长（秒）
    """
    try:
        cmd = [
            'ffprobe', '-v', 'quiet', 
            '-show_entries', 'format=duration', 
            '-of', 'csv=p=0', 
            audio_file
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())
        return duration
    except subprocess.CalledProcessError as e:
        print(f"❌ 获取音频时长失败: {e}")
        return None
    except ValueError as e:
        print(f"❌ 解析音频时长失败: {e}")
        return None

def format_time(seconds):
    """
    将秒数转换为时:分:秒格式
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"

def split_audio(input_file, num_segments=20):
    """
    将音频文件拆分为指定数量的相等时长片段
    
    Args:
        input_file (str): 输入音频文件路径
        num_segments (int): 拆分的片段数量，默认20
    """
    print("🎵 音频拆分工具")
    print("=" * 60)
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"❌ 错误: 文件 '{input_file}' 不存在")
        return False
    
    # 获取音频总时长
    print(f"📁 输入文件: {input_file}")
    print("⏱️  正在获取音频时长...")
    
    total_duration = get_audio_duration(input_file)
    if total_duration is None:
        return False
    
    print(f"📊 音频总时长: {format_time(total_duration)} ({total_duration:.3f}秒)")
    
    # 计算每个片段的时长
    segment_duration = total_duration / num_segments
    print(f"✂️  将拆分为 {num_segments} 个片段，每个片段时长: {format_time(segment_duration)} ({segment_duration:.3f}秒)")
    
    # 创建输出目录
    input_path = Path(input_file)
    base_name = input_path.stem  # 不包含扩展名的文件名
    output_dir = input_path.parent / f"{base_name}_segments"
    output_dir.mkdir(exist_ok=True)
    
    print(f"📂 输出目录: {output_dir}")
    print("\n🚀 开始拆分音频...")
    
    # 拆分音频
    success_count = 0
    for i in range(num_segments):
        start_time = i * segment_duration
        
        # 输出文件名：音频_序号.mp3
        output_file = output_dir / f"{base_name}_{i+1:02d}.mp3"
        
        print(f"  📝 正在处理片段 {i+1:2d}/{num_segments}: {output_file.name}")
        print(f"     ⏰ 开始时间: {format_time(start_time)}")
        print(f"     ⏱️  片段时长: {format_time(segment_duration)}")
        
        # 构建ffmpeg命令
        cmd = [
            'ffmpeg', '-y',  # -y 覆盖输出文件
            '-i', input_file,  # 输入文件
            '-ss', str(start_time),  # 开始时间
            '-t', str(segment_duration),  # 持续时间
            '-c:a', 'mp3',  # 音频编码器
            '-b:a', '128k',  # 音频比特率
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
                print(f"     ✅ 完成 (文件大小: {file_size/1024/1024:.2f}MB)")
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
    
    if success_count == num_segments:
        print("✅ 所有片段拆分成功!")
        return True
    else:
        print(f"⚠️  有 {num_segments - success_count} 个片段拆分失败")
        return False

def main():
    """
    主函数
    """
    # 默认输入文件
    default_input = "AI安全全球挑战赛-完整版-BCO-0917_LD_audio.mp3"
    
    # 检查命令行参数
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        input_file = default_input
    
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
    
    # 执行拆分
    success = split_audio(input_file, num_segments=20)
    
    if success:
        print("\n🎊 任务完成!")
    else:
        print("\n💥 任务失败!")
        return False
    
    return True

if __name__ == "__main__":
    main()