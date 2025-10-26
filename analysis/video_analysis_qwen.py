#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云通义千问Qwen3-VL模型批量视频分析脚本
功能：批量分析视频文件，提取PPT内容并按演讲嘉宾章节进行汇总
支持直接传入视频URL，由大模型进行视频理解
"""

import dashscope
from http import HTTPStatus
import json
import os
import re
import time
import csv
from datetime import datetime
from typing import Dict, List, Any, Tuple
from pathlib import Path
from urllib.parse import urlparse

class QwenVideoAnalyzer:
    def __init__(self, api_key: str = None, fps: float = 2.0):
        """
        初始化阿里云Qwen3-VL视频分析器
        
        Args:
            api_key: 阿里云API密钥，如果不提供则从环境变量DASHSCOPE_API_KEY获取
            fps: 视频抽帧频率，表示每隔1/fps秒抽取一帧，范围(0.1, 10)，默认2.0
        """
        if api_key:
            dashscope.api_key = api_key
        elif os.getenv('DASHSCOPE_API_KEY'):
            dashscope.api_key = os.getenv('DASHSCOPE_API_KEY')
        else:
            raise ValueError("请设置DASHSCOPE_API_KEY环境变量或提供api_key参数")
        
        # 使用Qwen3-VL模型
        self.model = "qwen3-vl-plus"
        self.fps = max(0.1, min(10.0, fps))  # 限制fps范围
        
    def analyze_video_content(self, video_url: str, max_retries: int = 3) -> Dict[str, Any]:
        """
        分析单个视频的内容
        
        Args:
            video_url: 视频公网URL或本地文件路径
            max_retries: 最大重试次数，默认3次
            
        Returns:
            分析结果字典
        """
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    print(f"🔄 第 {attempt + 1} 次尝试分析视频: {video_url}")
                else:
                    print(f"🎥 开始分析视频: {video_url}")
                start_time = time.time()
                
                # 针对拆分视频优化的提示词，专注于完整PPT内容提取
                prompt = """这是一个来自拆分视频片段的视频。由于视频被分割，演讲内容可能不完整，请特别注意以下要求：

**重要说明**：这个视频来自一个被拆分的视频片段，因此：
- 演讲者的话语可能在中途开始或结束
- PPT内容可能是完整页面的一部分
- 需要尽可能提取所有可见的文字和信息

**核心任务 - PPT内容完整提取**：
1. **逐字提取所有可见文字**：
   - 提取PPT中的每一个可见文字，包括标题、正文、列表项、注释、页码等
   - 即使是部分可见的文字也要尽力识别和记录
   - 保持原始的文字格式和层次结构（如缩进、编号等）
   - 特别注意小字体的内容，如页脚、版权信息、参考资料等

2. **图表和视觉元素详细描述**：
   - 详细描述所有图表、图像、表格的内容
   - 提取图表中的数据、标签、图例信息
   - 记录图表类型（柱状图、饼图、流程图等）
   - 描述图像中的关键视觉元素

3. **布局和结构信息**：
   - 记录PPT页面的整体布局结构
   - 识别内容的层次关系和逻辑顺序
   - 注意是否有多栏布局或特殊排版

**演讲者和上下文信息**：
4. **演讲者识别**：
   - 识别画面中的演讲者（如果可见）
   - 提取演讲者相关的文字信息（姓名、职位、公司等）
   - 注意PPT中可能显示的演讲者介绍信息

5. **内容连续性分析**：
   - 判断这是否是一个完整的PPT页面
   - 识别内容的主题和所属章节
   - 分析与前后内容的可能关联性

6. **时间轴分析**：
   - 按时间顺序分析视频中的PPT内容变化
   - 识别PPT页面切换的时间点
   - 记录每个重要内容出现的时间段

**输出格式要求**：
请以JSON格式返回分析结果，包含以下结构：
{
  "video_summary": {
    "main_topics": ["主要话题列表"],
    "speaker_count": 1,
    "ppt_pages_detected": 5
  },
  "timeline_analysis": [
    {
      "timestamp": "00:01:30",
      "ppt_content": {
        "page_title": "PPT页面主标题",
        "subtitle": "副标题或章节标题",
        "all_text_content": "按原始顺序提取的所有可见文字内容",
        "structured_content": {
          "headings": ["所有标题级别的文字"],
          "body_text": ["正文内容段落"],
          "bullet_points": ["所有列表项和要点"],
          "footnotes": ["页脚、注释、小字内容"],
          "metadata": ["页码、日期、版权等元信息"]
        },
        "visual_elements": {
          "has_charts": false,
          "chart_details": "图表的详细描述和数据",
          "has_images": false,
          "image_descriptions": "图像的详细描述",
          "has_tables": false,
          "table_content": "表格的完整内容"
        },
        "layout_info": {
          "page_layout": "页面布局描述",
          "content_structure": "内容结构和层次",
          "is_complete_page": true
        }
      },
      "speaker_info": {
        "visible_speaker": "是否能看到演讲者",
        "speaker_name": "演讲者姓名",
        "speaker_title": "演讲者职位/公司信息",
        "speaker_intro_slide": false
      },
      "context_analysis": {
        "main_topic": "主要话题或主题",
        "chapter_section": "所属章节或部分",
        "content_type": "内容类型（介绍、正文、总结等）",
        "continuation_indicators": "是否有内容延续的迹象"
      }
    }
  ],
  "content_summary": {
    "speakers": {
      "演讲者姓名": {
        "speaker_title": "职位信息",
        "chapters": ["章节列表"],
        "main_topics": ["主要话题"],
        "key_content": ["关键内容点"],
        "total_slides": 5
      }
    },
    "chapters": {
      "章节名称": {
        "speaker": "演讲者",
        "duration": "时长",
        "main_points": ["要点列表"],
        "slide_count": 3
      }
    }
  },
  "extraction_quality": {
    "overall_clarity": 0.9,
    "content_completeness": 0.8,
    "has_readable_content": true,
    "confidence_score": 0.9
  }
}

**特别提醒**：
- 即使内容看起来不完整，也要提取所有可见的信息
- 对于模糊或难以识别的文字，请标注但仍尝试识别
- 重点关注信息的完整性而非演讲的连贯性
- 如果画面质量差或无PPT内容，请在相应字段中详细说明
- 按时间顺序组织内容，便于后续拼接和分析"""

                # 构建消息
                messages = [
                    {
                        "role": "user",
                        "content": [
                            {"video": video_url, "fps": self.fps},
                            {"text": prompt}
                        ]
                    }
                ]
            
                # 调用Qwen3-VL模型，降低fps以减少数据量
                response = dashscope.MultiModalConversation.call(
                    api_key=os.getenv('DASHSCOPE_API_KEY'),
                    model=self.model,
                    messages=messages,
                    stream=True,
                    enable_thinking=True,
                    thinking_budget=30,  # 减少思考预算
                    top_p=0.8,
                    temperature=0.1
                )
                
                # 处理流式响应
                reasoning_content = ""
                answer_content = ""
                is_answering = False
                
                try:
                    print("🔄 开始接收流式响应...")
                    
                    for chunk in response:
                        # 如果思考过程与回复皆为空，则忽略
                        message = chunk.output.choices[0].message
                        reasoning_content_chunk = message.get("reasoning_content", None)
                        if (chunk.output.choices[0].message.content == [] and 
                            reasoning_content_chunk == ""):
                            pass
                        else:
                            # 如果当前为思考过程（我们忽略思考过程，不打印也不保存）
                            if reasoning_content_chunk != None and chunk.output.choices[0].message.content == []:
                                reasoning_content += chunk.output.choices[0].message.reasoning_content
                            # 如果当前为回复
                            elif chunk.output.choices[0].message.content != []:
                                if not is_answering:
                                    print("\n📝 开始接收分析结果...")
                                    is_answering = True
                                content_text = chunk.output.choices[0].message.content[0]["text"]
                                print(content_text, end="", flush=True)
                                answer_content += content_text
                    
                    print()  # 换行
                    result_text = answer_content  # 只保存回复内容，不保存思考过程
                    
                except Exception as stream_error:
                    # 检查是否是网络连接错误
                    error_str = str(stream_error)
                    if "Connection broken" in error_str or "IncompleteRead" in error_str:
                        if attempt < max_retries - 1:
                            print(f"\n⚠️  网络连接中断，将在3秒后重试... (尝试 {attempt + 1}/{max_retries})")
                            time.sleep(3)
                            continue  # 重试
                        else:
                            print(f"\n❌ 网络连接多次失败，已达到最大重试次数")
                            raise stream_error
                    else:
                        print(f"\n❌ 流式响应处理错误: {stream_error}")
                        result_text = "流式响应处理失败"
                
                # 尝试解析JSON结果
                json_parse_success = True
                try:
                    result_json = json.loads(result_text)
                    print(f"✅ JSON解析成功")
                except json.JSONDecodeError as e:
                    print(f"⚠️  JSON解析失败: {e}")
                    print(f"📝 原始响应内容: {result_text[:500]}...")
                    json_parse_success = False
                    # 如果不是标准JSON，创建一个包含原始文本的结构
                    result_json = {
                        "video_summary": {
                            "main_topics": ["JSON解析失败"],
                            "speaker_count": 0,
                            "ppt_pages_detected": 0
                        },
                        "timeline_analysis": [],
                        "content_summary": {
                            "speakers": {},
                            "chapters": {}
                        },
                        "extraction_quality": {
                            "overall_clarity": 0.0,
                            "content_completeness": 0.0,
                            "has_readable_content": False,
                            "confidence_score": 0.0
                        },
                        "raw_response": result_text,
                        "parse_error": str(e)
                    }
                
                # 添加元数据
                result_json["metadata"] = {
                    "video_url": video_url,
                    "model_used": self.model,
                    "fps_setting": self.fps,
                    "analysis_time": datetime.now().isoformat(),
                    "processing_duration": time.time() - start_time,
                    "json_parse_success": json_parse_success
                }
                
                if json_parse_success:
                    print(f"✅ 视频分析完成，耗时: {time.time() - start_time:.2f}秒")
                    return {
                        "video_url": video_url,
                        "success": True,
                        "result": result_json,
                        "analysis_time": datetime.now().isoformat(),
                        "processing_duration": time.time() - start_time
                    }
                else:
                    print(f"⚠️  视频分析完成但JSON解析失败，耗时: {time.time() - start_time:.2f}秒")
                    return {
                        "video_url": video_url,
                        "success": False,
                        "error": "JSON解析失败，但模型返回了响应",
                        "result": result_json,
                        "analysis_time": datetime.now().isoformat(),
                        "processing_duration": time.time() - start_time
                    }
                
            except Exception as e:
                error_str = str(e)
                if "Connection broken" in error_str or "IncompleteRead" in error_str:
                    if attempt < max_retries - 1:
                        print(f"\n⚠️  网络连接中断，将在3秒后重试... (尝试 {attempt + 1}/{max_retries})")
                        time.sleep(3)
                        continue  # 重试
                    else:
                        print(f"\n❌ 网络连接多次失败，已达到最大重试次数")
                        return self._create_error_result(video_url, f"网络连接失败: {error_str}", time.time() - start_time if 'start_time' in locals() else 0)
                else:
                    print(f"❌ 视频分析异常: {e}")
                    return self._create_error_result(video_url, str(e), time.time() - start_time if 'start_time' in locals() else 0)
        
        # 如果所有重试都失败了
        return self._create_error_result(video_url, "所有重试尝试都失败", 0)
    
    def _create_error_result(self, video_url: str, error_msg: str, duration: float) -> Dict[str, Any]:
        """创建错误结果结构"""
        return {
            "video_url": video_url,
            "success": False,
            "error": error_msg,
            "result": {
                "video_summary": {
                    "main_topics": [],
                    "speaker_count": 0,
                    "ppt_pages_detected": 0
                },
                "timeline_analysis": [],
                "content_summary": {
                    "speakers": {},
                    "chapters": {}
                },
                "extraction_quality": {
                    "overall_clarity": 0.0,
                    "content_completeness": 0.0,
                    "has_readable_content": False,
                    "confidence_score": 0.0
                }
            },
            "metadata": {
                "video_url": video_url,
                "model_used": self.model,
                "fps_setting": self.fps,
                "analysis_time": datetime.now().isoformat(),
                "processing_duration": duration,
                "error": error_msg
            }
        }
    
    def batch_analyze_videos(self, video_urls: List[str], output_dir: str = "analysis_results") -> Dict[str, Any]:
        """
        批量分析多个视频
        
        Args:
            video_urls: 视频URL列表
            output_dir: 结果保存目录
            
        Returns:
            批量分析结果
        """
        print(f"🎬 开始批量分析 {len(video_urls)} 个视频")
        start_time = time.time()
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        results = []
        successful_count = 0
        failed_count = 0
        
        for i, video_url in enumerate(video_urls):
            print(f"\n📹 处理视频 {i+1}/{len(video_urls)}: {video_url}")
            
            # 分析单个视频
            result = self.analyze_video_content(video_url)
            results.append(result)
            
            # 保存单个视频的分析结果
            video_name = self._get_video_name_from_url(video_url)
            
            if result["success"]:
                successful_count += 1
                
                # 保存JSON格式的分析结果
                result_file = os.path.join(output_dir, f"{video_name}_analysis.json")
                
                with open(result_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                
                print(f"💾 结果已保存到: {result_file}")
            else:
                failed_count += 1
                
                # 检查是否是JSON解析失败但有原始响应内容
                if "JSON解析失败" in result.get('error', '') and result.get('result', {}).get('raw_response'):
                    # 保存原始文本响应
                    raw_response = result['result']['raw_response']
                    text_file = os.path.join(output_dir, f"{video_name}_raw_response.txt")
                    
                    with open(text_file, 'w', encoding='utf-8') as f:
                        f.write(f"视频URL: {video_url}\n")
                        f.write(f"分析时间: {result.get('analysis_time', 'N/A')}\n")
                        f.write(f"处理时长: {result.get('processing_duration', 0):.2f}秒\n")
                        f.write(f"错误信息: {result.get('error', 'N/A')}\n")
                        f.write("=" * 50 + "\n")
                        f.write("原始模型响应内容:\n")
                        f.write("=" * 50 + "\n")
                        f.write(raw_response)
                    
                    # 同时保存包含错误信息的JSON结构
                    result_file = os.path.join(output_dir, f"{video_name}_analysis_failed.json")
                    with open(result_file, 'w', encoding='utf-8') as f:
                        json.dump(result, f, ensure_ascii=False, indent=2)
                    
                    print(f"⚠️  JSON解析失败，原始响应已保存到: {text_file}")
                    print(f"💾 错误信息已保存到: {result_file}")
                else:
                    # 其他类型的错误，只保存错误信息
                    result_file = os.path.join(output_dir, f"{video_name}_analysis_failed.json")
                    with open(result_file, 'w', encoding='utf-8') as f:
                        json.dump(result, f, ensure_ascii=False, indent=2)
                    
                    print(f"❌ 视频分析失败: {result.get('error', '未知错误')}")
                    print(f"💾 错误信息已保存到: {result_file}")
            
            # 添加延迟避免API限流
            if i < len(video_urls) - 1:  # 最后一个视频不需要延迟
                time.sleep(2)
        
        # 生成汇总报告
        summary_report = self._generate_batch_summary(results, start_time)
        
        # 保存汇总报告
        summary_file = os.path.join(output_dir, "batch_analysis_summary.json")
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary_report, f, ensure_ascii=False, indent=2)
        
        # 生成CSV报告
        csv_file = os.path.join(output_dir, "batch_analysis_report.csv")
        self._generate_csv_report(results, csv_file)
        
        print(f"\n🎉 批量分析完成!")
        print(f"📊 成功: {successful_count}, 失败: {failed_count}")
        print(f"📁 结果保存在: {output_dir}")
        print(f"📋 汇总报告: {summary_file}")
        print(f"📈 CSV报告: {csv_file}")
        
        return summary_report
    
    def _get_video_name_from_url(self, video_url: str) -> str:
        """从视频URL提取文件名"""
        try:
            if os.path.isfile(video_url):
                # 本地文件路径
                return Path(video_url).stem
            else:
                # URL
                parsed = urlparse(video_url)
                filename = os.path.basename(parsed.path)
                if filename:
                    return Path(filename).stem
                else:
                    # 如果无法从URL提取文件名，使用时间戳
                    return f"video_{int(time.time())}"
        except:
            return f"video_{int(time.time())}"
    
    def _generate_batch_summary(self, results: List[Dict[str, Any]], start_time: float) -> Dict[str, Any]:
        """生成批量分析汇总报告"""
        successful_results = [r for r in results if r["success"]]
        failed_results = [r for r in results if not r["success"]]
        
        # 统计信息
        total_speakers = set()
        total_chapters = set()
        total_topics = set()
        
        for result in successful_results:
            content_summary = result.get("result", {}).get("content_summary", {})
            speakers = content_summary.get("speakers", {})
            chapters = content_summary.get("chapters", {})
            
            total_speakers.update(speakers.keys())
            total_chapters.update(chapters.keys())
            
            # 收集主题
            for speaker_info in speakers.values():
                total_topics.update(speaker_info.get("main_topics", []))
        
        return {
            "batch_summary": {
                "total_videos": len(results),
                "successful_analyses": len(successful_results),
                "failed_analyses": len(failed_results),
                "success_rate": len(successful_results) / len(results) if results else 0,
                "total_processing_time": time.time() - start_time,
                "average_processing_time": sum(r.get("processing_duration", 0) for r in results) / len(results) if results else 0
            },
            "content_statistics": {
                "unique_speakers": len(total_speakers),
                "unique_chapters": len(total_chapters),
                "unique_topics": len(total_topics),
                "speakers_list": list(total_speakers),
                "chapters_list": list(total_chapters),
                "topics_list": list(total_topics)
            },
            "detailed_results": results,
            "failed_videos": [
                {
                    "video_url": r["video_url"],
                    "error": r.get("error", "未知错误")
                }
                for r in failed_results
            ],
            "analysis_metadata": {
                "model_used": self.model,
                "fps_setting": self.fps,
                "analysis_time": datetime.now().isoformat()
            }
        }
    
    def _generate_csv_report(self, results: List[Dict[str, Any]], csv_file: str):
        """生成CSV格式的分析报告"""
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # 写入表头
            writer.writerow([
                "视频URL", "分析状态", "处理时长(秒)", "演讲者数量", "检测到的PPT页数",
                "主要话题", "章节数量", "内容完整度", "置信度", "错误信息"
            ])
            
            # 写入数据
            for result in results:
                video_url = result["video_url"]
                success = "成功" if result["success"] else "失败"
                duration = result.get("processing_duration", 0)
                
                if result["success"]:
                    result_data = result.get("result", {})
                    video_summary = result_data.get("video_summary", {})
                    content_summary = result_data.get("content_summary", {})
                    extraction_quality = result_data.get("extraction_quality", {})
                    
                    speaker_count = video_summary.get("speaker_count", 0)
                    ppt_pages = video_summary.get("ppt_pages_detected", 0)
                    main_topics = "; ".join(video_summary.get("main_topics", []))
                    chapter_count = len(content_summary.get("chapters", {}))
                    completeness = extraction_quality.get("content_completeness", 0)
                    confidence = extraction_quality.get("confidence_score", 0)
                    error_msg = ""
                else:
                    speaker_count = 0
                    ppt_pages = 0
                    main_topics = ""
                    chapter_count = 0
                    completeness = 0
                    confidence = 0
                    error_msg = result.get("error", "")
                
                writer.writerow([
                    video_url, success, f"{duration:.2f}", speaker_count, ppt_pages,
                    main_topics, chapter_count, f"{completeness:.2f}", f"{confidence:.2f}", error_msg
                ])

def load_video_urls_from_csv(csv_file_path: str = "export_urls.csv") -> List[str]:
    """
    从CSV文件中读取视频OSS地址
    
    Args:
        csv_file_path: CSV文件路径，默认为当前目录下的export_urls.csv
        
    Returns:
        视频URL列表
    """
    video_urls = []
    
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
                    video_urls.append(row['url'].strip())
        
        print(f"✅ 成功从 {csv_file_path} 读取到 {len(video_urls)} 个视频URL")
        return video_urls
        
    except Exception as e:
        print(f"❌ 读取CSV文件失败: {e}")
        return []

def main():
    """主函数 - 批量处理视频文件"""
    # 配置API密钥
    api_key = os.getenv('DASHSCOPE_API_KEY')
    if not api_key:
        print("❌ 错误: 请设置环境变量 DASHSCOPE_API_KEY")
        print("💡 提示: export DASHSCOPE_API_KEY='your_api_key_here'")
        return
    
    # 从CSV文件读取视频URL
    print("📂 正在从CSV文件读取视频URL...")
    video_urls = load_video_urls_from_csv("export_urls.csv")
    
    # 检查是否有视频文件需要处理
    if not video_urls:
        print("⚠️  警告: 未能从CSV文件中读取到视频URL")
        print("💡 请确保 export_urls.csv 文件存在且包含有效的视频URL")
        print("📝 CSV文件格式应为:")
        print("   object,url")
        print("   filename1,https://your-bucket.oss-cn-region.aliyuncs.com/video1.mp4")
        print("   filename2,https://your-bucket.oss-cn-region.aliyuncs.com/video2.mp4")
        return
    
    try:
        print("🎯 阿里云Qwen3-VL模型批量视频分析")
        print("=" * 60)
        print(f"📂 待处理视频数量: {len(video_urls)}")
        
        # 初始化分析器
        analyzer = QwenVideoAnalyzer(api_key=api_key, fps=2.0)
        
        # 批量分析视频
        results = analyzer.batch_analyze_videos(video_urls, output_dir="video_analysis_results")
        
        print("\n🎉 视频分析完成！")
        print(f"📊 处理结果: 成功 {results['batch_summary']['successful_analyses']} 个，失败 {results['batch_summary']['failed_analyses']} 个")
        
    except Exception as e:
        print(f"❌ 批量分析过程中出错: {e}")
        print("💡 请检查API密钥配置和网络连接")

if __name__ == "__main__":
    main()