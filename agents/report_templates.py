"""
Report Templates for Summary Agent
Defines standardized templates for different report formats.
"""

# JSON template for structured data
JSON_TEMPLATE = {
    "report_metadata": {
        "report_title": "音视频分析综合报告",
        "generated_time": "",
        "video_id": "",
        "video_title": ""
    },
    "video_info": {
        "duration": "",
        "resolution": "",
        "file_size": "",
        "format": ""
    },
    "audio_analysis": {
        "transcription_summary": "",
        "key_points": [],
        "speakers": [],
        "transcription_quality": 0.0
    },
    "video_analysis": {
        "content_summary": "",
        "main_topics": [],
        "speakers": {},
        "chapters": {},
        "visual_elements": {
            "charts": [],
            "images": [],
            "tables": []
        }
    },
    "key_insights": {
        "combined_summary": "",
        "key_points": [],
        "recommendations": []
    }
}

# Markdown template
MARKDOWN_TEMPLATE = """# 音视频分析综合报告

## 报告信息
- **报告标题**: {report_title}
- **生成时间**: {generated_time}
- **视频ID**: {video_id}
- **视频标题**: {video_title}

## 视频基本信息
- **时长**: {duration}
- **分辨率**: {resolution}
- **文件大小**: {file_size}
- **格式**: {format}

## 音频转录分析摘要
### 转录内容摘要
{transcription_summary}

### 关键要点
{key_points_md}

### 识别到的演讲者
{speakers_md}

### 转录质量评分
{transcription_quality}

## 视频内容分析摘要
### 内容概述
{content_summary}

### 主要话题
{main_topics_md}

### 演讲者信息
{speakers_info_md}

### 章节结构
{chapters_md}

### 视觉元素
#### 图表
{charts_md}

#### 图像
{images_md}

#### 表格
{tables_md}

## 综合洞察与建议
### 综合摘要
{combined_summary}

### 关键观点
{insights_key_points_md}

### 建议
{recommendations_md}

---
*报告生成时间: {generated_time}*
"""

# Text template
TEXT_TEMPLATE = """
音视频分析综合报告
==================

报告信息:
--------
报告标题: {report_title}
生成时间: {generated_time}
视频ID: {video_id}
视频标题: {video_title}

视频基本信息:
------------
时长: {duration}
分辨率: {resolution}
文件大小: {file_size}
格式: {format}

音频转录分析摘要:
---------------
转录内容摘要:
{transcription_summary}

关键要点:
{key_points_text}

识别到的演讲者:
{speakers_text}

转录质量评分: {transcription_quality}

视频内容分析摘要:
---------------
内容概述:
{content_summary}

主要话题:
{main_topics_text}

演讲者信息:
{speakers_info_text}

章节结构:
{chapters_text}

视觉元素:
图表:
{charts_text}

图像:
{images_text}

表格:
{tables_text}

综合洞察与建议:
-------------
综合摘要:
{combined_summary}

关键观点:
{insights_key_points_text}

建议:
{recommendations_text}

----------------------------------------
报告生成时间: {generated_time}
"""