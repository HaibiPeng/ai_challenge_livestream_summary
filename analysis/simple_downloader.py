#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化版M3U8视频下载器 - 无需FFmpeg
直接下载并合并为TS格式，可用VLC等播放器播放
"""

import os
import requests
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class SimpleM3U8Downloader:
    def __init__(self, output_dir="downloads"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.lock = threading.Lock()
        
    def download_segment(self, segment_url, segment_path, retries=3):
        """下载单个视频片段"""
        for attempt in range(retries):
            try:
                response = self.session.get(segment_url, timeout=30)
                response.raise_for_status()
                
                with open(segment_path, 'wb') as f:
                    f.write(response.content)
                return True
            except Exception as e:
                if attempt == retries - 1:
                    print(f"下载失败 {segment_url}: {e}")
                    return False
                time.sleep(1)
        return False
    
    def parse_m3u8(self, m3u8_url):
        """解析m3u8文件"""
        try:
            response = self.session.get(m3u8_url)
            response.raise_for_status()
            content = response.text
            
            base_url = m3u8_url.rsplit('/', 1)[0] + '/'
            segments = []
            
            for line in content.split('\n'):
                line = line.strip()
                if line and not line.startswith('#'):
                    if line.startswith('http'):
                        segments.append(line)
                    else:
                        segments.append(base_url + line)
            
            return segments
        except Exception as e:
            print(f"解析m3u8文件失败: {e}")
            return []
    
    def download_and_merge(self, m3u8_url, output_name, max_workers=8):
        """下载并合并视频"""
        print(f"开始下载: {output_name}")
        
        # 解析m3u8文件
        segments = self.parse_m3u8(m3u8_url)
        if not segments:
            print("无法获取视频片段列表")
            return False
        
        print(f"找到 {len(segments)} 个视频片段")
        
        # 直接合并到输出文件
        output_path = self.output_dir / f"{output_name}.ts"
        
        # 下载并直接写入输出文件
        downloaded_count = 0
        failed_count = 0
        
        with open(output_path, 'wb') as output_file:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # 提交所有下载任务
                future_to_index = {}
                for i, segment_url in enumerate(segments):
                    future = executor.submit(self._download_segment_data, segment_url)
                    future_to_index[future] = i
                
                # 按顺序收集结果
                results = [None] * len(segments)
                for future in as_completed(future_to_index):
                    index = future_to_index[future]
                    data = future.result()
                    results[index] = data
                    
                    if data is not None:
                        downloaded_count += 1
                    else:
                        failed_count += 1
                    
                    with self.lock:
                        print(f"已下载: {downloaded_count}/{len(segments)} 片段", end='\r')
                
                # 按顺序写入文件
                print(f"\n正在合并视频片段...")
                for i, data in enumerate(results):
                    if data is not None:
                        output_file.write(data)
                        print(f"已合并: {i+1}/{len(segments)} 片段", end='\r')
        
        print(f"\n下载完成!")
        print(f"成功: {downloaded_count}/{len(segments)} 片段")
        if failed_count > 0:
            print(f"失败: {failed_count} 片段")
        
        print(f"视频已保存到: {output_path}")
        print("提示: 输出为TS格式，可用VLC、PotPlayer等播放器播放")
        
        return downloaded_count > 0
    
    def _download_segment_data(self, segment_url, retries=3):
        """下载片段数据"""
        for attempt in range(retries):
            try:
                response = self.session.get(segment_url, timeout=30)
                response.raise_for_status()
                return response.content
            except Exception:
                if attempt == retries - 1:
                    return None
                time.sleep(1)
        return None

def main():
    # 视频URL数据
    video_urls = {
        'LD': 'https://vod-yq-aliyun.taobao.com/vod-7651a3/4071639f937071f0bfcc4531958c0102/06c983129c2d4a28b41672b165a5bab8-fae64f9cbcd7fdc0c6d62915b1929aee-ld.m3u8',
        'SD': 'https://vod-yq-aliyun.taobao.com/vod-7651a3/4071639f937071f0bfcc4531958c0102/06c983129c2d4a28b41672b165a5bab8-ce9b8f5d939146554a5b8f74f9c1cfd4-sd.m3u8',
        'HD': 'https://vod-yq-aliyun.taobao.com/vod-7651a3/4071639f937071f0bfcc4531958c0102/06c983129c2d4a28b41672b165a5bab8-8bc6968f9d76b0eaa3dff82a4c90d7c4-hd.m3u8',
        'OD': 'https://vod-yq-aliyun.taobao.com/vod-7651a3/4071639f937071f0bfcc4531958c0102/06c983129c2d4a28b41672b165a5bab8-52f860c537bd4fc3ea69ea8e686f9f51-od-S00000001-100000.m3u8'
    }
    
    video_info = {
        'LD': '540p (650MB)',
        'SD': '720p (1GB)', 
        'HD': '1080p (2GB)',
        'OD': '1080p原画 (2.7GB)'
    }
    
    print("可用质量:")
    for quality, info in video_info.items():
        print(f"  {quality}: {info}")
    print()
    
    # 选择质量
    while True:
        quality = input("请选择质量 (LD/SD/HD/OD) [默认HD]: ").upper().strip()
        if not quality:
            quality = 'HD'
        if quality in video_urls:
            break
        print("无效选择，请重新输入")
    
    # 选择线程数
    while True:
        try:
            workers = input("并发下载线程数 [默认8]: ").strip()
            if not workers:
                workers = 8
            else:
                workers = int(workers)
            if 1 <= workers <= 32:
                break
            print("线程数应在1-32之间")
        except ValueError:
            print("请输入有效数字")
    
    downloader = SimpleM3U8Downloader()
    
    url = video_urls[quality]
    output_name = f"AI安全全球挑战赛-完整版-BCO-0917_{quality}"
    
    print(f"\n开始下载 {quality} 质量视频...")
    print(f"预计大小: {video_info[quality]}")
    print("=" * 50)
    
    success = downloader.download_and_merge(url, output_name, workers)
    
    if success:
        print("\n✅ 下载完成!")
        print("📁 文件位置: downloads/")
        print("🎬 可用VLC、PotPlayer等播放器播放TS文件")
    else:
        print("\n❌ 下载失败!")

if __name__ == "__main__":
    main()