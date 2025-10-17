from cog import BasePredictor, Input, Path
import os
import subprocess
import tempfile
import urllib.request
import json
from typing import Optional

class Predictor(BasePredictor):
    def predict(
        self,
        video_clips: str = Input(
            description="JSON array of video clip objects. Each object should have: 'url' (video URL), optional 'start_time' (HH:MM:SS/MM:SS/seconds), optional 'end_time', optional 'duration'. Example: [{'url': 'https://example.com/video1.mp4', 'start_time': '00:00:05', 'end_time': '00:00:30'}, {'url': 'https://example.com/video2.mp4', 'duration': '00:00:10'}]"
        ),
        output_format: str = Input(
            description="Output video format",
            choices=["mp4", "mov", "avi", "mkv", "webm"],
            default="mp4"
        ),
        quality: str = Input(
            description="Video quality preset",
            choices=["ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"],
            default="medium"
        ),
        volume: float = Input(
            description="Audio volume multiplier (0.0 to 5.0)",
            default=1.0,
            ge=0.0,
            le=5.0
        ),
        remove_audio: bool = Input(
            description="Remove audio track from output video",
            default=False
        )
    ) -> Path:
        """
        Download multiple videos, trim each one, and concatenate them into a single output video
        """

        # Parse video clips JSON
        try:
            # Handle both string and already-parsed list inputs
            if isinstance(video_clips, str):
                clips = json.loads(video_clips)
            elif isinstance(video_clips, list):
                clips = video_clips
            else:
                raise ValueError("video_clips must be a JSON array or JSON string")

            if not isinstance(clips, list) or len(clips) == 0:
                raise ValueError("video_clips must be a non-empty JSON array")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format for video_clips: {str(e)}")

        # Validate each clip has required fields
        for i, clip in enumerate(clips):
            if not isinstance(clip, dict):
                raise ValueError(f"Clip {i} must be a JSON object")
            if 'url' not in clip:
                raise ValueError(f"Clip {i} is missing required 'url' field")

        # Temporary files to track for cleanup
        temp_files = []
        trimmed_files = []

        try:
            # Step 1: Download and trim each video
            for i, clip in enumerate(clips):
                video_url = clip['url']
                start_time = clip.get('start_time', '00:00:00')
                end_time = clip.get('end_time')
                duration = clip.get('duration')

                # Download video
                print(f"Downloading video {i+1}/{len(clips)}: {video_url}")
                downloaded_file = self._download_video(video_url, i)
                temp_files.append(downloaded_file)

                # Trim video
                print(f"Trimming video {i+1}/{len(clips)}")
                trimmed_file = self._trim_video(
                    downloaded_file,
                    start_time,
                    end_time,
                    duration,
                    quality,
                    volume,
                    remove_audio,
                    i
                )
                trimmed_files.append(trimmed_file)
                temp_files.append(trimmed_file)

            # Step 2: Concatenate all trimmed videos
            print(f"Concatenating {len(trimmed_files)} videos")
            output_path = self._concatenate_videos(trimmed_files, output_format, quality, volume, remove_audio)

            return Path(output_path)

        except Exception as e:
            # Clean up all temporary files
            for temp_file in temp_files:
                if os.path.exists(temp_file):
                    try:
                        os.unlink(temp_file)
                    except:
                        pass
            raise e
        finally:
            # Clean up temporary files after successful processing
            for temp_file in temp_files:
                if os.path.exists(temp_file):
                    try:
                        os.unlink(temp_file)
                    except:
                        pass

    def _download_video(self, url: str, index: int) -> str:
        """Download video from URL to temporary file"""
        # Determine file extension from URL
        ext = '.mp4'  # default
        url_path = url.split('?')[0]  # Remove query params
        if '.' in url_path:
            potential_ext = url_path.split('.')[-1].lower()
            if potential_ext in ['mp4', 'mov', 'avi', 'mkv', 'webm', 'flv', 'wmv']:
                ext = f'.{potential_ext}'

        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp_file:
            temp_path = tmp_file.name

        # Download video
        try:
            urllib.request.urlretrieve(url, temp_path)
            return temp_path
        except Exception as e:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            raise RuntimeError(f"Failed to download video from {url}: {str(e)}")

    def _trim_video(
        self,
        input_path: str,
        start_time: str,
        end_time: Optional[str],
        duration: Optional[str],
        quality: str,
        volume: float,
        remove_audio: bool,
        index: int
    ) -> str:
        """Trim a single video file"""
        # Create temporary output file
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp_file:
            output_path = tmp_file.name

        try:
            # Build ffmpeg command
            cmd = ['ffmpeg', '-i', input_path, '-y']

            # Add start time
            if start_time and start_time != "00:00:00":
                cmd.extend(['-ss', start_time])

            # Add duration or end time
            if end_time:
                cmd.extend(['-to', end_time])
            elif duration:
                cmd.extend(['-t', duration])

            # Video codec settings
            cmd.extend(['-c:v', 'libx264', '-preset', quality])

            # Audio codec settings
            if remove_audio:
                cmd.extend(['-an'])
            else:
                if volume != 1.0:
                    cmd.extend(['-af', f'volume={volume}', '-c:a', 'aac', '-b:a', '128k'])
                else:
                    cmd.extend(['-c:a', 'aac', '-b:a', '128k'])

            # Output file
            cmd.append(output_path)

            # Run ffmpeg command
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode != 0:
                raise RuntimeError(f"FFmpeg trim error for video {index}: {result.stderr}")

            return output_path

        except Exception as e:
            if os.path.exists(output_path):
                os.unlink(output_path)
            raise e

    def _concatenate_videos(
        self,
        video_files: list,
        output_format: str,
        quality: str,
        volume: float,
        remove_audio: bool
    ) -> str:
        """Concatenate multiple video files into one"""
        # Create concat file list
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as concat_file:
            concat_path = concat_file.name
            for video_file in video_files:
                # Escape single quotes and wrap path in single quotes for ffmpeg
                escaped_path = video_file.replace("'", "'\\''")
                concat_file.write(f"file '{escaped_path}'\n")

        # Create final output file
        with tempfile.NamedTemporaryFile(suffix=f'.{output_format}', delete=False) as tmp_file:
            output_path = tmp_file.name

        try:
            # Build ffmpeg concat command
            cmd = [
                'ffmpeg',
                '-f', 'concat',
                '-safe', '0',
                '-i', concat_path,
                '-y'
            ]

            # Re-encode to ensure consistency
            cmd.extend(['-c:v', 'libx264', '-preset', quality])

            # Audio settings
            if remove_audio:
                cmd.extend(['-an'])
            else:
                if volume != 1.0:
                    cmd.extend(['-af', f'volume={volume}', '-c:a', 'aac', '-b:a', '128k'])
                else:
                    cmd.extend(['-c:a', 'aac', '-b:a', '128k'])

            cmd.append(output_path)

            # Run ffmpeg command
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode != 0:
                raise RuntimeError(f"FFmpeg concatenation error: {result.stderr}")

            return output_path

        except Exception as e:
            if os.path.exists(output_path):
                os.unlink(output_path)
            raise e
        finally:
            # Clean up concat file
            if os.path.exists(concat_path):
                os.unlink(concat_path)
