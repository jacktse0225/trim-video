# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Replicate Cog model for downloading multiple videos from URLs, trimming each individually, and combining them into a single output video. It provides a JSON-based API for defining multiple video clips with flexible timing controls, quality presets, and audio manipulation capabilities.

## Core Architecture

**Single-File Model**: The entire prediction logic is contained in `predict.py:Predictor` class, which follows the Cog framework pattern:
- Inherits from `BasePredictor`
- Single `predict()` method that defines all input parameters and returns a `Path` to the output video
- Uses FFmpeg subprocess calls for video processing
- Comprehensive temporary file management with cleanup on errors

**Multi-Video Processing Pipeline** (`predict.py:59-91`):
1. Parse JSON array of video clip definitions
2. For each clip:
   - Download video from URL (`_download_video()`)
   - Trim according to individual timing parameters (`_trim_video()`)
3. Concatenate all trimmed videos (`_concatenate_videos()`)
4. Return single output video

**Input Structure**:
- Primary input is `video_clips`: a JSON string containing an array of clip objects
- Each clip object has:
  - `url` (required): Video source URL
  - `start_time` (optional): Where to begin trimming
  - `end_time` (optional): Where to stop
  - `duration` (optional): How long from start_time
- Global parameters apply to all clips: `output_format`, `quality`, `volume`, `remove_audio`

**Time Format Flexibility**: Accepts HH:MM:SS, MM:SS, or raw seconds for all timing parameters. FFmpeg handles the parsing.

## Development Commands

### Local Testing with Single Clip
```bash
cog predict -i video_clips='[{"url": "https://example.com/video.mp4", "start_time": "00:00:05", "end_time": "00:01:00"}]'
```

### Local Testing with Multiple Clips
```bash
cog predict -i video_clips='[{"url": "https://example.com/video1.mp4", "duration": "00:00:30"}, {"url": "https://example.com/video2.mp4", "start_time": "00:00:10", "end_time": "00:00:40"}]' -i quality="fast"
```

### Build the Model
```bash
cog build
```

### Deploy to Replicate
```bash
cog push r8.im/<username>/<model-name>
```

## Key Implementation Details

### Video Download (`predict.py:111-132`)
- Uses `urllib.request.urlretrieve()` for HTTP/HTTPS downloads
- Auto-detects file extension from URL
- Creates temporary files with appropriate extensions
- Handles download errors with cleanup

### Individual Trim (`predict.py:134-190`)
- Builds FFmpeg command per clip with optional start/end/duration
- Applies volume adjustment with `-af volume=X` filter when needed
- Handles audio removal with `-an` flag
- H.264 encoding with configurable quality preset
- Returns path to trimmed temporary file

### Video Concatenation (`predict.py:192-252`)
- Uses FFmpeg concat demuxer (not filter)
- Creates temporary concat list file with escaped paths
- Re-encodes all clips to ensure format consistency
- Applies global volume/audio settings to final output
- Cleans up concat list file after processing

### Error Handling & Cleanup
- All temporary files tracked in lists (`temp_files`, `trimmed_files`)
- Try-except-finally ensures cleanup even on failure (`predict.py:93-109`)
- Detailed error messages include clip index and operation context
- Each helper method manages its own temporary file cleanup on error

## FFmpeg Command Patterns

**Trim Command Structure**:
```
ffmpeg -i <input> [-ss <start>] [-to <end>|-t <duration>] -c:v libx264 -preset <quality> [-af volume=<X>] -c:a aac -b:a 128k <output>
```

**Concat Command Structure**:
```
ffmpeg -f concat -safe 0 -i <concat_list.txt> -c:v libx264 -preset <quality> [-af volume=<X>] -c:a aac -b:a 128k <output>
```

## Critical Implementation Details

**JSON Parsing**: The `video_clips` parameter is a string (not a native JSON object) because Cog inputs must be primitive types. Parse with `json.loads()` at `predict.py:41-46`.

**Temporary File Management**: Every downloaded and trimmed file must be tracked for cleanup. The finally block ensures cleanup happens regardless of success or failure.

**Cog Configuration**: `cog.yaml` specifies:
- Python 3.11 runtime
- FFmpeg system package (critical dependency)
- No GPU required
- Predictor path: `predict.py:Predictor`

**No External Python Dependencies**: Uses only Python stdlib (`urllib.request`, `json`, `tempfile`, `subprocess`, `os`). The `requirements.txt` is empty.

**Volume Filter**: When volume != 1.0, must use `-af volume=X` filter, which requires re-encoding audio (`predict.py:171-174`).

## Adding New Features

When extending functionality:
1. **Per-clip parameters**: Add fields to clip JSON objects, parse in main loop (`predict.py:61-65`)
2. **Global parameters**: Add new `Input()` parameters to `predict()` method signature
3. **Processing modifications**: Update `_trim_video()` or `_concatenate_videos()` FFmpeg commands
4. **Validation**: Add JSON schema validation in parsing section (`predict.py:48-53`)
5. **Documentation**: Update README.md with usage examples and CLAUDE.md with architecture changes

## Testing Approach

Test locally with `cog predict` using various scenarios:
- Single video (basic functionality)
- Multiple videos with different trim parameters
- No trimming (simple concatenation)
- Volume adjustment and audio removal
- Different output formats
- Error cases: invalid URLs, malformed JSON, missing required fields
- Edge cases: very short clips, clips from same source URL

## Performance Considerations

- Download speed depends on source URLs and network
- Each video is trimmed individually (parallel processing not implemented)
- Concatenation requires re-encoding all clips
- Quality preset significantly impacts processing time
- Total processing time = download time + (trim time × clip count) + concat time

## Common Pitfalls

1. **JSON Escaping**: When passing JSON via command line, properly escape quotes
2. **URL Accessibility**: Videos must be publicly accessible without authentication
3. **Format Consistency**: Concat works best when source videos have similar codecs/resolutions (handled by re-encoding)
4. **Timing Parameters**: end_time is absolute, not relative to start_time
5. **Temporary Storage**: Ensure sufficient disk space for all downloaded and intermediate files
