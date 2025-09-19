#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频分析流程集成脚本
完整流程：调用大模型分析音频 → 保存分析结果 → 下载分析文件 → 合并文本

整合了以下功能：
1. 批量音频转录 (audio_analysis_qwen.py)
2. 下载转录结果 (download_transcription_results.py)
3. 提取合并文本 (extract_transcripts.py)
"""

import os
import sys
import json
import time
import re
import requests
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from urllib.parse import urlparse, unquote
from concurrent.futures import ThreadPoolExecutor, as_completed

# 导入阿里云SDK
try:
    import dashscope
    from dashscope.audio.asr import Transcription
    from http import HTTPStatus
except ImportError:
    print("❌ 请安装阿里云SDK: pip install dashscope")
    sys.exit(1)


class ProgressTracker:
    """进度跟踪器"""
    def __init__(self, total: int, task_name: str = "处理"):
        self.total = total
        self.completed = 0
        self.failed = 0
        self.task_name = task_name
        self.lock = threading.Lock()
        self.start_time = time.time()
    
    def update(self, success: bool = True):
        """更新进度"""
        with self.lock:
            if success:
                self.completed += 1
            else:
                self.failed += 1
            self._print_progress()
    
    def _print_progress(self):
        """打印进度"""
        total_processed = self.completed + self.failed
        percentage = (total_processed / self.total) * 100
        elapsed = time.time() - self.start_time
        
        if total_processed > 0:
            eta = (elapsed / total_processed) * (self.total - total_processed)
            eta_str = f"ETA: {eta:.0f}s" if eta > 0 else "完成"
        else:
            eta_str = "计算中..."
        
        # 创建进度条
        bar_length = 30
        filled_length = int(bar_length * total_processed / self.total)
        bar = '█' * filled_length + '░' * (bar_length - filled_length)
        
        print(f"\r{self.task_name}: [{bar}] {percentage:.1f}% ({total_processed}/{self.total}) {eta_str}", end="")


class AudioAnalysisPipeline:
    """音频分析流程管道"""
    
    def __init__(self, api_key: str = None, output_dir: str = "analysis_output"):
        """
        初始化音频分析流程
        
        Args:
            api_key: 阿里云API密钥
            output_dir: 输出目录
        """
        # 设置API密钥
        if api_key:
            dashscope.api_key = api_key
        elif os.getenv('DASHSCOPE_API_KEY'):
            dashscope.api_key = os.getenv('DASHSCOPE_API_KEY')
        else:
            raise ValueError("请设置DASHSCOPE_API_KEY环境变量或提供api_key参数")
        
        # 设置输出目录
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # 创建子目录
        self.batch_results_dir = self.output_dir / "batch_results"
        self.transcription_results_dir = self.output_dir / "transcription_results"
        self.merged_texts_dir = self.output_dir / "merged_texts"
        
        for dir_path in [self.batch_results_dir, self.transcription_results_dir, self.merged_texts_dir]:
            dir_path.mkdir(exist_ok=True)
        
        # 设置模型
        self.model = "paraformer-8k-v2"
        
        # 初始化session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def log_step(self, step: str, message: str):
        """记录步骤日志"""
        timestamp = time.strftime("%H:%M:%S")
        print(f"[{timestamp}] {step}: {message}")
    
    # ==================== 步骤1: 批量音频转录 ====================
    
    def upload_audio_files(self, audio_files: List[Path]) -> List[str]:
        """
        上传音频文件并获取URL列表
        
        Args:
            audio_files: 音频文件路径列表
            
        Returns:
            上传后的音频文件URL列表
        """
        self.log_step("上传", f"开始上传 {len(audio_files)} 个音频文件")
        
        audio_urls = []
        progress = ProgressTracker(len(audio_files), "上传音频")
        
        for audio_file in audio_files:
            try:
                # 这里需要实现文件上传逻辑
                # 由于阿里云的具体上传API可能需要OSS等服务，这里使用本地文件路径
                # 在实际使用中，需要将文件上传到可访问的URL
                audio_url = f"file://{audio_file.absolute()}"
                audio_urls.append(audio_url)
                progress.update(True)
            except Exception as e:
                self.log_step("上传", f"上传失败 {audio_file.name}: {e}")
                progress.update(False)
        
        print()  # 换行
        self.log_step("上传", f"✅ 上传完成，成功: {len(audio_urls)} 个")
        return audio_urls
    
    def batch_transcribe_audio(self, audio_files: List[Path]) -> Optional[Dict]:
        """
        批量转录音频文件
        
        Args:
            audio_files: 音频文件路径列表
            
        Returns:
            批量转录结果，失败返回None
        """
        self.log_step("转录", f"开始批量转录 {len(audio_files)} 个音频文件")
        
        # 上传音频文件（实际项目中需要上传到云存储）
        audio_urls = []
        for audio_file in audio_files:
            # 这里使用本地文件路径，实际使用时需要上传到OSS等云存储
            audio_urls.append(str(audio_file.absolute()))
        
        try:
            # 调用批量转录API
            self.log_step("转录", "正在调用阿里云批量转录API...")
            
            response = Transcription.async_call(
                model=self.model,
                file_urls=audio_urls,
                language_hints=['zh', 'en']
            )
            
            if response.status_code == HTTPStatus.OK:
                result = response.output
                task_id = result.get('task_id')
                
                if task_id:
                    self.log_step("转录", f"✅ 批量转录任务已提交，任务ID: {task_id}")
                    
                    # 保存批量结果
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    batch_result_file = self.batch_results_dir / f"batch_transcription_result_{timestamp}.json"
                    
                    with open(batch_result_file, 'w', encoding='utf-8') as f:
                        json.dump(result, f, ensure_ascii=False, indent=2)
                    
                    self.log_step("转录", f"批量结果已保存: {batch_result_file}")
                    return result
                else:
                    print("❌ 未获取到任务ID")
                    return None
            else:
                print(f"❌ 批量转录失败: {response.message}")
                return None
                
        except Exception as e:
            print(f"❌ 批量转录异常: {e}")
            return None
    
    # ==================== 步骤2: 下载转录结果 ====================
    
    def extract_transcription_urls(self, batch_result: Dict) -> List[Dict[str, str]]:
        """
        从批量结果中提取转录URL信息
        
        Args:
            batch_result: 批量转录结果
            
        Returns:
            包含文件名和URL的字典列表
        """
        urls_info = []
        
        try:
            # 根据实际的API响应结构提取URL
            # 这里需要根据阿里云实际返回的数据结构进行调整
            if 'file_urls' in batch_result:
                for i, file_url in enumerate(batch_result['file_urls']):
                    if 'transcription_url' in file_url:
                        urls_info.append({
                            'file_name': f"audio_{i+1:02d}",
                            'transcription_url': file_url['transcription_url']
                        })
            
            self.log_step("提取", f"提取到 {len(urls_info)} 个转录URL")
            return urls_info
            
        except Exception as e:
            print(f"❌ 提取转录URL失败: {e}")
            return []
    
    def download_single_transcription(self, url_info: Dict[str, str], 
                                    progress_tracker: ProgressTracker = None,
                                    max_retries: int = 3) -> Dict[str, Any]:
        """
        下载单个转录结果
        
        Args:
            url_info: 包含文件名和URL的字典
            progress_tracker: 进度跟踪器
            max_retries: 最大重试次数
            
        Returns:
            下载结果字典
        """
        file_name = url_info['file_name']
        transcription_url = url_info['transcription_url']
        
        for attempt in range(max_retries):
            try:
                response = self.session.get(transcription_url, timeout=30)
                response.raise_for_status()
                
                # 解析JSON内容
                transcription_data = response.json()
                
                # 保存到文件
                output_file = self.transcription_results_dir / f"{file_name}_transcription.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(transcription_data, f, ensure_ascii=False, indent=2)
                
                if progress_tracker:
                    progress_tracker.update(True)
                
                return {
                    'success': True,
                    'file_name': file_name,
                    'output_file': str(output_file),
                    'size': len(response.content)
                }
                
            except Exception as e:
                if attempt == max_retries - 1:
                    if progress_tracker:
                        progress_tracker.update(False)
                    return {
                        'success': False,
                        'file_name': file_name,
                        'error': str(e)
                    }
                time.sleep(1)
    
    def download_all_transcriptions(self, batch_result: Dict, max_workers: int = 5) -> Dict[str, Any]:
        """
        下载所有转录结果
        
        Args:
            batch_result: 批量转录结果
            max_workers: 最大并发数
            
        Returns:
            下载结果统计
        """
        self.log_step("下载", "开始下载转录结果")
        
        # 提取转录URL
        urls_info = self.extract_transcription_urls(batch_result)
        if not urls_info:
            print("❌ 未找到转录URL")
            return {'success': False, 'downloaded': 0, 'failed': 0}
        
        # 并发下载
        progress = ProgressTracker(len(urls_info), "下载转录")
        downloaded_files = []
        failed_downloads = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.download_single_transcription, url_info, progress): url_info 
                      for url_info in urls_info}
            
            for future in as_completed(futures):
                result = future.result()
                if result['success']:
                    downloaded_files.append(result)
                else:
                    failed_downloads.append(result)
        
        print()  # 换行
        
        total_size = sum(f['size'] for f in downloaded_files if 'size' in f)
        
        self.log_step("下载", f"✅ 下载完成，成功: {len(downloaded_files)}, 失败: {len(failed_downloads)}")
        self.log_step("下载", f"总大小: {self._format_size(total_size)}")
        
        return {
            'success': len(downloaded_files) > 0,
            'downloaded': len(downloaded_files),
            'failed': len(failed_downloads),
            'total_size': total_size,
            'downloaded_files': downloaded_files,
            'failed_downloads': failed_downloads
        }
    
    def _format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
    
    # ==================== 步骤3: 提取合并文本 ====================
    
    def get_json_files(self) -> List[Path]:
        """获取转录结果目录中的所有JSON文件，按文件名排序"""
        json_files = list(self.transcription_results_dir.glob("*.json"))
        
        # 按文件名中的数字排序
        def extract_number(file_path: Path) -> int:
            match = re.search(r'_(\d+)_transcription\.json$', file_path.name)
            return int(match.group(1)) if match else 0
        
        json_files.sort(key=extract_number)
        return json_files
    
    def extract_transcript_text(self, json_file: Path) -> Optional[str]:
        """
        从JSON文件中提取转录文本
        
        Args:
            json_file: JSON文件路径
            
        Returns:
            提取的文本，失败返回None
        """
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 根据阿里云API的实际响应结构提取文本
            # 这里需要根据实际的JSON结构进行调整
            if 'output' in data and 'transcripts' in data['output']:
                transcripts = data['output']['transcripts']
                if transcripts and len(transcripts) > 0:
                    return transcripts[0].get('text', '')
            
            # 备用提取方式
            if 'transcripts' in data and len(data['transcripts']) > 0:
                return data['transcripts'][0].get('text', '')
            
            return None
            
        except Exception as e:
            print(f"❌ 提取文本失败 {json_file.name}: {e}")
            return None
    
    def extract_all_transcripts(self) -> List[Tuple[str, str]]:
        """
        提取所有转录文本
        
        Returns:
            (文件名, 文本内容) 的元组列表
        """
        self.log_step("提取", "开始提取转录文本")
        
        json_files = self.get_json_files()
        if not json_files:
            print("❌ 未找到转录结果文件")
            return []
        
        transcripts = []
        progress = ProgressTracker(len(json_files), "提取文本")
        
        for json_file in json_files:
            text = self.extract_transcript_text(json_file)
            if text:
                transcripts.append((json_file.stem, text))
                progress.update(True)
            else:
                progress.update(False)
        
        print()  # 换行
        self.log_step("提取", f"✅ 提取完成，成功: {len(transcripts)} 个")
        return transcripts
    
    def save_merged_text(self, transcripts: List[Tuple[str, str]], 
                        output_file: str = None) -> str:
        """
        保存合并的文本
        
        Args:
            transcripts: (文件名, 文本内容) 的元组列表
            output_file: 输出文件名，不指定则自动生成
            
        Returns:
            输出文件路径
        """
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"merged_transcripts_{timestamp}.txt"
        
        output_path = self.merged_texts_dir / output_file
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                # 写入文件头
                f.write("=" * 80 + "\n")
                f.write("音频转录文本合并文件\n")
                f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"文件数量: {len(transcripts)}\n")
                f.write("=" * 80 + "\n\n")
                
                # 写入每个文件的转录内容
                total_chars = 0
                for i, (file_name, text) in enumerate(transcripts, 1):
                    f.write(f"[文件 {i:02d}] {file_name}\n")
                    f.write("-" * 60 + "\n")
                    f.write(text + "\n\n")
                    total_chars += len(text)
                
                # 写入统计信息
                f.write("=" * 80 + "\n")
                f.write("统计信息:\n")
                f.write(f"总文件数: {len(transcripts)}\n")
                f.write(f"总字符数: {total_chars:,}\n")
                f.write(f"平均每文件字符数: {total_chars // len(transcripts) if transcripts else 0:,}\n")
                f.write("=" * 80 + "\n")
            
            file_size = output_path.stat().st_size
            self.log_step("合并", f"✅ 文本合并完成: {output_path}")
            self.log_step("合并", f"文件大小: {self._format_size(file_size)}, 总字符数: {total_chars:,}")
            
            return str(output_path)
            
        except Exception as e:
            print(f"❌ 保存合并文本失败: {e}")
            return ""
    
    # ==================== 主流程 ====================
    
    def process_audio_files(self, audio_files: List[Path], 
                           output_name: str = None) -> Dict[str, Any]:
        """
        完整的音频分析流程
        
        Args:
            audio_files: 音频文件路径列表
            output_name: 输出文件名前缀
            
        Returns:
            处理结果字典
        """
        start_time = time.time()
        result = {
            'success': False,
            'audio_files_count': len(audio_files),
            'steps_completed': [],
            'output_files': {},
            'errors': [],
            'processing_time': 0,
            'statistics': {}
        }
        
        try:
            self.log_step("流程", "=" * 60)
            self.log_step("流程", f"开始音频分析流程，文件数量: {len(audio_files)}")
            self.log_step("流程", "=" * 60)
            
            # 步骤1: 批量转录
            batch_result = self.batch_transcribe_audio(audio_files)
            if not batch_result:
                result['errors'].append("批量转录失败")
                return result
            
            result['steps_completed'].append("transcribe")
            result['output_files']['batch_result'] = batch_result
            
            # 步骤2: 下载转录结果
            download_result = self.download_all_transcriptions(batch_result)
            if not download_result['success']:
                result['errors'].append("下载转录结果失败")
                return result
            
            result['steps_completed'].append("download")
            result['statistics']['downloaded'] = download_result['downloaded']
            result['statistics']['failed_downloads'] = download_result['failed']
            result['statistics']['total_download_size'] = download_result['total_size']
            
            # 步骤3: 提取合并文本
            transcripts = self.extract_all_transcripts()
            if not transcripts:
                result['errors'].append("提取转录文本失败")
                return result
            
            result['steps_completed'].append("extract")
            
            # 步骤4: 保存合并文本
            merged_file = self.save_merged_text(transcripts, output_name)
            if not merged_file:
                result['errors'].append("保存合并文本失败")
                return result
            
            result['steps_completed'].append("merge")
            result['output_files']['merged_text'] = merged_file
            result['statistics']['transcripts_count'] = len(transcripts)
            result['statistics']['total_characters'] = sum(len(text) for _, text in transcripts)
            
            # 完成
            result['success'] = True
            result['processing_time'] = time.time() - start_time
            
            self.log_step("流程", "=" * 60)
            self.log_step("流程", f"✅ 音频分析完成！总耗时: {result['processing_time']:.1f}秒")
            self.log_step("流程", f"输出目录: {self.output_dir}")
            self.log_step("流程", "=" * 60)
            
            return result
            
        except Exception as e:
            result['errors'].append(f"处理过程中发生错误: {str(e)}")
            result['processing_time'] = time.time() - start_time
            print(f"❌ 处理失败: {e}")
            return result
    
    def process_audio_directory(self, audio_dir: str, 
                               audio_pattern: str = "*.mp3",
                               output_name: str = None) -> Dict[str, Any]:
        """
        处理指定目录中的所有音频文件
        
        Args:
            audio_dir: 音频文件目录
            audio_pattern: 音频文件匹配模式
            output_name: 输出文件名前缀
            
        Returns:
            处理结果字典
        """
        audio_dir_path = Path(audio_dir)
        if not audio_dir_path.exists():
            return {
                'success': False,
                'errors': [f"音频目录不存在: {audio_dir}"]
            }
        
        # 查找音频文件
        audio_files = list(audio_dir_path.glob(audio_pattern))
        if not audio_files:
            return {
                'success': False,
                'errors': [f"未找到匹配的音频文件: {audio_pattern}"]
            }
        
        # 按文件名排序
        audio_files.sort()
        
        self.log_step("目录", f"找到 {len(audio_files)} 个音频文件")
        
        return self.process_audio_files(audio_files, output_name)


def main():
    """主函数"""
    print("🎵 音频分析流程集成脚本")
    print("功能：调用大模型分析 → 保存结果 → 下载文件 → 合并文本")
    print()
    
    # 检查API密钥
    if not os.getenv('DASHSCOPE_API_KEY'):
        print("❌ 请设置DASHSCOPE_API_KEY环境变量")
        print("export DASHSCOPE_API_KEY='your_api_key_here'")
        return 1
    
    # 示例配置
    config = {
        "audio_dir": "audio_segments",  # 音频文件目录
        "audio_pattern": "*.mp3",       # 音频文件匹配模式
        "output_name": None,            # 输出文件名前缀
        "output_dir": "analysis_output" # 输出目录
    }
    
    # 从命令行参数获取配置（可选）
    if len(sys.argv) > 1:
        config["audio_dir"] = sys.argv[1]
    if len(sys.argv) > 2:
        config["output_name"] = sys.argv[2]
    
    # 创建处理器
    try:
        processor = AudioAnalysisPipeline(output_dir=config["output_dir"])
    except ValueError as e:
        print(f"❌ 初始化失败: {e}")
        return 1
    
    # 执行处理流程
    result = processor.process_audio_directory(
        audio_dir=config["audio_dir"],
        audio_pattern=config["audio_pattern"],
        output_name=config["output_name"]
    )
    
    # 输出结果
    print("\n📊 处理结果:")
    print(f"成功: {'是' if result['success'] else '否'}")
    print(f"音频文件数: {result.get('audio_files_count', 0)}")
    print(f"完成步骤: {', '.join(result.get('steps_completed', []))}")
    print(f"处理时间: {result.get('processing_time', 0):.1f}秒")
    
    if result.get('errors'):
        print("错误信息:")
        for error in result['errors']:
            print(f"  - {error}")
    
    if result.get('statistics'):
        print("统计信息:")
        stats = result['statistics']
        for key, value in stats.items():
            print(f"  {key}: {value}")
    
    if result.get('output_files'):
        print("输出文件:")
        for key, value in result['output_files'].items():
            if key != 'batch_result':  # 跳过复杂的批量结果
                print(f"  {key}: {value}")
    
    return 0 if result['success'] else 1


if __name__ == "__main__":
    exit(main())