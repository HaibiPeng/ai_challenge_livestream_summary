# Video Analysis Workflow Guide

## Overview

The video analysis workflow is a complete automation system for processing M3U8/video files and performing AI-based deep analysis. The modular design includes:

1. Video Download (`simple_downloader.py`) – M3U8 download with concurrency
2. Format Conversion (`convert_ts_to_mp4.py`) – TS→MP4 with bitrate optimization
3. Video Splitting (`split_video.py`) – split by duration
4. Audio Extraction (`extract_audio.py`) – extract high-quality audio
5. OSS Upload (`oss_uploader.py`) – batch upload and CSV generation
6. Audio Transcription (`audio_analysis_qwen.py`) – speech-to-text with DashScope
7. Video Analysis (`video_analysis_qwen.py`) – analyze video content and save the model’s raw text as `.txt` (no JSON parsing)
8. Results Extraction (`extract_transcripts.py`) – extract transcription text

## Quick Start

### 1. Requirements

- Python 3.8+
- FFmpeg

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Key dependencies:
- `dashscope` – DashScope SDK
- `oss2` – OSS SDK
- `requests` – HTTP client
- `python-dotenv` – environment management

### 3. Configure Environment

Create `.env` in the project root:

```env
DASHSCOPE_API_KEY=your_dashscope_api_key_here
OSS_ACCESS_KEY_ID=your_oss_access_key_id_here
OSS_ACCESS_KEY_SECRET=your_oss_access_key_secret_here
OSS_REGION=cn-hangzhou
OSS_BUCKET_NAME=your_bucket_name_here
```

### 4. Full Workflow (Manual)

Follow the steps to understand the process:

```bash
# 1. Download M3U8
python3 -m agents.download_agent --url "https://example.com/video.m3u8" --name "video_name" --output_dir downloads

# 2. Convert to MP4
python3 -m agents.optimized_video_processor --input downloads/video_name.mp4 --output_dir preprocessed/video

# 3. Split video (20 minutes per segment)
python3 -m agents.optimized_video_processor --input preprocessed/video/video_name.mp4 --segment-duration 1200 --output_dir preprocessed/video

# 4. Extract audio
python3 -m agents.optimized_video_processor --input preprocessed/video/video_name_segments/video_name_01.mp4 --extract-audio --audio-quality high --output_dir preprocessed/audio

# 5. Upload to OSS and generate CSV
python3 -m agents.oss_upload_agent --file preprocessed/video/video_name.mp4 --key video/video_name.mp4

# 6. Audio transcription
python3 -m agents.qwen_audio_transcription_agent --csv_file csv_files/export_urls_audio.csv --output_dir transcription_results

# 7. Video analysis (save raw text)
python3 -m agents.qwen_video_analysis_agent --csv_file csv_files/export_urls_video.csv --output_dir video_analysis_results --fps 2.0
```

### 5. Automated via Agent (Production)

Use `video_analysis_agent_prompt.md` and `video_analysis_agent_prompt_en.md` for end-to-end automation. The Agent follows the latest rules:
- Save model raw output as `.txt` without JSON parsing
- Hide person names in reports silently
- Language selection:
  - If both video content and speech are originally English, generate only the English report
  - Otherwise generate the Chinese report and auto-translate/save an English copy
- Reports are generated via `CustomPromptSummaryAgent`.

## Core Scripts

- `simple_downloader.py` – M3U8 download
- `convert_ts_to_mp4.py` – convert TS to MP4
- `split_video.py` – split video by duration
- `extract_audio.py` – extract audio
- `oss_uploader.py` – OSS upload
- `audio_analysis_qwen.py` – audio transcription
- `video_analysis_qwen.py` – video analysis saving `.txt`
- `extract_transcripts.py` – transcription extraction

## Output Structure (Example)

```
{task_name}_analysis/
├── downloads/
├── preprocessed/
│   ├── video/
│   └── audio/
├── csv_files/
│   ├── export_urls_audio.csv
│   └── export_urls_video.csv
├── transcription_results/
├── video_analysis_results/
│   ├── <video_name>_raw_response.txt
│   └── batch_analysis_report.csv
├── summary_reports/
│   ├── <topic_en_slug>_zh.md      # Non-English-native only
│   └── <topic_en_slug>_en.md      # English copy or English-native report
└── logs/
```

## Example: Analyze a Single Video

```bash
python3 video_analysis_qwen.py --csv_file csv_files/export_urls_video.csv --fps 2.0
```

## Security & Troubleshooting

- Never log secrets; store in `.env`
- Ensure OSS URLs are publicly accessible or use signed URLs
- DashScope network errors are retried; reduce `fps` to lower cost

## Tech Stack

- Python 3.8+
- FFmpeg
- DashScope SDK (Paraformer-8k-v2, Qwen3-VL-Plus)
- OSS SDK (`oss2`)
- Requests, python-dotenv