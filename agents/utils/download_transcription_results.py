#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量下载转录结果脚本
从JSON文件中提取所有transcription_url并批量下载
"""

import json
import os
import requests
import time
from pathlib import Path
from urllib.parse import urlparse, unquote
from typing import List, Dict, Any
import concurrent.futures
from datetime import datetime
import threading


class ProgressTracker:
    """进度跟踪器"""
    def __init__(self, total: int):
        self.total = total
        self.completed = 0
        self.failed = 0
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
        filled_length = int(bar_length * total_processed // self.total)
        bar = '█' * filled_length + '░' * (bar_length - filled_length)
        
        print(f"\r📊 进度: [{bar}] {percentage:.1f}% ({total_processed}/{self.total}) "
              f"✅{self.completed} ❌{self.failed} {eta_str}", end='', flush=True)
        
        if total_processed == self.total:
            print()  # 换行


class TranscriptionDownloader:
    def __init__(self, json_file_path: str, download_dir: str = "transcription_results"):
        """
        初始化下载器
        
        Args:
            json_file_path: JSON结果文件路径
            download_dir: 下载目录
        """
        self.json_file_path = json_file_path
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True)
        
        # 创建会话以复用连接
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
        
    def load_transcription_urls(self) -> List[Dict[str, str]]:
        """
        从JSON文件中提取所有transcription_url
        
        Returns:
            包含file_url和transcription_url的字典列表
        """
        try:
            with open(self.json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            transcription_urls = []
            results = data.get('transcription_result', {}).get('results', [])
            
            for i, result in enumerate(results):
                if result.get('subtask_status') == 'SUCCEEDED':
                    file_url = result.get('file_url', '')
                    transcription_url = result.get('transcription_url', '')
                    
                    if transcription_url:
                        # 从file_url中提取音频文件名
                        audio_filename = self._extract_audio_filename(file_url)
                        
                        transcription_urls.append({
                            'index': i + 1,
                            'audio_filename': audio_filename,
                            'file_url': file_url,
                            'transcription_url': transcription_url
                        })
            
            print(f"📂 从JSON文件中提取到 {len(transcription_urls)} 个转录结果URL")
            return transcription_urls
            
        except Exception as e:
            print(f"❌ 读取JSON文件失败: {e}")
            return []
    
    def _extract_audio_filename(self, file_url: str) -> str:
        """
        从音频URL中提取文件名
        
        Args:
            file_url: 音频文件URL
            
        Returns:
            音频文件名（不含扩展名）
        """
        try:
            # URL解码
            decoded_url = unquote(file_url)
            # 提取文件名
            filename = os.path.basename(decoded_url)
            # 去掉扩展名
            name_without_ext = os.path.splitext(filename)[0]
            return name_without_ext
        except:
            return f"audio_unknown"
    
    def download_single_transcription(self, url_info: Dict[str, str], progress_tracker: ProgressTracker = None, max_retries: int = 3) -> Dict[str, Any]:
        """
        下载单个转录结果文件
        
        Args:
            url_info: 包含URL信息的字典
            progress_tracker: 进度跟踪器
            max_retries: 最大重试次数
            
        Returns:
            下载结果字典
        """
        index = url_info['index']
        audio_filename = url_info['audio_filename']
        transcription_url = url_info['transcription_url']
        
        # 生成本地文件名
        local_filename = f"{audio_filename}_transcription.json"
        local_path = self.download_dir / local_filename
        
        # 如果文件已存在且有效，跳过下载
        if local_path.exists():
            try:
                with open(local_path, 'r', encoding='utf-8') as f:
                    json.load(f)
                if progress_tracker:
                    progress_tracker.update(success=True)
                return {
                    'success': True,
                    'index': index,
                    'audio_filename': audio_filename,
                    'local_path': str(local_path),
                    'file_size': local_path.stat().st_size,
                    'skipped': True
                }
            except:
                # 文件损坏，删除重新下载
                local_path.unlink()
        
        last_error = None
        
        # 重试下载
        for attempt in range(max_retries):
            try:
                # 下载文件
                response = self.session.get(transcription_url, timeout=30)
                response.raise_for_status()
                
                # 检查响应内容
                if len(response.content) == 0:
                    raise requests.exceptions.RequestException("Empty response")
                
                # 保存文件
                with open(local_path, 'wb') as f:
                    f.write(response.content)
                
                # 验证JSON格式
                try:
                    with open(local_path, 'r', encoding='utf-8') as f:
                        json.load(f)
                    
                    if progress_tracker:
                        progress_tracker.update(success=True)
                    
                    return {
                        'success': True,
                        'index': index,
                        'audio_filename': audio_filename,
                        'local_path': str(local_path),
                        'file_size': local_path.stat().st_size,
                        'attempts': attempt + 1
                    }
                except json.JSONDecodeError as e:
                    last_error = f"Invalid JSON format: {e}"
                    if local_path.exists():
                        local_path.unlink()
                    
            except requests.exceptions.RequestException as e:
                last_error = f"Network error: {e}"
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                    
            except Exception as e:
                last_error = f"Unexpected error: {e}"
                break
        
        # 所有重试都失败了
        if progress_tracker:
            progress_tracker.update(success=False)
            
        return {
            'success': False,
            'index': index,
            'audio_filename': audio_filename,
            'error': last_error,
            'attempts': max_retries
        }
    
    def download_all_transcriptions(self, max_workers: int = 5) -> Dict[str, Any]:
        """
        批量下载所有转录结果
        
        Args:
            max_workers: 最大并发数
            
        Returns:
            下载统计结果
        """
        # 提取所有URL
        url_list = self.load_transcription_urls()
        if not url_list:
            return {'success': False, 'error': '没有找到有效的转录URL'}
        
        print(f"🚀 开始批量下载，共 {len(url_list)} 个文件")
        print(f"📁 下载目录: {self.download_dir.absolute()}")
        print(f"🔄 并发数: {max_workers}")
        print("=" * 60)
        
        start_time = time.time()
        results = []
        
        # 创建进度跟踪器
        progress_tracker = ProgressTracker(len(url_list))
        
        # 使用线程池并发下载
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有下载任务
            future_to_url = {
                executor.submit(self.download_single_transcription, url_info, progress_tracker): url_info 
                for url_info in url_list
            }
            
            # 收集结果
            for future in concurrent.futures.as_completed(future_to_url):
                result = future.result()
                results.append(result)
                
                # 添加小延迟避免过于频繁的请求
                time.sleep(0.1)
        
        # 统计结果
        end_time = time.time()
        duration = end_time - start_time
        
        success_count = sum(1 for r in results if r['success'])
        failed_count = len(results) - success_count
        skipped_count = sum(1 for r in results if r.get('skipped', False))
        total_size = sum(r.get('file_size', 0) for r in results if r['success'])
        
        print("\n" + "=" * 60)
        print("📊 下载统计:")
        print(f"✅ 成功下载: {success_count} 个文件")
        print(f"⏭️  跳过文件: {skipped_count} 个文件 (已存在)")
        print(f"❌ 下载失败: {failed_count} 个文件")
        print(f"📁 总文件大小: {self._format_size(total_size)}")
        print(f"⏱️  总耗时: {duration:.2f} 秒")
        print(f"📂 下载目录: {self.download_dir.absolute()}")
        
        if failed_count > 0:
            print("\n❌ 失败的文件:")
            for result in results:
                if not result['success']:
                    attempts = result.get('attempts', 1)
                    print(f"   - [{result['index']:02d}] {result['audio_filename']}: {result.get('error', '未知错误')} (重试{attempts}次)")
        
        # 显示重试统计
        retry_stats = {}
        for result in results:
            if result['success'] and 'attempts' in result:
                attempts = result['attempts']
                retry_stats[attempts] = retry_stats.get(attempts, 0) + 1
        
        if retry_stats and any(k > 1 for k in retry_stats.keys()):
            print("\n🔄 重试统计:")
            for attempts in sorted(retry_stats.keys()):
                if attempts > 1:
                    print(f"   - {attempts}次重试: {retry_stats[attempts]} 个文件")
        
        return {
            'success': True,
            'total_files': len(url_list),
            'success_count': success_count,
            'failed_count': failed_count,
            'total_size': total_size,
            'duration': duration,
            'download_dir': str(self.download_dir.absolute()),
            'results': results
        }
    
    def _format_size(self, size_bytes: int) -> str:
        """
        格式化文件大小
        
        Args:
            size_bytes: 字节数
            
        Returns:
            格式化的大小字符串
        """
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def main():
    """主函数"""
    print("🎯 批量下载转录结果脚本")
    print("=" * 60)
    
    # 默认JSON文件路径
    json_file = "batch_transcription_result.json"
    
    # 检查文件是否存在
    if not os.path.exists(json_file):
        print(f"❌ 错误: 找不到JSON文件 {json_file}")
        print("💡 请确保JSON文件存在于当前目录")
        return
    
    try:
        # 创建下载器
        downloader = TranscriptionDownloader(
            json_file_path=json_file,
            download_dir="transcription_results"
        )
        
        # 开始批量下载
        result = downloader.download_all_transcriptions(max_workers=3)
        
        if result['success']:
            print(f"\n🎉 批量下载完成!")
        else:
            print(f"\n❌ 下载过程中出现错误: {result.get('error', '未知错误')}")
            
    except Exception as e:
        print(f"❌ 程序执行出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()