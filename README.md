# Video Analysis Workflow Usage Guide

## Overview

The Video Analysis Workflow is a complete automated system for processing M3U8/video files and performing in-depth AI analysis. The system uses a modular design and includes the following core components:

1.  **Video Download** (`agents/utils/simple_downloader.py`) - M3U8 video download with support for concurrent downloads.
2.  **Format Conversion** (`agents/utils/convert_ts_to_mp4.py`) - TS to MP4 conversion with support for intelligent bitrate adjustment.
3.  **Video Splitting** (`agents/utils/split_video.py`) - Splits video into multiple segments by duration.
4.  **Audio Extraction** (`agents/utils/extract_audio.py`) - Extracts high-quality audio from video.
5.  **OSS Upload** (`agents/utils/oss_uploader.py`) - Batch uploads to Aliyun OSS and generates a CSV.
6.  **Audio Transcription** (`agents/utils/audio_analysis_qwen.py`) - Transcribes speech to text using Qwen (Tongyi Qianwen).
7.  **Video Analysis** (`agents/utils/video_analysis_qwen.py`) - Analyzes video content using Qwen, saving the raw text as `.txt` without JSON parsing.
8.  **Result Extraction** (`agents/utils/extract_transcripts.py`) - Extracts and consolidates transcription results.

## Quick Start

### 1. Environment Requirements

-   **Python 3.8+**
-   **FFmpeg** - For audio and video processing.
    ```bash
    # macOS
    brew install ffmpeg

    # Ubuntu/Debian
    sudo apt install ffmpeg

    # Windows
    # Download from https://ffmpeg.org/download.html
    ```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Main dependencies include:

-   `dashscope` - Aliyun DashScope SDK
-   `oss2` - Aliyun OSS SDK
-   `requests` - HTTP library
-   `python-dotenv` - Environment variable management

### 3. Configure Environment Variables

Create a `.env` file in the project root directory:

```env
# Aliyun DashScope API Configuration (Required)
DASHSCOPE_API_KEY=your_dashscope_api_key_here

# Aliyun OSS Configuration (Required)
OSS_ACCESS_KEY_ID=your_oss_access_key_id_here
OSS_ACCESS_KEY_SECRET=your_oss_access_key_secret_here
OSS_REGION=cn-hangzhou
OSS_BUCKET_NAME=your_bucket_name_here
OSS_ENDPOINT=  # Optional, leave blank to use the default
```

To get API keys:

-   DashScope API Key: Visit the [Aliyun DashScope Console](https://dashscope.console.aliyun.com/)
-   OSS Key: Visit [Aliyun Access Control (RAM)](https://ram.console.aliyun.com/)

### 4. Complete Workflow

#### Method 1: Manual Execution (Recommended for Learning)

Execute the following steps in order to understand the complete process:

```bash
# 1. Download M3U8 video
python3 -m agents.utils.simple_downloader --url "https://example.com/video.m3u8" -n "VideoName" --output_dir downloads

# 2. Convert to MP4 format
python3 -m agents.utils.convert_ts_to_mp4 downloads/VideoName.ts --output_dir preprocessed/video

# 3. Split video (by 20 minutes)
python3 -m agents.utils.split_video preprocessed/video/VideoName.mp4 --segment-duration 1200 --output_dir preprocessed/video

# 4. Extract audio
python3 -m agents.utils.extract_audio preprocessed/video/VideoName_segments/VideoName_01.mp4 --quality high --output_dir preprocessed/audio

# 5. Upload to OSS and generate CSV
python3 -m agents.utils.oss_uploader --audio_dir preprocessed/audio --video_dir preprocessed/video/VideoName_segments --output_dir csv_files

# 6. Audio transcription
python3 -m agents.utils.audio_analysis_qwen --csv_file csv_files/export_urls_audio.csv --output_dir transcription_results

# 7. Video analysis (save raw text to .txt)
python3 -m agents.utils.video_analysis_qwen --csv_file csv_files/export_urls_video.csv --output_dir video_analysis_results --fps 2.0

# 8. Extract transcription text
python3 -m agents.utils.extract_transcripts --input_dir transcription_results --output_file final_transcripts.txt
```

#### Method 2: Automation with Agents (Recommended for Production)

Use the AI Agent defined in `video_analysis_agent_prompt.md` and `video_analysis_agent_prompt_en.md` to automate the entire workflow, suitable for batch processing. The Agent follows the latest specifications: video understanding only saves the model's raw response text as `.txt`; report generation redacts personal names without mentioning the action. If the video and audio are originally in English, only an English report is generated. Otherwise, a Chinese report is generated and automatically translated into an English copy. Reports are consistently generated using `CustomPromptSummaryAgent`.

## Core Script Details

### 1. Video Download (`agents/utils/simple_downloader.py`)

**Function**: Downloads M3U8 format videos with multi-threaded concurrency.

```bash
python3 -m agents.utils.simple_downloader -u "M3U8_URL" -n "output_filename" -w 8
```

**Parameters**:

-   `-u, --url`: M3U8 video URL (required)
-   `-n, --name`: Output filename (default: video)
-   `-w, --workers`: Number of concurrent download threads, range 1-32 (default: 8)
-   `-d, --download-dir`: Download directory (default: downloads)
-   `-p, --project-dir`: Project root directory (default: current directory)

**Output**: TS format video file

---

### 2. Format Conversion (`agents/utils/convert_ts_to_mp4.py`)

**Function**: Converts TS files to MP4, with support for intelligent bitrate adjustment and resolution optimization.

```bash
python3 -m agents.utils.convert_ts_to_mp4 input.ts -o output.mp4 --keep-quality
```

**Parameters**:

-   Positional argument: Input TS file path
-   `-o, --output`: Output MP4 filename (optional)
-   `-s, --size`: Target file size (MB), default 500MB
-   `--keep-quality`: Maintain original video quality (ignores --size)
-   `-d, --output-dir`: Output directory (default: preprocessed/video)
-   `-p, --project-dir`: Project root directory (default: current directory)

**Features**:

-   Automatically calculates optimal bitrate and resolution
-   Displays real-time conversion progress
-   Optimized for web playback (faststart)

---

### 3. Video Splitting (`agents/utils/split_video.py`)

**Function**: Splits a video into multiple segments by duration.

```bash
python3 -m agents.utils.split_video input.mp4 -s 1200 -d output_dir
```

**Parameters**:

-   Positional argument: Input video file path
-   `-s, --segment-duration`: Duration of each segment in seconds, default 1200 (20 minutes)
-   `-n, --num-segments`: Number of segments to split into (mutually exclusive with -s)
-   `-d, --output-dir`: Output directory (default: same as input file)
-   `-p, --project-dir`: Project root directory (default: current directory)

**Output**: Sequentially named video segments (e.g., video_01.mp4, video_02.mp4)

---

### 4. Audio Extraction (`agents/utils/extract_audio.py`)

**Function**: Extracts audio from a video and saves it as an MP3.

```bash
python3 -m agents.utils.extract_audio input.mp4 -o output.mp3 -q high
```

**Parameters**:

-   Positional argument: Input video file path
-   `-o, --output`: Output audio filename (optional)
-   `-q, --quality`: Audio quality, options: high/medium/standard/low (default: high)
-   `-d, --output-dir`: Output directory (default: preprocessed/audio)
-   `-p, --project-dir`: Project root directory (default: current directory)

**Quality Options**:

-   `high`: 320kbps, 44.1kHz (High quality)
-   `medium`: 192kbps, 44.1kHz (Medium quality)
-   `standard`: 128kbps, 44.1kHz (Standard quality)
-   `low`: 96kbps, 22.05kHz (Low quality, saves space)

---

### 5. OSS Upload (`agents/utils/oss_uploader.py`)

**Function**: Batch uploads files to Aliyun OSS and generates a CSV list of URLs.

```bash
# Single file upload
python3 -m agents.utils.oss_uploader --file /path/to/file.mp4 --key video/test.mp4

# Batch upload (JSON config)
python3 -m agents.utils.oss_uploader --batch upload_list.json
```

**Parameters**:

-   `--file, -f`: Local path of a single file
-   `--key, -k`: OSS object key for the single file
-   `--batch, -b`: JSON configuration file for batch uploads

**JSON Config Format**:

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

**Automatic CSV Generation**:

-   `export_urls_audio.csv` - List of audio file URLs
-   `export_urls_video.csv` - List of video file URLs

---

### 6. Audio Transcription (`agents/utils/audio_analysis_qwen.py`)

**Function**: Performs batch audio transcription using the Qwen Paraformer-8k-v2 model.

```bash
python3 -m agents.utils.audio_analysis_qwen --csv_file csv_files/export_urls_audio.csv --output_dir transcription_results
```

**Parameters**:

-   `--csv_file, -c`: CSV file path for audio URLs (default: csv_files/export_urls_audio.csv)
-   `--output_dir, -o`: Output directory for transcription results (default: transcription_results)
-   `--project_dir, -p`: Project root directory (default: current directory)

**Features**:

-   Batch asynchronous transcription, supports Chinese and English
-   Automatically waits for tasks to complete
-   Generates results in JSON format

**Output**: `batch_transcription_result.json`

---

### 7. Video Analysis (`agents/utils/video_analysis_qwen.py`)

**Function**: Analyzes video content using the Qwen Qwen3-VL-Plus model.

```bash
python3 -m agents.utils.video_analysis_qwen --csv_file csv_files/export_urls_video.csv --output_dir video_analysis_results --fps 2.0
```

**Parameters**:

-   `--csv_file, -c`: CSV file path for video URLs (default: csv_files/export_urls_video.csv)
-   `--output_dir, -o`: Output directory for analysis results (default: video_analysis_results)
-   `--fps`: Video sampling frame rate, range 0.1-10.0 (default: 2.0)
-   `--project_dir, -p`: Project root directory (default: current directory)

**Analysis Content**:

-   Video overview and theme
-   PPT content extraction (text, charts, data)
-   Timeline analysis
-   Summary of key points

**Output**:

-   Raw analysis text file for each video: `video_analysis_results/<name>_raw_response.txt`
-   Batch analysis CSV report: `video_analysis_results/batch_analysis_report.csv`

---

### 8. Result Extraction (`agents/utils/extract_transcripts.py`)

**Function**: Extracts plain text from transcription results.

```bash
python3 -m agents.utils.extract_transcripts --input_dir transcription_results --output_file final_transcripts.txt
```

**Parameters**:

-   `--input_dir, -i`: Directory containing the transcription result JSON file (default: transcription_results)
-   `--output_file, -o`: Output text file path (optional)

## Output Structure

A standard project output directory structure (example):

```
{TaskName}_analysis/
├── downloads/                      # Original downloaded files
│   └── VideoName.ts
├── preprocessed/                   # Preprocessed files
│   ├── video/                     # MP4 video files
│   │   ├── VideoName.mp4
│   │   └── VideoName_segments/     # Split video segments
│   │       ├── VideoName_01.mp4
│   │       ├── VideoName_02.mp4
│   │       └── ...
│   └── audio/                     # Extracted audio files
│       ├── VideoName_01_audio.mp3
│       ├── VideoName_02_audio.mp3
│       └── ...
├── csv_files/                      # Exported OSS URL files
│   ├── export_urls_audio.csv
│   └── export_urls_video.csv
├── transcription_results/          # Audio transcription results
│   └── batch_transcription_result.json
├── video_analysis_results/         # Video analysis results
│   ├── VideoName_01_raw_response.txt
│   ├── VideoName_02_raw_response.txt
│   └── batch_analysis_report.csv
├── summary_reports/                # Generated Chinese report and English copy (named by English topic slug)
│   ├── <topic_en_slug>_zh.md       # If not originally English
│   └── <topic_en_slug>_en.md       # English copy or original English report
└── logs/                          # Log files (optional)
    └── workflow.log
```

## Usage Examples

### Example 1: Analyze a Single Video Segment

```bash
# Assume you have a local MP4 file
VIDEO_FILE="presentation.mp4"

# 1. Extract audio
python3 -m agents.utils.extract_audio "$VIDEO_FILE" -q high -d audio_output

# 2. Upload to OSS
python3 -m agents.utils.oss_uploader --file "$VIDEO_FILE" --key "video/presentation.mp4"
python3 -m agents.utils.oss_uploader --file "audio_output/presentation_audio.mp3" --key "audio/presentation.mp3"

# 3. Create a CSV file (manually or with a script)
echo "object,url" > video_urls.csv
echo "presentation.mp4,https://your-bucket.oss-cn-hangzhou.aliyuncs.com/video/presentation.mp4" >> video_urls.csv

# 4. Analyze video
python3 -m agents.utils.video_analysis_qwen --csv_file video_urls.csv --fps 2.0
```

### Example 2: Download and Analyze an M3U8 Video

```bash
# 1. Download M3U8 video
python3 -m agents.utils.simple_downloader \
  -u "https://example.com/video.m3u8" \
  -n "tech_talk" \
  -w 16

# 2. Convert to MP4
python3 -m agents.utils.convert_ts_to_mp4 \
  downloads/tech_talk.ts \
  -o tech_talk.mp4 \
  --keep-quality

# 3. Split video (20 minutes per segment)
python3 -m agents.utils.split_video \
  preprocessed/video/tech_talk.mp4 \
  -s 1200

# 4. Batch extract audio
for file in preprocessed/video/tech_talk_segments/*.mp4; do
  python3 -m agents.utils.extract_audio "$file" -q high
done

# 5. Batch upload and generate CSV (can be automated with a script)
# ... upload logic ...

# 6. Audio transcription
python3 -m agents.utils.audio_analysis_qwen \
  --csv_file csv_files/export_urls_audio.csv

# 7. Video analysis (save raw text to .txt)
python3 -m agents.utils.video_analysis_qwen \
  --csv_file csv_files/export_urls_video.csv \
  --fps 2.0
```

### Example 3: Automation with AI Agent

Refer to the workflow defined in `video_analysis_agent_prompt.md` and `video_analysis_agent_prompt_en.md` to execute automatically via an AI Agent:

```bash
# The Agent will automatically perform the following steps:
# 1. Create project directory structure
# 2. Download video
# 3. Convert format
# 4. Split video
# 5. Extract audio
# 6. Upload to OSS
# 7. Audio transcription
# 8. Video analysis (save raw text .txt only)
# 9. Generate report (redact names; English-native outputs English only, otherwise Chinese + English copy)
```

## Configuration Details

### DashScope API Key

Used to access Aliyun Qwen (Tongyi Qianwen) AI models for audio transcription and video analysis.

**How to get it**:

1.  Visit the [Aliyun DashScope Console](https://dashscope.console.aliyun.com/)
2.  Log in to your Aliyun account
3.  Activate the DashScope service
4.  Create an API Key and copy it to the `.env` file

**Models Used**:

-   Audio Transcription: `paraformer-8k-v2` (supports Chinese and English)
-   Video Analysis: `qwen3-vl-plus` (supports video understanding)

### OSS Storage Configuration

Used for storing and accessing audio and video files.

**Configuration Items**:

-   `OSS_ACCESS_KEY_ID`: Aliyun AccessKey ID
-   `OSS_ACCESS_KEY_SECRET`: Aliyun AccessKey Secret
-   `OSS_REGION`: OSS region, e.g., `cn-hangzhou`, `cn-beijing`
-   `OSS_BUCKET_NAME`: Name of the created Bucket
-   `OSS_ENDPOINT`: (Optional) Custom access domain, leave blank for default

**How to get AccessKey**:

1.  Visit the [Aliyun RAM Console](https://ram.console.aliyun.com/users)
2.  Create a RAM user or use the main account
3.  Add the `AliyunOSSFullAccess` permission to the user
4.  Create an AccessKey and store it securely

**Bucket Settings**:

-   Read/Write Permissions: Recommended to set to `Public Read` or use signed URLs
-   Cross-Origin Configuration: Configure CORS rules if access from a browser is needed

## Important Notes

### File Handling Limits

1.  **OSS Upload**:
    -   Simple upload supports files up to 5GB
    -   For very large files, multipart upload is recommended (not yet supported by the script)
2.  **Video Formats**:
    -   Input support: M3U8, TS, MP4, AVI, MKV, MOV, etc.
    -   Output format: MP4 (H.264 encoding)
    -   Audio format: MP3 (most universal)
3.  **Video Splitting**:
    -   Recommended segment duration: 10-20 minutes (600-1200 seconds)
    -   Qwen video analysis has duration limits for a single video

### API Usage Limits

1.  **DashScope Rate Limiting**:
    -   Audio Transcription: Batch transcription handles multiple files automatically
    -   Video Analysis: The script includes delays to avoid rate limiting
    -   Recommendation: Process large batches in smaller chunks
2.  **Model Capabilities**:
    -   Video Frame Rate (fps): Recommended 1.0-5.0, default 2.0
    -   Audio Formats: Supports MP3, WAV, AAC, etc.
    -   Video Quality: Affects the accuracy of PPT text recognition

### Cost Explanation

Using this system will incur the following costs:

1.  **Aliyun OSS**:
    -   Storage fees: Billed by storage amount
    -   Traffic fees: Outbound public network traffic (uploads are free)
    -   Request fees: Number of API calls
2.  **Aliyun DashScope**:
    -   Audio Transcription: Billed by audio duration
    -   Video Analysis: Billed by video duration and sampling frame count
    -   See latest pricing: [DashScope Pricing](https://dashscope.console.aliyun.com/billing)

**Cost Optimization Suggestions**:

-   Delete unnecessary files from OSS promptly
-   Lower the video fps to reduce analysis costs
-   Use lower quality audio transcoding (e.g., medium) to save storage

### Security

⚠️ **Important Security Tips**:

1.  **Key Management**:
    -   ✅ Add `.env` to `.gitignore`
    -   ✅ Do not hardcode keys in the code
    -   ✅ Rotate AccessKeys periodically
    -   ✅ Use RAM user keys instead of main account keys
2.  **OSS Permissions**:
    -   ✅ Principle of least privilege: Grant only necessary OSS permissions
    -   ✅ Set up hotlink protection for your Bucket
    -   ✅ Enable access logging to monitor for abnormal access
3.  **Network Security**:
    -   ✅ Ensure HTTPS connections
    -   ✅ Use a stable network environment (especially for large file uploads)

## Troubleshooting

### Environment Configuration Issues

**Problem**: `ValueError: DASHSCOPE_API_KEY not configured`

**Solution**:

1.  Check if there is a `.env` file in the project root
2.  Confirm that `DASHSCOPE_API_KEY=your_key` is set in `.env`
3.  Ensure the API Key format is correct with no extra spaces

---

**Problem**: `❌ Error: FFmpeg not found`

**Solution**:

```bash
# macOS
brew install ffmpeg

# Ubuntu
sudo apt install ffmpeg

# Verify installation
ffmpeg -version
```

### OSS-Related Issues

**Problem**: `❌ File upload failed: AccessDenied`

**Solution**:

1.  Check if the OSS configuration in `.env` is correct
2.  Confirm the AccessKey has OSS write permissions
3.  Check if the Bucket name and Region match
4.  Verify Bucket permission settings (write access is required)

---

**Problem**: URL in the CSV file is not accessible

**Solution**:

1.  Check the Bucket's read permissions (set to Public Read or use signed URLs)
2.  Ensure firewalls/security groups allow access
3.  Verify the URL format: `https://{bucket}.oss-{region}.aliyuncs.com/{key}`

### AI Analysis Issues

**Problem**: `❌ Audio transcription failed: InvalidParameter`

**Solution**:

1.  Ensure the audio URL is publicly accessible (test by opening it in a browser)
2.  Check if the audio format is supported (MP3, WAV, AAC, etc.)
3.  Verify the audio file is not corrupted
4.  Check if the file size exceeds the limit

---

**Problem**: `❌ Video analysis failed: NetworkError` or `Connection broken`

**Solution**:

1.  Check network connection stability
2.  The script has a built-in retry mechanism (up to 3 times)
3.  Lower the video fps parameter (e.g., from 5.0 to 2.0)
4.  Check if the video URL is valid and accessible
5.  Confirm the video duration is within the model's supported range

---

**Problem**: Video analysis results are of low quality

**Optimization Suggestions**:

1.  Increase the fps parameter (more sampled frames)
2.  Use a higher-resolution video source
3.  Ensure the PPT text in the video is clear and readable
4.  Split long videos before analysis

### File Processing Issues

**Problem**: M3U8 download fails or is incomplete

**Solution**:

1.  Check if the M3U8 URL is valid
2.  Increase the number of concurrent threads: `-w 16`
3.  Check network connection and firewalls
4.  Some videos may require specific request headers

---

**Problem**: Converted video file is too large or too small

**Solution**:

1.  Use `--keep-quality` to maintain original quality
2.  Or use `-s 500` to specify a target size (in MB)
3.  The script automatically adjusts bitrate and resolution

### Performance Optimization

1.  **Speed up downloads**:
    -   Increase concurrency: `-w 16` or `-w 32`
    -   Ensure sufficient network bandwidth
2.  **Reduce processing time**:
    -   Lower audio quality: `-q medium` or `-q standard`
    -   Lower video fps: `--fps 1.0`
3.  **Save storage space**:
    -   Use a smaller target file size: `-s 300`
    -   Clean up intermediate files (in the downloads/ directory) promptly

## Technology Stack

### Core Dependencies

-   **Python 3.8+**: Main programming language
-   **FFmpeg**: Audio/video encoding, decoding, and processing
-   **Aliyun DashScope SDK** (`dashscope`): AI model invocation
    -   Paraformer-8k-v2: Audio transcription
    -   Qwen3-VL-Plus: Video understanding
-   **Aliyun OSS SDK v2** (`oss2`): Object storage
-   **Requests**: HTTP network requests
-   **python-dotenv**: Environment variable management

### Tool Features

-   **Concurrent Download**: Multi-threaded downloads using ThreadPoolExecutor
-   **Intelligent Transcoding**: Automatic calculation of optimal bitrate and resolution
-   **Progress Monitoring**: Real-time display of processing progress and estimated time
-   **Error Retry**: Automatic retry mechanism for network exceptions
-   **Stream Processing**: Streaming output for AI analysis results

## Project Structure

```
video-download/
├── agents/
│   ├── __init__.py
│   ├── ... (Core Agent components)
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