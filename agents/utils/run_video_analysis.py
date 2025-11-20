#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频分析工作流执行脚本

展示如何使用模块化的Agent系统完成视频分析任务

使用示例：
    # 基础用法 - 执行完整预处理流程
    python3 run_video_analysis.py --url "视频URL" --name "视频名称"
    
    # 仅执行某个Agent
    python3 run_video_analysis.py --agent download --url "视频URL" --name "视频名称"
    
    # 执行AI分析（需先完成预处理和OSS上传）
    python3 run_video_analysis.py --stage ai_analysis --project_dir "项目目录"
"""

import argparse
import sys
from pathlib import Path

# 添加agents目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.orchestrator import AgentOrchestrator
from agents import (
    ProjectInitAgent,
    DownloadAgent,
    VideoProcessingAgent,
    AudioExtractionAgent,
    OSSUploadAgent,
    AnalysisAgent,
    SummaryAgent
)


def main():
    parser = argparse.ArgumentParser(
        description='模块化Agent视频分析系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:

1. 执行完整预处理流程（下载、转换、拆分、提取音频）:
   python3 run_video_analysis.py --url "https://example.com/video.m3u8" --name "企业安全合规"

2. 仅执行特定Agent:
   python3 run_video_analysis.py --agent download --url "..." --name "视频名称"
   python3 run_video_analysis.py --agent oss_upload --project_dir "项目目录" --audio_dir "preprocessed/audio" --video_dir "preprocessed/video"

3. 执行AI分析阶段（需先完成OSS上传和CSV准备）:
   python3 run_video_analysis.py --stage ai_analysis --project_dir "项目目录"

可用的Agent:
   - project_init: 创建项目目录结构
   - download: 下载视频
   - video_processing: 视频格式转换和拆分
   - audio_extraction: 音频提取
   - oss_upload: 上传到OSS并生成CSV
   - analysis: AI分析（音频转录和视频分析）
   - summary: 生成综合报告
        """
    )
    
    # 基本参数
    parser.add_argument('--url', help='视频URL')
    parser.add_argument('--name', help='视频名称')
    parser.add_argument('--project_dir', help='项目目录路径')
    
    # 执行模式
    parser.add_argument('--stage', choices=['preprocessing', 'ai_analysis', 'complete'],
                       default='preprocessing',
                       help='执行阶段：preprocessing（预处理）, ai_analysis（AI分析）, complete（完整流程）')
    
    parser.add_argument('--agent', choices=['project_init', 'download', 'video_processing', 
                                            'audio_extraction', 'oss_upload', 'analysis', 'summary'],
                       help='仅执行指定的单个Agent')
    
    # 参数传递
    parser.add_argument('--num_segments', type=int, default=10,
                       help='视频拆分片段数（默认：10）')
    parser.add_argument('--fps', type=float, default=2.0,
                       help='视频分析抽帧频率（默认：2.0）')
    parser.add_argument('--operation', help='video_processing Agent的操作类型（convert/split）')
    parser.add_argument('--input_file', help='输入文件路径')
    parser.add_argument('--audio_dir', help='音频文件目录（用于OSS上传）')
    parser.add_argument('--video_dir', help='视频文件目录（用于OSS上传）')
    
    args = parser.parse_args()
    
    # 创建编排器
    orchestrator = AgentOrchestrator(args.project_dir)
    orchestrator.register_agents()
    
    # 执行单个Agent
    if args.agent:
        print(f"\n{'='*80}")
        print(f"执行Agent: {args.agent}")
        print(f"{'='*80}\n")
        
        # 构建参数
        agent_params = {}
        
        if args.agent == "project_init":
            agent_params = {"project_name": args.name}
        
        elif args.agent == "download":
            if not args.url or not args.name:
                print("❌ download Agent需要 --url 和 --name 参数")
                return
            agent_params = {"url": args.url, "name": args.name}
        
        elif args.agent == "video_processing":
            if not args.operation or not args.input_file:
                print("❌ video_processing Agent需要 --operation 和 --input_file 参数")
                return
            agent_params = {
                "operation": args.operation,
                "input_file": args.input_file
            }
            if args.operation == "split":
                agent_params["num_segments"] = args.num_segments
        
        elif args.agent == "audio_extraction":
            if not args.input_file:
                print("❌ audio_extraction Agent需要 --input_file 参数")
                return
            agent_params = {"input_file": args.input_file}
        
        elif args.agent == "oss_upload":
            agent_params = {
                "audio_dir": args.audio_dir,
                "video_dir": args.video_dir
            }
        
        elif args.agent == "analysis":
            if not args.operation:
                print("❌ analysis Agent需要 --operation 参数（audio/video）")
                return
            agent_params = {"operation": args.operation}
        
        elif args.agent == "summary":
            agent_params = {"video_name": args.name or "未知视频"}
        
        result = orchestrator.execute_agent(args.agent, **agent_params)
        print(f"\n执行结果:")
        import json
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    # 执行预定义的工作流阶段
    elif args.stage:
        if args.stage == "preprocessing":
            if not args.url or not args.name:
                print("❌ preprocessing阶段需要 --url 和 --name 参数")
                return
            
            result = orchestrator.run_complete_workflow(
                video_url=args.url,
                video_name=args.name,
                num_segments=args.num_segments
            )
            
            print(f"\n{'='*80}")
            print("预处理阶段完成")
            print(f"{'='*80}")
            print(f"项目目录: {result.get('project_dir')}")
            print(f"视频片段数: {len(result.get('segment_files', []))}")
            print(f"音频文件数: {len(result.get('audio_files', []))}")
            print("\n下一步操作:")
            for step in result.get('next_steps', []):
                print(f"  - {step}")
            
        elif args.stage == "ai_analysis":
            if not args.project_dir:
                print("❌ ai_analysis阶段需要 --project_dir 参数")
                return
            
            result = orchestrator.run_ai_analysis(fps=args.fps)
            
            if result.get("success"):
                print(f"\n{'='*80}")
                print("AI分析完成")
                print(f"{'='*80}")
                print(f"报告文件: {result.get('summary', {}).get('report_file')}")
            else:
                print(f"\n❌ AI分析失败: {result.get('error')}")
        
        # 保存工作流日志
        orchestrator.save_workflow_log()


if __name__ == "__main__":
    main()
