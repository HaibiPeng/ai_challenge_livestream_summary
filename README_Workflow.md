# 视频分析工作流使用指南

## 概述

视频分析工作流是一个完整的自动化系统，用于处理M3U8/视频文件并进行AI深度分析。系统采用模块化设计，包含以下核心组件：

1. **视频下载** (`agents/utils/simple_downloader.py`) - M3U8视频下载，支持并发下载
2. **格式转换** (`agents/utils/convert_ts_to_mp4.py`) - TS转MP4，支持智能码率调整
3. **视频拆分** (`agents/utils/split_video.py`) - 按时长拆分视频为多个片段
4. **音频提取** (`agents/utils/extract_audio.py`) - 从视频中提取高质量音频
5. **OSS上传** (`agents/utils/oss_uploader.py`) - 批量上传到阿里云OSS并生成CSV
6. **音频转录** (`agents/utils/audio_analysis_qwen.py`) - 使用通义千问进行语音转文字
7. **视频分析** (`agents/utils/video_analysis_qwen.py`) - 使用通义千问分析视频内容，保存原始文本为 `.txt`，不进行JSON解析
8. **结果提取** (`agents/utils/extract_transcripts.py`) - 提取并整合转录结果

## 快速开始

### 1. 环境要求

- **Python 3.8+**
- **FFmpeg** - 用于音视频处理
  ```bash
  # macOS
  brew install ffmpeg

  # Ubuntu/Debian
  sudo apt install ffmpeg

  # Windows
  # 从 https://ffmpeg.org/download.html 下载
  ```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

主要依赖包括：

- `dashscope` - 阿里云通义千问SDK
- `oss2` - 阿里云OSS SDK
- `requests` - HTTP请求库
- `python-dotenv` - 环境变量管理

### 3. 配置环境变量

在项目根目录创建 `.env` 文件：

```env
# 阿里云DashScope API配置（必需）
DASHSCOPE_API_KEY=your_dashscope_api_key_here

# 阿里云OSS配置（必需）
OSS_ACCESS_KEY_ID=your_oss_access_key_id_here
OSS_ACCESS_KEY_SECRET=your_oss_access_key_secret_here
OSS_REGION=cn-hangzhou
OSS_BUCKET_NAME=your_bucket_name_here
OSS_ENDPOINT=  # 可选，留空使用默认值
```

获取API密钥：

- DashScope API Key: 访问 [阿里云DashScope控制台](https://dashscope.console.aliyun.com/)
- OSS密钥: 访问 [阿里云访问控制RAM](https://ram.console.aliyun.com/)

### 4. 完整工作流程

#### 方式一：手动执行（推荐学习）

按顺序执行以下步骤，适合理解完整流程：

```bash
# 1. 下载M3U8视频
python3 -m agents.utils.simple_downloader --url "https://example.com/video.m3u8" -n "视频名称" --output_dir downloads

# 2. 转换为MP4格式
python3 -m agents.utils.convert_ts_to_mp4 downloads/视频名称.ts --output_dir preprocessed/video

# 3. 拆分视频（按20分钟）
python3 -m agents.utils.split_video preprocessed/video/视频名称.mp4 --segment-duration 1200 --output_dir preprocessed/video

# 4. 提取音频
python3 -m agents.utils.extract_audio preprocessed/video/视频名称_segments/视频名称_01.mp4 --quality high --output_dir preprocessed/audio

# 5. 上传到OSS并生成CSV
python3 -m agents.utils.oss_uploader --audio_dir preprocessed/audio --video_dir preprocessed/video/视频名称_segments --output_dir csv_files

# 6. 音频转录
python3 -m agents.utils.audio_analysis_qwen --csv_file csv_files/export_urls_audio.csv --output_dir transcription_results

# 7. 视频分析（保存原始文本为 .txt）
python3 -m agents.utils.video_analysis_qwen --csv_file csv_files/export_urls_video.csv --output_dir video_analysis_results --fps 2.0

# 8. 提取转录文本
python3 -m agents.utils.extract_transcripts --input_dir transcription_results --output_file final_transcripts.txt
```

#### 方式二：使用Agent自动化（推荐生产）

通过 `video_analysis_agent_prompt.md` 与 `video_analysis_agent_prompt_en.md` 定义的AI Agent自动执行完整流程，适合批量处理；Agent遵循最新规范：视频理解仅保存模型原始返回文本为 `.txt`，报告生成隐去人名且不说明该操作；如果视频与语音原本为英文，则仅生成英文报告，不生成中文报告；否则生成中文报告并自动翻译英文副本；报告统一使用 `CustomPromptSummaryAgent`。

## 核心脚本详解

### 1. 视频下载 (`agents/utils/simple_downloader.py`)

**功能**: 下载M3U8格式视频，支持多线程并发

```bash
python3 -m agents.utils.simple_downloader -u "M3U8_URL" -n "输出文件名" -w 8
```

**参数说明**:

- `-u, --url`: M3U8视频URL（必需）
- `-n, --name`: 输出文件名（默认: video）
- `-w, --workers`: 并发下载线程数，范围1-32（默认: 8）
- `-d, --download-dir`: 下载目录（默认: downloads）
- `-p, --project-dir`: 项目根目录（默认: 当前目录）

**输出**: TS格式视频文件

---

### 2. 格式转换 (`agents/utils/convert_ts_to_mp4.py`)

**功能**: 将TS文件转换为MP4，支持智能码率调整和分辨率优化

```bash
python3 -m agents.utils.convert_ts_to_mp4 input.ts -o output.mp4 --keep-quality
```

**参数说明**:

- 位置参数: 输入TS文件路径
- `-o, --output`: 输出MP4文件名（可选）
- `-s, --size`: 目标文件大小（MB），默认500MB
- `--keep-quality`: 保持原视频质量（忽略--size参数）
- `-d, --output-dir`: 输出目录（默认: preprocessed/video）
- `-p, --project-dir`: 项目根目录（默认: 当前目录）

**特性**:

- 自动计算最优码率和分辨率
- 实时显示转换进度
- 优化网络播放（faststart）

---

### 3. 视频拆分 (`agents/utils/split_video.py`)

**功能**: 将视频按时长拆分为多个片段

```bash
python3 -m agents.utils.split_video input.mp4 -s 1200 -d output_dir
```

**参数说明**:

- 位置参数: 输入视频文件路径
- `-s, --segment-duration`: 每段时长（秒），默认1200（20分钟）
- `-n, --num-segments`: 拆分段数（与-s互斥）
- `-d, --output-dir`: 输出目录（默认: 输入文件同目录）
- `-p, --project-dir`: 项目根目录（默认: 当前目录）

**输出**: 按序号命名的视频片段（如 video_01.mp4, video_02.mp4）

---

### 4. 音频提取 (`agents/utils/extract_audio.py`)

**功能**: 从视频中提取音频并保存为MP3

```bash
python3 -m agents.utils.extract_audio input.mp4 -o output.mp3 -q high
```

**参数说明**:

- 位置参数: 输入视频文件路径
- `-o, --output`: 输出音频文件名（可选）
- `-q, --quality`: 音频质量，可选值: high/medium/standard/low（默认: high）
- `-d, --output-dir`: 输出目录（默认: preprocessed/audio）
- `-p, --project-dir`: 项目根目录（默认: 当前目录）

**质量选项**:

- `high`: 320kbps, 44.1kHz（高质量）
- `medium`: 192kbps, 44.1kHz（中等质量）
- `standard`: 128kbps, 44.1kHz（标准质量）
- `low`: 96kbps, 22.05kHz（低质量，节省空间）

---

### 5. OSS上传 (`agents/utils/oss_uploader.py`)

**功能**: 批量上传文件到阿里云OSS并生成CSV URL列表

```bash
# 单文件上传
python3 -m agents.utils.oss_uploader --file /path/to/file.mp4 --key video/test.mp4

# 批量上传（JSON配置）
python3 -m agents.utils.oss_uploader --batch upload_list.json
```

**参数说明**:

- `--file, -f`: 单个文件的本地路径
- `--key, -k`: 单个文件的OSS对象键
- `--batch, -b`: 批量上传的JSON配置文件

**JSON配置格式**:

```json
[
  {
    "local_path": "/path/to/video1.mp4",
    "oss_key": "video/video1.mp4"
  },
  {
    "local_path": "/path/to/audio1.mp3",
    "oss_key": "audio/audio1.mp3"
  }
]
```

**自动生成CSV**:

- `export_urls_audio.csv` - 音频文件URL列表
- `export_urls_video.csv` - 视频文件URL列表

---

### 6. 音频转录 (`agents/utils/audio_analysis_qwen.py`)

**功能**: 使用通义千问Paraformer-8k-v2模型进行批量音频转录

```bash
python3 -m agents.utils.audio_analysis_qwen --csv_file csv_files/export_urls_audio.csv --output_dir transcription_results
```

**参数说明**:

- `--csv_file, -c`: 音频URL的CSV文件路径（默认: csv_files/export_urls_audio.csv）
- `--output_dir, -o`: 转录结果输出目录（默认: transcription_results）
- `--project_dir, -p`: 项目根目录（默认: 当前目录）

**特性**:

- 批量异步转录，支持中英文
- 自动等待任务完成
- 生成JSON格式结果文件

**输出**: `batch_transcription_result.json`

---

### 7. 视频分析 (`agents/utils/video_analysis_qwen.py`)

**功能**: 使用通义千问Qwen3-VL-Plus模型分析视频内容

```bash
python3 -m agents.utils.video_analysis_qwen --csv_file csv_files/export_urls_video.csv --output_dir video_analysis_results --fps 2.0
```

**参数说明**:

- `--csv_file, -c`: 视频URL的CSV文件路径（默认: csv_files/export_urls_video.csv）
- `--output_dir, -o`: 分析结果输出目录（默认: video_analysis_results）
- `--fps`: 视频采样帧率，范围0.1-10.0（默认: 2.0）
- `--project_dir, -p`: 项目根目录（默认: 当前目录）

**分析内容**:

- 视频概览和主题
- PPT内容提取（文字、图表、数据）
- 时间线分析
- 核心观点总结

**输出**:

- 每个视频的原始分析文本文件：`video_analysis_results/<name>_raw_response.txt`
- 批量分析CSV报告：`video_analysis_results/batch_analysis_report.csv`

---

### 8. 结果提取 (`agents/utils/extract_transcripts.py`)

**功能**: 从转录结果中提取纯文本

```bash
python3 -m agents.utils.extract_transcripts --input_dir transcription_results --output_file final_transcripts.txt
```

**参数说明**:

- `--input_dir, -i`: 转录结果JSON文件所在目录（默认: transcription_results）
- `--output_file, -o`: 输出文本文件路径（可选）

## 输出结构

标准的项目输出目录结构（示例）：

```
{任务名称}_analysis/
├── downloads/                      # 原始下载文件
│   └── 视频名称.ts
├── preprocessed/                   # 预处理文件
│   ├── video/                     # MP4视频文件
│   │   ├── 视频名称.mp4
│   │   └── 视频名称_segments/     # 拆分后的视频片段
│   │       ├── 视频名称_01.mp4
│   │       ├── 视频名称_02.mp4
│   │       └── ...
│   └── audio/                     # 提取的音频文件
│       ├── 视频名称_01_audio.mp3
│       ├── 视频名称_02_audio.mp3
│       └── ...
├── csv_files/                      # OSS URL导出文件
│   ├── export_urls_audio.csv
│   └── export_urls_video.csv
├── transcription_results/          # 音频转录结果
│   └── batch_transcription_result.json
├── video_analysis_results/         # 视频分析结果
│   ├── 视频名称_01_raw_response.txt
│   ├── 视频名称_02_raw_response.txt
│   └── batch_analysis_report.csv
├── summary_reports/                # 生成的中文报告与英文副本（按英文主题slug命名）
│   ├── <topic_en_slug>_zh.md       # 如果非英文原生
│   └── <topic_en_slug>_en.md       # 英文副本或英文原生报告
└── logs/                          # 日志文件（可选）
    └── workflow.log
```

## 使用示例

### 示例1: 分析单个视频片段

```bash
# 假设你有一个本地MP4文件
VIDEO_FILE="presentation.mp4"

# 1. 提取音频
python3 -m agents.utils.extract_audio "$VIDEO_FILE" -q high -d audio_output

# 2. 上传到OSS
python3 -m agents.utils.oss_uploader --file "$VIDEO_FILE" --key "video/presentation.mp4"
python3 -m agents.utils.oss_uploader --file "audio_output/presentation_audio.mp3" --key "audio/presentation.mp3"

# 3. 创建CSV文件（手动或使用脚本生成）
echo "object,url" > video_urls.csv
echo "presentation.mp4,https://your-bucket.oss-cn-hangzhou.aliyuncs.com/video/presentation.mp4" >> video_urls.csv

# 4. 分析视频
python3 -m agents.utils.video_analysis_qwen --csv_file video_urls.csv --fps 2.0
```

### 示例2: 下载并分析M3U8视频

```bash
# 1. 下载M3U8视频
python3 -m agents.utils.simple_downloader \
  -u "https://example.com/video.m3u8" \
  -n "tech_talk" \
  -w 16

# 2. 转换为MP4
python3 -m agents.utils.convert_ts_to_mp4 \
  downloads/tech_talk.ts \
  -o tech_talk.mp4 \
  --keep-quality

# 3. 拆分视频（20分钟一段）
python3 -m agents.utils.split_video \
  preprocessed/video/tech_talk.mp4 \
  -s 1200

# 4. 批量提取音频
for file in preprocessed/video/tech_talk_segments/*.mp4; do
  python3 -m agents.utils.extract_audio "$file" -q high
done

# 5. 批量上传并生成CSV（可使用脚本自动化）
# ... 上传逻辑 ...

# 6. 音频转录
python3 -m agents.utils.audio_analysis_qwen \
  --csv_file csv_files/export_urls_audio.csv

# 7. 视频分析（保存原始文本为 .txt）
python3 -m agents.utils.video_analysis_qwen \
  --csv_file csv_files/export_urls_video.csv \
  --fps 2.0
```

### 示例3: 使用AI Agent自动化

参考 `video_analysis_agent_prompt.md` 与 `video_analysis_agent_prompt_en.md` 定义的工作流，通过AI Agent自动执行：

```bash
# Agent会自动执行以下步骤：
# 1. 创建项目目录结构
# 2. 下载视频
# 3. 格式转换
# 4. 视频拆分
# 5. 音频提取
# 6. OSS上传
# 7. 音频转录
# 8. 视频分析（仅保存原始文本 .txt）
# 9. 生成报告（隐去人名；英文原生仅输出英文，否则中文+英文副本）
```

## 配置说明

### DashScope API密钥

用于访问阿里云通义千问AI模型（音频转录和视频分析）。

**获取步骤**:

1. 访问 [阿里云DashScope控制台](https://dashscope.console.aliyun.com/)
2. 登录阿里云账号
3. 开通DashScope服务
4. 创建API Key并复制到 `.env` 文件

**使用的模型**:

- 音频转录: `paraformer-8k-v2` (支持中英文)
- 视频分析: `qwen3-vl-plus` (支持视频理解)

### OSS存储配置

用于存储和访问音视频文件。

**配置项说明**:

- `OSS_ACCESS_KEY_ID`: 阿里云AccessKey ID
- `OSS_ACCESS_KEY_SECRET`: 阿里云AccessKey Secret
- `OSS_REGION`: OSS区域，如 `cn-hangzhou`、`cn-beijing` 等
- `OSS_BUCKET_NAME`: 已创建的Bucket名称
- `OSS_ENDPOINT`: （可选）自定义访问域名，留空使用默认值

**获取AccessKey**:

1. 访问 [阿里云RAM控制台](https://ram.console.aliyun.com/users)
2. 创建RAM用户或使用主账号
3. 为用户添加 `AliyunOSSFullAccess` 权限
4. 创建AccessKey并妥善保管

**Bucket设置**:

- 读写权限: 建议设置为 `公共读` 或使用签名URL
- 跨域配置: 如需浏览器访问，配置CORS规则

## 注意事项

### 文件处理限制

1. **OSS上传**:

   - 简单上传支持最大5GB文件
   - 超大文件建议使用分片上传（脚本暂不支持）
2. **视频格式**:

   - 输入支持: M3U8, TS, MP4, AVI, MKV, MOV等
   - 输出格式: MP4 (H.264编码)
   - 音频格式: MP3 (最通用)
3. **视频拆分**:

   - 建议单段时长: 10-20分钟（600-1200秒）
   - 通义千问视频分析对单个视频有时长限制

### API使用限制

1. **DashScope限流**:

   - 音频转录: 批量转录自动处理多文件
   - 视频分析: 脚本自动添加延迟避免限流
   - 建议: 大批量任务分批处理
2. **模型能力**:

   - 视频帧率(fps): 建议1.0-5.0，默认2.0
   - 音频格式: 支持MP3, WAV, AAC等
   - 视频质量: 影响PPT文字识别准确度

### 费用说明

使用本系统会产生以下费用：

1. **阿里云OSS**:

   - 存储费用: 按存储量计费
   - 流量费用: 外网下载流量（上传免费）
   - 请求费用: API调用次数
2. **阿里云DashScope**:

   - 音频转录: 按音频时长计费
   - 视频分析: 按视频时长和采样帧数计费
   - 查看最新定价: [DashScope定价](https://dashscope.console.aliyun.com/billing)

**成本优化建议**:

- 及时清理OSS中不需要的文件
- 降低视频fps减少分析成本
- 使用低质量音频转码（如medium）节省存储

### 安全性

⚠️ **重要安全提示**:

1. **密钥管理**:

   - ✅ 将 `.env` 添加到 `.gitignore`
   - ✅ 不要将密钥硬编码在代码中
   - ✅ 定期轮换AccessKey
   - ✅ 使用RAM用户而非主账号密钥
2. **OSS权限**:

   - ✅ 最小权限原则：仅授予必需的OSS权限
   - ✅ 设置Bucket防盗链
   - ✅ 启用访问日志监控异常访问
3. **网络安全**:

   - ✅ 确保HTTPS连接
   - ✅ 稳定的网络环境（上传大文件时）

## 故障排查

### 环境配置问题

**问题**: `ValueError: DASHSCOPE_API_KEY未配置`

**解决方案**:

1. 检查项目根目录是否有 `.env` 文件
2. 确认 `.env` 中已设置 `DASHSCOPE_API_KEY=your_key`
3. API Key格式正确，无多余空格

---

**问题**: `❌ 错误: 未找到FFmpeg`

**解决方案**:

```bash
# macOS
brew install ffmpeg

# Ubuntu
sudo apt install ffmpeg

# 验证安装
ffmpeg -version
```

### OSS相关问题

**问题**: `❌ 文件上传失败: AccessDenied`

**解决方案**:

1. 检查 `.env` 中的OSS配置是否正确
2. 确认AccessKey有OSS写入权限
3. 检查Bucket名称和Region是否匹配
4. 验证Bucket权限设置（需要允许写入）

---

**问题**: CSV文件中的URL无法访问

**解决方案**:

1. 检查Bucket读权限（设置为公共读或使用签名URL）
2. 确认防火墙/安全组允许访问
3. 验证URL格式: `https://{bucket}.oss-{region}.aliyuncs.com/{key}`

### AI分析问题

**问题**: `❌ 音频转录失败: InvalidParameter`

**解决方案**:

1. 确保音频URL可公网访问（测试: 浏览器打开URL）
2. 检查音频格式是否支持（MP3、WAV、AAC等）
3. 验证音频文件未损坏
4. 检查文件大小是否超限

---

**问题**: `❌ 视频分析失败: NetworkError` 或 `Connection broken`

**解决方案**:

1. 检查网络连接稳定性
2. 脚本已内置重试机制（最多3次）
3. 降低视频fps参数（如从5.0降到2.0）
4. 检查视频URL是否有效且可访问
5. 确认视频时长在模型支持范围内

---

**问题**: 视频分析结果质量不高

**优化建议**:

1. 提高fps参数（增加采样帧数）
2. 使用更高清晰度的视频源
3. 确保视频中的PPT文字清晰可读
4. 对长视频先拆分再分析

### 文件处理问题

**问题**: M3U8下载失败或不完整

**解决方案**:

1. 检查M3U8 URL是否有效
2. 增加并发线程数: `-w 16`
3. 检查网络连接和防火墙
4. 某些视频可能需要特定的请求头

---

**问题**: 视频转换后文件过大或过小

**解决方案**:

1. 使用 `--keep-quality` 保持原质量
2. 或使用 `-s 500` 指定目标大小（MB）
3. 脚本会自动调整码率和分辨率

### 性能优化

1. **加快下载速度**:

   - 增加并发数: `-w 16` 或 `-w 32`
   - 确保网络带宽充足
2. **减少处理时间**:

   - 降低音频质量: `-q medium` 或 `-q standard`
   - 降低视频fps: `--fps 1.0`
3. **节省存储空间**:

   - 使用较小的目标文件大小: `-s 300`
   - 及时清理中间文件（downloads/目录）

## 技术栈

### 核心依赖

- **Python 3.8+**: 主要编程语言
- **FFmpeg**: 音视频编解码和处理
- **阿里云 DashScope SDK** (`dashscope`): AI模型调用
  - Paraformer-8k-v2: 音频转录
  - Qwen3-VL-Plus: 视频理解
- **阿里云 OSS SDK v2** (`oss2`): 对象存储
- **Requests**: HTTP网络请求
- **python-dotenv**: 环境变量管理

### 工具特性

- **并发下载**: ThreadPoolExecutor实现多线程下载
- **智能转码**: 自动计算最优码率和分辨率
- **进度监控**: 实时显示处理进度和预估时间
- **错误重试**: 网络异常自动重试机制
- **流式处理**: AI分析结果流式输出

## 项目结构

```
video-download/
├── agents/
│   ├── __init__.py
│   ├── ... (Agent核心组件)
│   └── utils/
│       ├── simple_downloader.py
│       ├── convert_ts_to_mp4.py
│       ├── split_video.py
│       ├── extract_audio.py
│       ├── oss_uploader.py
│       ├── audio_analysis_qwen.py
│       ├── video_analysis_qwen.py
│       └── extract_transcripts.py
├── run_summary.py
├── requirements.txt
├── video_analysis_agent_prompt.md
└── README_Workflow.md
```
