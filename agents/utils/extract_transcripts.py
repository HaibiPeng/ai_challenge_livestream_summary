#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
转录文本提取脚本
从转录结果JSON文件中提取第一个transcript的text字段，并合并保存为txt文件
"""

import json
import os
import re
from pathlib import Path
from typing import List, Tuple, Optional
from datetime import datetime


class TranscriptExtractor:
    """转录文本提取器"""
    
    def __init__(self, input_dir: str):
        """
        初始化提取器
        
        Args:
            input_dir: 包含JSON文件的目录路径
        """
        self.input_dir = Path(input_dir)
        if not self.input_dir.exists():
            raise FileNotFoundError(f"目录不存在: {input_dir}")
    
    def get_json_files(self) -> List[Path]:
        """
        获取目录中所有JSON文件，按文件名排序
        
        Returns:
            排序后的JSON文件路径列表
        """
        json_files = list(self.input_dir.glob("*.json"))
        
        # 按文件名中的数字排序
        def extract_number(file_path: Path) -> int:
            """从文件名中提取数字用于排序"""
            match = re.search(r'_(\d+)_transcription\.json$', file_path.name)
            return int(match.group(1)) if match else 0
        
        json_files.sort(key=extract_number)
        return json_files
    
    def extract_first_transcript_text(self, json_file: Path) -> Optional[str]:
        """
        从JSON文件中提取第一个transcript的text字段
        
        Args:
            json_file: JSON文件路径
            
        Returns:
            提取的文本内容，如果失败返回None
        """
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 检查是否有transcripts字段
            if 'transcripts' not in data:
                print(f"⚠️  文件 {json_file.name} 中没有找到 'transcripts' 字段")
                return None
            
            transcripts = data['transcripts']
            if not transcripts or len(transcripts) == 0:
                print(f"⚠️  文件 {json_file.name} 中 'transcripts' 字段为空")
                return None
            
            # 获取第一个transcript的text字段
            first_transcript = transcripts[0]
            if 'text' not in first_transcript:
                print(f"⚠️  文件 {json_file.name} 的第一个transcript中没有 'text' 字段")
                return None
            
            text = first_transcript['text']
            print(f"✅ 成功提取 {json_file.name}: {len(text)} 字符")
            return text
            
        except json.JSONDecodeError as e:
            print(f"❌ JSON解析错误 {json_file.name}: {e}")
            return None
        except Exception as e:
            print(f"❌ 读取文件错误 {json_file.name}: {e}")
            return None
    
    def extract_all_transcripts(self) -> List[Tuple[str, str]]:
        """
        提取所有JSON文件中的转录文本
        
        Returns:
            (文件名, 文本内容) 的列表
        """
        json_files = self.get_json_files()
        if not json_files:
            print("❌ 没有找到JSON文件")
            return []
        
        print(f"📂 找到 {len(json_files)} 个JSON文件")
        print("=" * 60)
        
        results = []
        for json_file in json_files:
            text = self.extract_first_transcript_text(json_file)
            if text:
                results.append((json_file.name, text))
        
        print("=" * 60)
        print(f"📊 成功提取 {len(results)} 个文件的转录文本")
        return results
    
    def save_merged_text(self, transcripts: List[Tuple[str, str]], output_file: str = None) -> str:
        """
        将提取的文本合并并保存为txt文件
        
        Args:
            transcripts: (文件名, 文本内容) 的列表
            output_file: 输出文件路径，如果为None则自动生成
            
        Returns:
            保存的文件路径
        """
        if not transcripts:
            raise ValueError("没有可保存的转录文本")
        
        # 生成输出文件名
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"merged_transcripts_{timestamp}.txt"
        
        output_path = Path(output_file)
        if not output_path.is_absolute():
            output_path = self.input_dir.parent / output_file
        
        # 合并文本内容
        merged_content = []
        merged_content.append("=" * 80)
        merged_content.append("转录文本合并结果")
        merged_content.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        merged_content.append(f"源文件数量: {len(transcripts)}")
        merged_content.append("=" * 80)
        merged_content.append("")
        
        for i, (filename, text) in enumerate(transcripts, 1):
            merged_content.append(f"[{i:02d}] {filename}")
            merged_content.append("-" * 60)
            merged_content.append(text)
            merged_content.append("")
            merged_content.append("")
        
        # 保存文件
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(merged_content))
            
            print(f"💾 合并文本已保存到: {output_path.absolute()}")
            print(f"📄 总字符数: {sum(len(text) for _, text in transcripts):,}")
            return str(output_path.absolute())
            
        except Exception as e:
            print(f"❌ 保存文件失败: {e}")
            raise
    
    def process(self, output_file: str = None) -> str:
        """
        执行完整的提取和合并流程
        
        Args:
            output_file: 输出文件路径
            
        Returns:
            保存的文件路径
        """
        print("🎯 转录文本提取脚本")
        print("=" * 60)
        print(f"📂 输入目录: {self.input_dir.absolute()}")
        
        # 提取所有转录文本
        transcripts = self.extract_all_transcripts()
        
        if not transcripts:
            print("❌ 没有成功提取到任何转录文本")
            return ""
        
        # 保存合并结果
        output_path = self.save_merged_text(transcripts, output_file)
        
        print("\n🎉 转录文本提取完成!")
        return output_path


def main():
    """主函数"""
    # 转录结果目录
    transcription_dir = "/Users/photographb/Desktop/projects/video-download/transcription_results"
    
    try:
        # 创建提取器
        extractor = TranscriptExtractor(transcription_dir)
        
        # 执行提取和合并
        output_file = extractor.process()
        
        if output_file:
            print(f"\n📁 输出文件: {output_file}")
        
    except Exception as e:
        print(f"❌ 脚本执行失败: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())