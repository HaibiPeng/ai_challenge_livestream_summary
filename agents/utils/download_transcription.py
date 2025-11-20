#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
下载转录结果脚本
从阿里云通义千问Audio模型的转录结果中提取实际的转录文本
"""

import json
import requests
import os
import sys
from pathlib import Path

def download_transcription_result(json_file_path):
    """
    从转录结果JSON文件中下载实际的转录文本

    Args:
        json_file_path (str): 转录结果JSON文件路径

    Returns:
        dict: 包含转录文本的字典
    """
    try:
        # 读取转录结果文件
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 检查是否有转录结果
        if 'transcription_result' not in data:
            print("❌ 错误: 文件中没有转录结果")
            return None

        transcription_result = data['transcription_result']

        # 检查任务状态
        if transcription_result.get('task_status') != 'SUCCEEDED':
            print(f"❌ 错误: 转录任务未成功完成，状态: {transcription_result.get('task_status')}")
            return None

        # 获取转录URL
        results = transcription_result.get('results', [])
        if not results:
            print("❌ 错误: 没有转录结果")
            return None

        transcription_url = results[0].get('transcription_url')
        if not transcription_url:
            print("❌ 错误: 没有转录URL")
            return None

        print(f"📥 正在下载转录结果: {transcription_url}")

        # 下载转录结果
        response = requests.get(transcription_url)
        response.raise_for_status()

        transcription_data = response.json()

        # 保存转录文本
        output_file = json_file_path.replace('_transcription.json', '_text.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(transcription_data, f, ensure_ascii=False, indent=2)

        print(f"✅ 转录文本已保存到: {output_file}")

        # 提取并显示转录文本
        if 'transcripts' in transcription_data:
            transcripts = transcription_data['transcripts']
            full_text = ""
            for transcript in transcripts:
                if isinstance(transcript, dict) and 'text' in transcript:
                    full_text += transcript['text'] + " "

            if full_text:
                print(f"\n📝 转录文本摘要 (前500字符):")
                print(full_text[:500] + ("..." if len(full_text) > 500 else ""))

                # 保存纯文本版本
                text_file = json_file_path.replace('_transcription.json', '_text.txt')
                with open(text_file, 'w', encoding='utf-8') as f:
                    f.write(full_text)
                print(f"📄 纯文本已保存到: {text_file}")

        return transcription_data

    except Exception as e:
        print(f"❌ 下载转录结果时出现错误: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("使用方法: python3 download_transcription.py <转录结果JSON文件>")
        print("示例: python3 download_transcription.py AI安全前沿攻防技术_audio_transcription.json")
        return

    # 获取转录结果文件路径
    json_file_path = sys.argv[1]

    print("🎯 转录结果下载工具")
    print("=" * 50)

    # 下载转录结果
    result = download_transcription_result(json_file_path)

    if result:
        print("\n🎉 转录结果下载完成!")
    else:
        print("\n💥 转录结果下载失败!")
        sys.exit(1)

if __name__ == "__main__":
    main()