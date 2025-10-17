# Multi-Video Trimmer & Combiner - Replicate Cog Model

A powerful video editing tool built as a Replicate Cog model. Download multiple videos from URLs, trim each one individually, and combine them into a single output video. Perfect for content creators who need to create compilation videos or combine multiple clips without complex editing software.

## Features

- **Multi-Video Processing**: Download and process multiple videos from URLs
- **Individual Trim Controls**: Each video can have its own start time, end time, or duration
- **Automatic Concatenation**: Videos are seamlessly combined into one output
- **Multiple Formats**: Support for MP4, MOV, AVI, MKV, and WebM
- **Quality Control**: Choose encoding speed presets from ultrafast to veryslow
- **Audio Control**: Adjust volume or remove audio completely
- **Simple JSON Interface**: Define all clips in a single JSON array

## Usage

### Basic Examples

#### Combine Two Videos with Trim
```json
{
  "video_clips": "[{\"url\": \"https://example.com/video1.mp4\", \"start_time\": \"00:00:05\", \"end_time\": \"00:00:30\"}, {\"url\": \"https://example.com/video2.mp4\", \"start_time\": \"00:00:10\", \"duration\": \"00:00:20\"}]"
}
```

#### Create Highlight Reel from Three Videos
```json
{
  "video_clips": "[{\"url\": \"https://example.com/clip1.mp4\", \"duration\": \"00:00:15\"}, {\"url\": \"https://example.com/clip2.mp4\", \"start_time\": \"00:00:05\", \"end_time\": \"00:00:25\"}, {\"url\": \"https://example.com/clip3.mp4\", \"start_time\": \"00:01:00\", \"duration\": \"00:00:10\"}]"
}
```

#### Simple Concatenation (No Trimming)
```json
{
  "video_clips": "[{\"url\": \"https://example.com/part1.mp4\"}, {\"url\": \"https://example.com/part2.mp4\"}, {\"url\": \"https://example.com/part3.mp4\"}]"
}
```

#### Combine with Audio Boost
```json
{
  "video_clips": "[{\"url\": \"https://example.com/quiet1.mp4\"}, {\"url\": \"https://example.com/quiet2.mp4\"}]",
  "volume": 2.0
}
```

#### Silent Compilation
```json
{
  "video_clips": "[{\"url\": \"https://example.com/video1.mp4\", \"end_time\": \"00:00:30\"}, {\"url\": \"https://example.com/video2.mp4\", \"end_time\": \"00:00:45\"}]",
  "remove_audio": true
}
```

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `video_clips` | string (JSON) | *required* | JSON array of video clip objects. Each object must have `url` and optional `start_time`, `end_time`, `duration` |
| `output_format` | string | `"mp4"` | Output format: mp4, mov, avi, mkv, webm |
| `quality` | string | `"medium"` | Encoding preset: ultrafast, superfast, veryfast, faster, fast, medium, slow, slower, veryslow |
| `volume` | float | `1.0` | Audio volume multiplier (0.0 to 5.0) |
| `remove_audio` | boolean | `false` | Remove audio track completely |

## Video Clips JSON Format

Each clip in the `video_clips` array is an object with the following fields:

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `url` | Yes | string | URL to the video file (must be publicly accessible) |
| `start_time` | No | string | Start time for trimming (HH:MM:SS, MM:SS, or seconds). Default: start of video |
| `end_time` | No | string | End time for trimming (HH:MM:SS, MM:SS, or seconds) |
| `duration` | No | string | Duration from start_time (HH:MM:SS, MM:SS, or seconds). Ignored if end_time is specified |

**Note**: If no timing parameters are specified for a clip, the entire video is used.

## Time Format Examples

The model accepts flexible time formats for all timing parameters:

- **HH:MM:SS**: `"01:23:45"` (1 hour, 23 minutes, 45 seconds)
- **MM:SS**: `"05:30"` (5 minutes, 30 seconds)
- **Seconds**: `"90"` (90 seconds)

## Common Use Cases

### Create Compilation Video
```json
{
  "video_clips": "[{\"url\": \"https://example.com/moment1.mp4\", \"start_time\": \"00:00:10\", \"duration\": \"00:00:15\"}, {\"url\": \"https://example.com/moment2.mp4\", \"start_time\": \"00:00:05\", \"duration\": \"00:00:12\"}, {\"url\": \"https://example.com/moment3.mp4\", \"start_time\": \"00:01:30\", \"duration\": \"00:00:20\"}]",
  "quality": "slow"
}
```

### Join Multiple Parts with Intro/Outro Trim
```json
{
  "video_clips": "[{\"url\": \"https://example.com/part1.mp4\", \"start_time\": \"00:00:03\"}, {\"url\": \"https://example.com/part2.mp4\"}, {\"url\": \"https://example.com/part3.mp4\", \"end_time\": \"00:10:00\"}]"
}
```

### Extract Best Moments from Stream
```json
{
  "video_clips": "[{\"url\": \"https://example.com/stream.mp4\", \"start_time\": \"00:15:30\", \"duration\": \"00:02:00\"}, {\"url\": \"https://example.com/stream.mp4\", \"start_time\": \"01:45:20\", \"duration\": \"00:01:30\"}, {\"url\": \"https://example.com/stream.mp4\", \"start_time\": \"02:30:00\", \"duration\": \"00:03:00\"}]",
  "output_format": "mp4"
}
```

## Technical Details

- **Video Codec**: H.264 (libx264) for broad compatibility
- **Audio Codec**: AAC at 128k bitrate (when audio included)
- **Processing Pipeline**:
  1. Downloads each video from URL
  2. Trims each video according to specified parameters
  3. Concatenates all trimmed videos using FFmpeg concat demuxer
  4. Re-encodes final output for consistency
- **Temporary Files**: Automatically cleaned up after processing
- **Error Handling**: Detailed error messages for download failures, invalid URLs, or FFmpeg errors

## Quality Presets

| Preset | Speed | File Size | Use Case |
|--------|-------|-----------|----------|
| `ultrafast` | Fastest | Largest | Quick previews |
| `superfast` | Very Fast | Large | Draft exports |
| `veryfast` | Fast | Medium-Large | Standard workflow |
| `faster` | Fast | Medium | Balanced processing |
| `fast` | Moderate | Medium | Good quality/speed |
| `medium` | Moderate | Balanced | **Default - recommended** |
| `slow` | Slow | Small | High quality exports |
| `slower` | Very Slow | Smaller | Premium quality |
| `veryslow` | Slowest | Smallest | Maximum quality |

## Error Handling

The model validates inputs and provides clear error messages:

- JSON format validation for video_clips parameter
- Each clip must have a valid URL
- Invalid time formats are rejected
- Download failures are reported with specific URLs
- FFmpeg errors are captured and reported
- All temporary files are automatically cleaned up, even on errors

## Supported Video Sources

Videos must be accessible via direct HTTP/HTTPS URLs. Supported sources include:

- Direct video file links
- Cloud storage URLs (Google Drive public links, Dropbox, etc.)
- CDN-hosted videos
- Any publicly accessible video URL

**Note**: Videos behind authentication or requiring special headers may not work. Ensure URLs are publicly accessible.

## Deployment

This model is designed to run on Replicate. To deploy:

1. Ensure you have the Cog CLI installed
2. Test locally: `cog predict -i video_clips='[{"url": "https://example.com/video.mp4"}]'`
3. Deploy: `cog push r8.im/<username>/<model-name>`

## Requirements

- FFmpeg (included in Cog environment)
- Python 3.11+
- Cog framework
- Internet connection for downloading videos

## Performance Notes

- Processing time depends on:
  - Number of videos
  - Total duration after trimming
  - Selected quality preset
  - Download speeds for source videos
- Larger files and slower presets will take longer to process
- All videos are re-encoded during concatenation to ensure compatibility

## License

Apache 2.0
