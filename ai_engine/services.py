from pathlib import Path
import cv2
import numpy as np

from .models import AnalysisResult


def _estimate_image_quality(file_path: Path) -> tuple[float, str, float, str]:
    """
    Rule-based + OpenCV heuristic image analysis.
    Returns (quality_score_0_100, visual_category, confidence_0_1, explanation).
    """
    img = cv2.imread(str(file_path))
    if img is None:
        return (
            0.0,
            'unreadable_media',
            0.90,
            'Estimate: Image could not be decoded by OpenCV, indicating possible corruption or unsupported encoding.',
        )

    height, width = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean_brightness = float(np.mean(gray))

    # Resolution score (0-45)
    megapixels = (width * height) / 1_000_000.0
    res_score = min(45.0, megapixels * 15.0)
    # Sharpness score (0-35)
    sharp_score = min(35.0, (laplacian_var / 300.0) * 35.0)
    # Exposure balance score (0-20)
    exposure_penalty = abs(mean_brightness - 128.0) / 128.0
    exp_score = max(0.0, 20.0 * (1.0 - exposure_penalty))

    quality_score = round(min(100.0, res_score + sharp_score + exp_score), 1)

    aspect = width / max(1, height)
    if height > width * 1.15:
        category = 'portrait_or_vertical'
    elif width >= 1600 and aspect >= 1.35:
        category = 'landscape_or_wide_photo'
    elif laplacian_var > 450 and megapixels < 3.0:
        category = 'document_or_screenshot'
    else:
        category = 'general_photo'

    confidence = round(min(0.92, 0.55 + min(0.37, megapixels * 0.08)), 2)
    explanation = (
        f"Estimated from {width}x{height} resolution, sharpness variance ({laplacian_var:.1f}), "
        f"and mean brightness ({mean_brightness:.1f}). This is an analytical estimate, not a guaranteed recovery score."
    )
    return quality_score, category, confidence, explanation


def analyze_media_ai(media_file) -> AnalysisResult:
    """Perform rule-based/OpenCV analysis on a ScannedMediaFile."""
    file_path = Path(media_file.stored_file.path)
    integrity_status = getattr(getattr(media_file, 'integrity', None), 'status', 'valid')

    if media_file.media_type == 'image':
        q_score, category, conf, expl = _estimate_image_quality(file_path)
    elif media_file.media_type == 'video':
        if integrity_status == 'valid':
            q_score, category, conf, expl = (
                78.0,
                'video_stream',
                0.80,
                'Estimate: Video container and stream opened cleanly. Quality depends on bitrate and resolution metadata.',
            )
        elif integrity_status == 'partially_readable':
            q_score, category, conf, expl = (
                40.0,
                'partial_video_stream',
                0.65,
                'Estimate: Video header was detected, but stream frames may be incomplete or truncated.',
            )
        else:
            q_score, category, conf, expl = (
                0.0,
                'unreadable_media',
                0.85,
                'Estimate: Video stream could not be decoded. Header or moov atom may be missing or damaged.',
            )
    else:
        q_score, category, conf, expl = (
            0.0,
            'unsupported_format',
            0.75,
            'Estimate: File format is not among supported image or video formats.',
        )

    result, _ = AnalysisResult.objects.update_or_create(
        media_file=media_file,
        defaults={
            'quality_score': q_score,
            'visual_category': category,
            'confidence_score': conf,
            'confidence_explanation': expl,
            'is_experimental': True,
        },
    )
    return result


def evaluate_recovery_feasibility(
    storage_source: str,
    android_version: str,
    has_backup: bool,
    is_accessible: bool,
    is_sdcard: bool,
    is_damaged: bool,
) -> tuple[str, str]:
    """
    Determine realistic recovery feasibility category and explanation.
    Never invents unvalidated recovery percentages.
    """
    if is_accessible and not is_damaged:
        return (
            'accessible_file',
            'The file is currently accessible and readable. You can safely export a copy without modifying the source.',
        )

    if has_backup:
        return (
            'backup_available',
            'A backup archive or copy is indicated. Extraction from an existing backup is feasible if the archive is intact and unencrypted (or you hold the decryption key).',
        )

    if is_damaged and (is_accessible or is_sdcard or storage_source in ('local_disk', 'backup_archive')):
        return (
            'damaged_partial',
            'The file is accessible but damaged or truncated. Partial frame viewing or metadata inspection may be possible, though full restoration is not guaranteed.',
        )

    # Modern Android internal storage checks
    try:
        major_ver = int(android_version.strip().split('.')[0]) if android_version.strip() else 0
    except ValueError:
        major_ver = 0

    if storage_source == 'android_internal' and not is_accessible and not has_backup:
        if major_ver >= 10 or major_ver == 0:
            return (
                'unlikely_unsupported',
                'Permanently deleted files on modern Android internal storage (file-based encryption, TRIM, and scoped storage) generally cannot be recovered by software without an existing backup.',
            )

    if is_sdcard and not is_accessible:
        return (
            'not_confirmed',
            'SD card recovery depends on whether the sectors were overwritten. Stop writing to the card immediately; DeepRecover AI can inspect accessible files or backups, while raw sector carving requires dedicated forensic tools.',
        )

    return (
        'not_confirmed',
        'Recovery cannot be confirmed from the provided details. Check for cloud backups, local archives, or authorized media folders.',
    )
