# Project Structure Overview

## Root Files

```
.
├── .env                           # Environment variables
├── .gitignore                     # Git ignores
├── README_Workflow.md             # Workflow guide (Chinese)
├── README_Workflow_en.md          # Workflow guide (English)
├── requirements.txt               # Dependencies
├── run_video_analysis.py          # Workflow runner
├── test_custom_prompt_agent.py    # Custom prompt agent tests
├── transcribe_audio.py            # Audio transcription script
├── video_analysis_agent_prompt.md     # Agent prompt (Chinese)
└── video_analysis_agent_prompt_en.md  # Agent prompt (English)
```

## Core Directories

### agents/ – Core Agent Components

```
agents/
├── __init__.py
├── base_agent.py
├── agent_factory.py
├── agent_orchestrator.py
├── agent_logger.py
├── agent_result.py
├── report_templates.py
├── custom_prompt_summary_agent.py   # Redacts names; language auto-selection (primary report agent)
├── qwen_video_analysis_agent.py
├── qwen_audio_transcription_agent.py
├── optimized_video_processor.py
└── summary_agent.py
```

### examples/ – Usage Examples

```
examples/
└── workflow_example.py
```

### video_analysis_results/ – Video Analysis Output

```
video_analysis_results/
├── <video_name>_raw_response.txt   # Model raw text (no JSON parsing)
└── batch_analysis_report.csv       # Batch analysis CSV
```

### summary_reports/ – Report Output

```
summary_reports/
├── <topic_en_slug>_zh.md           # Generated when non-English-native
└── <topic_en_slug>_en.md           # English copy or English-native report
```

## Core Scripts

### Audio Processing

- `transcribe_audio.py`
- `extract_audio.py`
- `audio_analysis_qwen.py`

### Video Processing

- `convert_ts_to_mp4.py`
- `split_video.py`
- `video_analysis_qwen.py` (saves raw `.txt`)

### Download & Upload

- `simple_downloader.py`
- `oss_uploader.py`

### Results Handling

- `extract_transcripts.py`
- `download_transcription_results.py`

## Tech Stack

- Python 3.8+
- DashScope SDK (Paraformer-8k-v2, Qwen3-VL-Plus)
- OSS SDK (`oss2`)
- FFmpeg
- AsyncIO

## Notes

- Reports follow privacy rules: person names are removed without mention.
- Language selection: English-native inputs produce only English reports; otherwise Chinese + English copy.