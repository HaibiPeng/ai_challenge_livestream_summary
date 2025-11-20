# 项目结构概览

## 根目录文件

```
.
├── .env                           # 环境变量配置文件
├── .gitignore                     # Git忽略文件配置
├── README_Workflow.md             # 工作流使用指南（支持英文原生仅输出英文报告）
├── requirements.txt               # 项目依赖文件
├── run_video_analysis.py          # 视频分析工作流执行脚本
├── test_custom_prompt_agent.py    # 自定义Prompt Agent测试脚本
├── transcribe_audio.py            # 音频转录脚本
├── video_analysis_agent_prompt.md  # 视频分析Agent提示词（中文）
└── video_analysis_agent_prompt_en.md  # 视频分析Agent提示词（英文）
```

## 核心目录结构

### agents/ - Agent框架核心组件

```
agents/
├── __init__.py                    # 包初始化文件
├── README.md                      # Agent框架说明
├── base_agent.py                  # Agent基类定义
├── agent_factory.py               # Agent工厂类
├── agent_orchestrator.py          # Agent编排器
├── agent_logger.py                # 标准化日志记录器
├── agent_result.py                # 标准结果格式定义
├── report_templates.py            # 报告模板
├── custom_prompt_summary_agent.py # 报告生成Agent（统一使用）
└── example_summary_usage.py       # 使用示例
```

### examples/ - 使用示例

```
examples/
└── custom_prompt_summary_example.py  # 自定义Prompt报告生成示例
```

### video_analysis_results/ - 视频分析输出

```
video_analysis_results/
├── <视频名称>_raw_response.txt     # 模型原始返回（不解析JSON）
└── batch_analysis_report.csv       # 批量分析CSV报告
```

### summary_reports/ - 报告输出目录（按英文主题slug命名）

```
summary_reports/
├── <topic_en_slug>_zh.md          # 非英文原生时生成
└── <topic_en_slug>_en.md          # 英文副本或英文原生报告
```

### example_reports/ - 示例报告输出目录

```
example_reports/
├── business_summary.markdown     # 业务价值报告
├── concise_summary.txt           # 简洁版报告
├── executive_summary.json        # 高管摘要报告
└── technical_summary.markdown    # 技术细节报告
```

### test_reports/ - 测试报告输出目录

```
test_reports/
└── test_summary.json             # 测试报告
```

## 核心脚本文件

### 音频处理相关

- `transcribe_audio.py`          # 音频转录脚本
- `extract_audio.py`             # 音频提取工具
- `audio_analysis_qwen.py`        # 音频分析脚本

### 视频处理相关

- `convert_ts_to_mp4.py`         # TS转MP4转换器
- `split_video.py`              # 视频拆分工具
- `video_analysis_qwen.py`       # 视频分析脚本

### 下载和上传相关

- `simple_downloader.py`         # M3U8视频下载器
- `oss_uploader.py`             # OSS上传工具

### 结果处理相关

- `extract_transcripts.py`      # 转录文本提取
- `download_transcription_results.py`  # 下载转录结果

## 新增功能模块

### CustomPromptSummaryAgent

- 文件: `agents/custom_prompt_summary_agent.py`
- 功能: 支持用户自定义Prompt的报告生成Agent
- 特点:
  - 灵活的Prompt支持
  - 多种预定义报告模板
  - 多格式输出(JSON/Markdown/TXT)
  - 易于扩展

### 使用示例

- 文件: `examples/custom_prompt_summary_example.py`
- 功能: 展示如何使用CustomPromptSummaryAgent
- 包含: 技术细节、业务价值、高管摘要、简洁版四种报告生成示例

## 项目特色

1. **模块化设计**: 每个功能都是独立的模块，可以单独调用或组合使用
2. **标准化接口**: 所有Agent遵循统一的接口标准，便于扩展和维护
3. **灵活编排**: 支持顺序执行、并行执行和复杂工作流
4. **自定义能力**: 新增支持用户自定义Prompt的报告生成功能
5. **多格式输出**: 支持JSON、Markdown、TXT等多种输出格式
6. **完善文档**: 提供详细的架构分析、重构建议和使用示例

## 技术栈

- **Python 3.8+**: 主要编程语言
- **阿里云DashScope SDK**: AI模型调用
- **阿里云OSS SDK**: 对象存储服务
- **FFmpeg**: 音视频编解码和处理
- **AsyncIO**: 异步处理框架
- **JSON**: 数据交换格式

## 项目价值

1. **功能增强**: 新增用户自定义Prompt支持，提升系统灵活性
2. **架构优化**: 保持现有架构稳定性的同时增强了扩展性
3. **技术前瞻**: 提供了LangGraph重构的技术路线图
4. **文档完善**: 提供了完整的架构分析和使用指南
5. **实用性强**: 生成了实际可用的转录结果和报告
