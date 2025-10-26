#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云通义千问Audio模型批量音频转录脚本
功能：批量转录多个音频文件，提取文本内容并保存为txt文件
"""

import dashscope
from http import HTTPStatus
from dashscope.audio.asr import Transcription
import json
import os
import re
import time
import csv
from datetime import datetime
from typing import Dict, List, Any
from pathlib import Path

class QwenAudioTranscriber:
    def __init__(self, api_key: str = None):
        """
        初始化阿里云Audio转录器
        
        Args:
            api_key: 阿里云API密钥，如果不提供则从环境变量DASHSCOPE_API_KEY获取
        """
        if api_key:
            dashscope.api_key = api_key
        elif os.getenv('DASHSCOPE_API_KEY'):
            dashscope.api_key = os.getenv('DASHSCOPE_API_KEY')
        else:
            raise ValueError("请设置DASHSCOPE_API_KEY环境变量或提供api_key参数")
        
        self.model = "paraformer-8k-v2"
        
    def batch_transcribe_all(self, audio_urls: List[str]) -> Dict[str, Any]:
        """
        一次性转录所有音频文件
        
        Args:
            audio_urls: 音频文件URL列表
            
        Returns:
            包含所有转录结果的字典
        """
        print(f"🎵 开始批量转录 {len(audio_urls)} 个音频文件")
        print("🔄 正在进行音频转录...")
        
        try:
            # 使用paraformer-v2异步转录API，一次性处理所有URL
            task_response = Transcription.async_call(
                model=self.model,
                file_urls=audio_urls,
                language_hints=['zh', 'en']  # 支持中英文
            )
            
            print(f"📋 任务ID: {task_response.output.task_id}")
            print("⏳ 等待转录完成...")
            
            # 等待转录完成
            transcribe_response = Transcription.wait(task=task_response.output.task_id)
            
            if transcribe_response.status_code == HTTPStatus.OK:
                print("✅ 批量音频转录完成")
                
                return {
                    "transcription_result": transcribe_response.output,
                    "audio_urls": audio_urls,
                    "transcription_time": datetime.now().isoformat(),
                    "success": True,
                    "task_id": task_response.output.task_id,
                    "total_files": len(audio_urls)
                }
            else:
                raise Exception(f"转录失败: 状态码 {transcribe_response.status_code}")
            
        except Exception as e:
            print(f"❌ 批量音频转录失败: {e}")
            return {
                "transcription_result": f"转录失败: {str(e)}",
                "audio_urls": audio_urls,
                "transcription_time": datetime.now().isoformat(),
                "success": False,
                "error": str(e),
                "total_files": len(audio_urls)
            }
    
    


    def save_transcription_json(self, result: Dict[str, Any]) -> str:
        """
        保存批量转录结果为JSON文件
        
        Args:
            result: 批量转录结果
            
        Returns:
            保存的文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"batch_transcription_result_{timestamp}.json"
        filepath = os.path.join(os.getcwd(), filename)
        
        # 创建完整的结果数据
        output_data = {
            "metadata": {
                "transcription_time": result['transcription_time'],
                "total_files": result['total_files'],
                "success": result['success'],
                "task_id": result.get('task_id', ''),
                "model": self.model,
                "generated_time": timestamp
            },
            "audio_urls": result['audio_urls'],
            "transcription_result": result['transcription_result']
        }
        
        if not result['success']:
            output_data["error"] = result.get('error', '')
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=4)
        
        print(f"💾 已保存JSON结果: {filename}")
        return filepath

def load_audio_urls_from_csv(csv_file_path: str = "export_urls.csv") -> List[str]:
    """
    从CSV文件中读取音频OSS地址
    
    Args:
        csv_file_path: CSV文件路径，默认为当前目录下的export_urls.csv
        
    Returns:
        音频URL列表
    """
    audio_urls = []
    
    try:
        # 检查文件是否存在
        if not os.path.exists(csv_file_path):
            print(f"❌ CSV文件不存在: {csv_file_path}")
            return []
        
        # 读取CSV文件
        with open(csv_file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.DictReader(file)
            
            for row in csv_reader:
                if 'url' in row and row['url'].strip():
                    audio_urls.append(row['url'].strip())
        
        print(f"✅ 成功从 {csv_file_path} 读取到 {len(audio_urls)} 个音频URL")
        return audio_urls
        
    except Exception as e:
        print(f"❌ 读取CSV文件失败: {e}")
        return []

# OSS音频文件地址列表 - 将从CSV文件中自动读取
oss_files = []

def main():
    """主函数 - 批量处理音频文件"""
    # 配置API密钥
    api_key = os.getenv('DASHSCOPE_API_KEY')
    if not api_key:
        print("❌ 错误: 请设置环境变量 DASHSCOPE_API_KEY")
        print("💡 提示: export DASHSCOPE_API_KEY='your_api_key_here'")
        return
    
    dashscope.api_key = api_key
    
    # 从CSV文件读取音频URL
    print("📂 正在从CSV文件读取音频URL...")
    audio_urls = load_audio_urls_from_csv("export_urls_audio.csv")
    
    # 检查是否有音频文件需要处理
    if not audio_urls:
        print("⚠️  警告: 未能从CSV文件中读取到音频URL")
        print("💡 请确保 export_urls.csv 文件存在且包含有效的音频URL")
        print("📝 CSV文件格式应为:")
        print("   object,url")
        print("   filename1,https://your-bucket.oss-cn-region.aliyuncs.com/audio1.mp3")
        print("   filename2,https://your-bucket.oss-cn-region.aliyuncs.com/audio2.mp3")
        return
    
    try:
        print("🎯 阿里云Paraformer-v2模型批量音频转录")
        print("=" * 60)
        print(f"📂 待处理音频数量: {len(audio_urls)}")
        
        # 创建转录器实例
        transcriber = QwenAudioTranscriber()
        
        # 一次性批量转录所有音频文件
        result = transcriber.batch_transcribe_all(audio_urls)
        
        # 保存转录结果为JSON文件
        json_file = transcriber.save_transcription_json(result)
        
        print("\n" + "=" * 60)
        print("📊 批量转录统计:")
        if result["success"]:
            print(f"✅ 成功转录: {result['total_files']} 个音频")
            print(f"📁 JSON结果文件: {json_file}")
            print("📋 转录结果详情:")
            print(json.dumps(result['transcription_result'], ensure_ascii=False, indent=2))
        else:
            print(f"❌ 转录失败: {result.get('error', '未知错误')}")
        
        print(f"\n🎉 批量转录完成!")
        
    except Exception as e:
        print(f"❌ 转录过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()