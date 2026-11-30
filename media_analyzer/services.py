import json
import logging
import shutil
import subprocess
from datetime import datetime, timezone as dt_timezone
from pathlib import Path

import cv2
from PIL import ExifTags, Image, UnidentifiedImageError

from .models import FileIntegrityResult, MediaMetadata

logger = logging.getLogger(__name__)


def _sanitize_exif_value(value):
    if isinstance(value, bytes):
        return value.decode('utf-8', errors='replace')[:120]
    if isinstance(value, (int, float, str, bool)) or value is None:
        return value
    if isinstance(value, (list, tuple)):
        return [_sanitize_exif_value(v) for v in value[:20]]
    return str(value)[:120]


def _resolution_label(width: int | None, height: int | None) -> str:
    if not width or not height:
        return ''
    max_dim = max(width, height)
    if max_dim >= 3840:
        return '4K UHD'
    if max_dim >= 1920:
        return '1080p Full HD'
    if max_dim >= 1280:
        return '720p HD'
    return f'{width}x{height}'


def check_image_integrity_and_metadata(file_path: Path) -> tuple[dict, dict]:
    """
    Verify image readability with Pillow without altering the original file.
    Returns (integrity_dict, metadata_dict).
    """
    integrity = {
        'status': 'corrupted',
        'can_open_image': False,
        'ffmpeg_checked': False,
        'ffmpeg_readable': False,
        'details': '',
    }
    meta = {
        'width': None,
        'height': None,
        'exif_data': {},
    }

    try:
        with Image.open(file_path) as img:
            img.verify()
        with Image.open(file_path) as img:
            img.load()
            width, height = img.size
            meta['width'] = width
            meta['height'] = height
            meta['resolution_label'] = _resolution_label(width, height)

            raw_exif = img.getexif()
            if raw_exif:
                exif_dict = {}
                for tag_id, val in raw_exif.items():
                    tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                    # Avoid storing GPS coordinates unnecessarily for privacy
                    if 'GPS' in str(tag_name).upper():
                        continue
                    exif_dict[str(tag_name)] = _sanitize_exif_value(val)
                meta['exif_data'] = exif_dict

        integrity['status'] = 'valid'
        integrity['can_open_image'] = True
        integrity['details'] = f'Image opened and decoded cleanly ({meta["width"]}x{meta["height"]}).'
    except UnidentifiedImageError:
        integrity['status'] = 'unsupported'
        integrity['details'] = 'File header is not a recognized or supported image format.'
    except OSError as exc:
        # Some truncated JPEGs can still be partially opened
        integrity['status'] = 'partially_readable' if meta.get('width') else 'corrupted'
        integrity['details'] = f'Image decoding error (file may be truncated or damaged): {exc}'
    except Exception as exc:
        logger.warning('Unexpected image analysis error: %s', exc)
        integrity['status'] = 'corrupted'
        integrity['details'] = f'Unexpected image verification failure: {exc}'

    return integrity, meta


def check_video_integrity_and_metadata(file_path: Path) -> tuple[dict, dict]:
    """
    Inspect video streams using ffprobe/ffmpeg (if installed) and OpenCV fallback.
    """
    integrity = {
        'status': 'corrupted',
        'can_open_image': False,
        'ffmpeg_checked': False,
        'ffmpeg_readable': False,
        'details': '',
    }
    meta = {
        'width': None,
        'height': None,
        'duration_seconds': None,
        'video_codec': '',
        'audio_codec': '',
        'resolution_label': '',
    }

    ffprobe_bin = shutil.which('ffprobe')
    if ffprobe_bin:
        integrity['ffmpeg_checked'] = True
        try:
            proc = subprocess.run(
                [
                    ffprobe_bin,
                    '-v', 'error',
                    '-show_format',
                    '-show_streams',
                    '-of', 'json',
                    str(file_path),
                ],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout:
                data = json.loads(proc.stdout)
                streams = data.get('streams', [])
                fmt = data.get('format', {})
                for stream in streams:
                    if stream.get('codec_type') == 'video' and not meta['video_codec']:
                        meta['video_codec'] = stream.get('codec_name', '')
                        meta['width'] = stream.get('width')
                        meta['height'] = stream.get('height')
                    elif stream.get('codec_type') == 'audio' and not meta['audio_codec']:
                        meta['audio_codec'] = stream.get('codec_name', '')
                duration = fmt.get('duration')
                if duration is not None:
                    meta['duration_seconds'] = round(float(duration), 2)
                meta['resolution_label'] = _resolution_label(meta['width'], meta['height'])

                if meta['width'] and meta['height']:
                    integrity['ffmpeg_readable'] = True
                    integrity['status'] = 'valid'
                    integrity['details'] = 'Video container and stream metadata verified via FFprobe.'
                else:
                    integrity['status'] = 'partially_readable'
                    integrity['details'] = 'Container parsed by FFprobe, but no valid video stream dimensions found.'
                return integrity, meta
            else:
                integrity['details'] = f'FFprobe could not read video: {(proc.stderr or "").strip()[:200]}'
        except Exception as exc:
            integrity['details'] = f'FFprobe inspection error: {exc}'

    # OpenCV fallback (works even if FFmpeg CLI is not on PATH)
    cap = cv2.VideoCapture(str(file_path))
    try:
        if cap.isOpened():
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
            fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
            frame_count = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            ok_frame, _ = cap.read()

            meta['width'] = width or None
            meta['height'] = height or None
            meta['resolution_label'] = _resolution_label(meta['width'], meta['height'])
            if fps > 0 and frame_count > 0:
                meta['duration_seconds'] = round(frame_count / fps, 2)

            if ok_frame and width > 0 and height > 0:
                integrity['status'] = 'valid'
                integrity['details'] = 'Video stream opened and first frame decoded via OpenCV.'
            elif width > 0 and height > 0:
                integrity['status'] = 'partially_readable'
                integrity['details'] = 'Video header detected, but frame decoding failed (possibly truncated).'
            else:
                integrity['status'] = 'corrupted'
                integrity['details'] = 'Video file could not be decoded.'
        else:
            integrity['status'] = 'corrupted'
            integrity['details'] = integrity['details'] or 'Unable to open video container.'
    finally:
        cap.release()

    return integrity, meta


def analyze_media_file(media_file) -> tuple[FileIntegrityResult, MediaMetadata]:
    """Run integrity & metadata extraction for a ScannedMediaFile without altering it."""
    file_path = Path(media_file.stored_file.path)
    stat = file_path.stat()
    file_created = datetime.fromtimestamp(stat.st_ctime, tz=dt_timezone.utc)
    file_modified = datetime.fromtimestamp(stat.st_mtime, tz=dt_timezone.utc)

    if media_file.media_type == 'image':
        integrity_data, meta_data = check_image_integrity_and_metadata(file_path)
    elif media_file.media_type == 'video':
        integrity_data, meta_data = check_video_integrity_and_metadata(file_path)
    else:
        integrity_data = {
            'status': 'unsupported',
            'can_open_image': False,
            'ffmpeg_checked': False,
            'ffmpeg_readable': False,
            'details': 'Unsupported or unrecognized media format.',
        }
        meta_data = {}

    integrity_obj, _ = FileIntegrityResult.objects.update_or_create(
        media_file=media_file,
        defaults=integrity_data,
    )
    meta_obj, _ = MediaMetadata.objects.update_or_create(
        media_file=media_file,
        defaults={
            'width': meta_data.get('width'),
            'height': meta_data.get('height'),
            'duration_seconds': meta_data.get('duration_seconds'),
            'video_codec': meta_data.get('video_codec', ''),
            'audio_codec': meta_data.get('audio_codec', ''),
            'resolution_label': meta_data.get('resolution_label', ''),
            'exif_data': meta_data.get('exif_data', {}),
            'file_created_at': file_created,
            'file_modified_at': file_modified,
        },
    )
    return integrity_obj, meta_obj
