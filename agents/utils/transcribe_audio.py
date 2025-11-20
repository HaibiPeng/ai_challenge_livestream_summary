#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频转录脚本
使用阿里云通义千问Audio模型对音频文件进行转录
"""

import dashscope
from http import HTTPStatus
from dashscope.audio.asr import Transcription
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
import oss2

def load_env():
    """加载环境变量"""
    env_file = Path(".env")
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                if line.strip() and not line.startswith("#"):
                    key, value = line.strip().split("=", 1)
                    os.environ[key] = value
        print("✅ 环境变量加载成功")
    else:
        print("⚠️  .env文件不存在")

def upload_to_oss(local_file_path, object_name=None):
    """
    上传文件到OSS

    Args:
        local_file_path (str): 本地文件路径
        object_name (str): OSS对象名称

    Returns:
        str: 文件的公网URL
    """
    try:
        # 从环境变量获取OSS配置
        access_key_id = os.getenv('OSS_ACCESS_KEY_ID')
        access_key_secret = os.getenv('OSS_ACCESS_KEY_SECRET')
        endpoint = os.getenv('OSS_ENDPOINT', 'https://oss-cn-hangzhou.aliyuncs.com')
        bucket_name = os.getenv('OSS_BUCKET_NAME')

        if not all([access_key_id, access_key_secret, bucket_name]):
            print("❌ 错误: 请在.env文件中设置OSS相关环境变量")
            return None

        # 创建Auth对象
        auth = oss2.Auth(access_key_id, access_key_secret)

        # 创建Bucket对象
        bucket = oss2.Bucket(auth, endpoint, bucket_name)

        # 如果没有指定object_name，则使用文件名
        if object_name is None:
            object_name = Path(local_file_path).name

        print(f"📤 正在上传文件到OSS: {object_name}")

        # 上传文件
        bucket.put_object_from_file(object_name, local_file_path)

        # 生成公网URL
        url = f"https://{bucket_name}.{endpoint.replace('https://', '')}/{object_name}"

        print(f"✅ 文件上传成功: {url}")
        return url

    except Exception as e:
        print(f"❌ 文件上传失败: {e}")
        return None

def transcribe_audio(audio_file_path):
    """
    转录音频文件

    Args:
        audio_file_path (str): 音频文件路径

    Returns:
        dict: 转录结果
    """
    # 检查API密钥
    api_key = os.getenv('DASHSCOPE_API_KEY')
    if not api_key:
        print("❌ 错误: 未设置DASHSCOPE_API_KEY环境变量")
        print("请在.env文件中设置DASHSCOPE_API_KEY")
        return None

    dashscope.api_key = api_key

    # 检查文件是否存在
    if not os.path.exists(audio_file_path):
        print(f"❌ 错误: 音频文件不存在: {audio_file_path}")
        return None

    print(f"🎵 开始处理音频文件: {audio_file_path}")
    print(f"📁 文件大小: {os.path.getsize(audio_file_path) / (1024*1024):.1f} MB")

    # 上传文件到OSS获取URL
    print("🔄 正在上传文件到OSS...")
    audio_url = upload_to_oss(audio_file_path)

    if not audio_url:
        print("❌ 文件上传失败，无法进行转录")
        return None

    try:
        # 使用paraformer-v2模型进行转录
        model = "paraformer-8k-v2"
        print(f"🤖 使用模型: {model}")

        print("🔄 正在进行音频转录...")

        # 调用转录API
        task_response = Transcription.async_call(
            model=model,
            file_urls=[audio_url],  # 使用OSS URL
            language_hints=['zh', 'en']  # 支持中英文
        )

        print(f"📋 任务ID: {task_response.output.task_id}")
        print("⏳ 等待转录完成...")

        # 等待转录完成
        transcribe_response = Transcription.wait(task=task_response.output.task_id)

        if transcribe_response.status_code == HTTPStatus.OK:
            print("✅ 音频转录完成")

            # 保存结果
            result = {
                "task_id": task_response.output.task_id,
                "audio_file": audio_file_path,
                "audio_url": audio_url,
                "transcription_result": transcribe_response.output,
                "transcription_time": datetime.now().isoformat()
            }

            return result
        else:
            print(f"❌ 转录失败: 状态码 {transcribe_response.status_code}")
            return None

    except Exception as e:
        print(f"❌ 转录过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
        return None

def save_result(result, output_file=None):
    """
    保存转录结果

    Args:
        result (dict): 转录结果
        output_file (str): 输出文件路径
    """
    if not result:
        return

    if not output_file:
        # 生成默认输出文件名
        audio_file = Path(result['audio_file'])
        output_file = f"{audio_file.stem}_transcription.json"

    # 确保输出目录存在
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 保存结果
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"💾 转录结果已保存到: {output_file}")

    # 打印转录文本摘要
    if 'transcription_result' in result:
        transcription_data = result['transcription_result']
        if 'transcripts' in transcription_data:
            transcripts = transcription_data['transcripts']
            if transcripts:
                # 合并所有转录文本
                full_text = ""
                for transcript in transcripts:
                    if isinstance(transcript, dict) and 'text' in transcript:
                        full_text += transcript['text'] + " "

                if full_text:
                    print(f"\n📝 转录文本摘要 (前500字符):")
                    print(full_text[:500] + ("..." if len(full_text) > 500 else ""))

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("使用方法: python3 transcribe_audio.py <音频文件路径> [输出文件路径]")
        print("示例: python3 transcribe_audio.py files/AI安全前沿攻防技术_audio.mp3")
        return

    # 加载环境变量
    load_env()

    # 获取音频文件路径
    audio_file_path = sys.argv[1]
    output_file_path = sys.argv[2] if len(sys.argv) > 2 else None

    print("🎯 音频转录工具")
    print("=" * 50)

    # 执行转录
    result = transcribe_audio(audio_file_path)

    if result:
        # 保存结果
        save_result(result, output_file_path)
        print("\n🎉 转录任务完成!")
    else:
        print("\n💥 转录任务失败!")
        sys.exit(1)

if __name__ == "__main__":
    main()