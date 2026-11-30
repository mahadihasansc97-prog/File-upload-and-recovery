import hashlib
import io
import logging
import os
import shutil
import uuid
import zipfile
from pathlib import Path

import cv2
import imagehash
from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone
from PIL import Image

from ai_engine.services import analyze_media_ai
from duplicate_detector.services import rebuild_duplicate_groups_for_user
from media_analyzer.services import analyze_media_file
from .models import ScanSession, ScannedMediaFile

logger = logging.getLogger(__name__)

RESTRICTED_PATH_PREFIXES = (
    'c:\\windows',
    'c:\\program files',
    'c:\\program files (x86)',
    'c:\\programdata',
    '/system',
    '/data',
    '/proc',
    '/sys',
    '/etc',
)


def is_restricted_system_path(target_path: Path) -> bool:
    """Block scanning restricted OS/system directories."""
    resolved = str(target_path.resolve()).lower()
    return any(resolved.startswith(prefix) for prefix in RESTRICTED_PATH_PREFIXES)


def detect_magic_format(header: bytes) -> tuple[str, str]:
    """
    Detect actual file format and media type from magic bytes rather than extension alone.
    Returns (media_type, format_name).
    """
    if header.startswith(b'\xff\xd8\xff'):
        return 'image', 'JPEG'
    if header.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image', 'PNG'
    if header.startswith((b'GIF87a', b'GIF89a')):
        return 'image', 'GIF'
    if header.startswith(b'BM'):
        return 'image', 'BMP'
    if header.startswith((b'II*\x00', b'MM\x00*')):
        return 'image', 'TIFF'
    if len(header) >= 12 and header[:4] == b'RIFF' and header[8:12] == b'WEBP':
        return 'image', 'WEBP'
    if len(header) >= 12 and header[:4] == b'RIFF' and header[8:12] == b'AVI ':
        return 'video', 'AVI'
    if header.startswith(b'\x1a\x45\xdf\xa3'):
        return 'video', 'MKV'
    if len(header) >= 12 and header[4:8] == b'ftyp':
        brand = header[8:12]
        if brand.startswith(b'qt'):
            return 'video', 'MOV'
        if brand.startswith(b'3gp'):
            return 'video', '3GP'
        return 'video', 'MP4'
    return 'unknown', 'UNKNOWN'


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def compute_perceptual_hash(file_path: Path) -> str:
    try:
        with Image.open(file_path) as img:
            return str(imagehash.phash(img))
    except Exception:
        return ''


def generate_thumbnail(file_path: Path, media_type: str) -> ContentFile | None:
    """Create a small JPEG thumbnail without modifying the original media."""
    try:
        if media_type == 'image':
            with Image.open(file_path) as img:
                img = img.convert('RGB')
                img.thumbnail((360, 360))
                buf = io.BytesIO()
                img.save(buf, format='JPEG', quality=82)
                return ContentFile(buf.getvalue(), name='thumb.jpg')
        elif media_type == 'video':
            cap = cv2.VideoCapture(str(file_path))
            try:
                ok, frame = cap.read()
                if ok and frame is not None:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(rgb)
                    img.thumbnail((360, 360))
                    buf = io.BytesIO()
                    img.save(buf, format='JPEG', quality=80)
                    return ContentFile(buf.getvalue(), name='thumb.jpg')
            finally:
                cap.release()
    except Exception:
        return None
    return None


def _register_file(
    user,
    session: ScanSession,
    original_name: str,
    source_path: str,
    temp_or_src_path: Path,
    is_backup_copy: bool = False,
) -> ScannedMediaFile:
    safe_name = Path(original_name).name[:255]
    ext = Path(safe_name).suffix.lower()[:16]
    file_size = temp_or_src_path.stat().st_size

    with open(temp_or_src_path, 'rb') as f:
        header = f.read(32)

    media_type, detected_fmt = detect_magic_format(header)
    if media_type == 'unknown':
        if ext in settings.ALLOWED_IMAGE_EXTENSIONS:
            media_type = 'image'
        elif ext in settings.ALLOWED_VIDEO_EXTENSIONS:
            media_type = 'video'

    sha256 = compute_sha256(temp_or_src_path)
    phash = ''
    if media_type == 'image' and getattr(user.profile, 'enable_perceptual_hashing', True):
        phash = compute_perceptual_hash(temp_or_src_path)

    media_obj = ScannedMediaFile(
        user=user,
        scan_session=session,
        original_filename=safe_name,
        source_path=source_path[:500],
        media_type=media_type,
        file_extension=ext,
        detected_format=detected_fmt,
        file_size=file_size,
        sha256_hash=sha256,
        perceptual_hash=phash,
        is_accessible=True,
        is_backup_copy=is_backup_copy,
    )

    with open(temp_or_src_path, 'rb') as f:
        media_obj.stored_file.save(safe_name, ContentFile(f.read()), save=False)

    if getattr(user.profile, 'auto_generate_thumbnails', True):
        thumb = generate_thumbnail(temp_or_src_path, media_type)
        if thumb:
            media_obj.thumbnail.save('thumb.jpg', thumb, save=False)

    media_obj.save()

    integrity_obj, _ = analyze_media_file(media_obj)
    analyze_media_ai(media_obj)

    session.processed_files += 1
    if media_type == 'image':
        session.photos_found += 1
    elif media_type == 'video':
        session.videos_found += 1

    if integrity_obj.status == 'valid':
        session.valid_files += 1
    else:
        session.corrupted_files += 1
    session.save()

    return media_obj


def process_uploaded_files(user, uploaded_files, source_type='upload', source_label='Manual Upload') -> ScanSession:
    session = ScanSession.objects.create(
        user=user,
        source_type=source_type,
        source_label=source_label,
        status='running',
        total_files=len(uploaded_files),
    )

    temp_dir = Path(settings.MEDIA_ROOT) / 'temp' / f'user_{user.id}'
    temp_dir.mkdir(parents=True, exist_ok=True)

    try:
        for f in uploaded_files:
            session.refresh_from_db()
            if session.status == 'cancelled':
                break

            if f.size > settings.MAX_UPLOAD_SIZE_BYTES:
                session.processed_files += 1
                session.corrupted_files += 1
                session.save()
                continue

            safe_name = Path(f.name).name
            temp_file = temp_dir / f"{uuid.uuid4().hex}_{safe_name}"
            with open(temp_file, 'wb') as out:
                for chunk in f.chunks():
                    out.write(chunk)

            try:
                _register_file(
                    user=user,
                    session=session,
                    original_name=safe_name,
                    source_path='manual_upload',
                    temp_or_src_path=temp_file,
                    is_backup_copy=False,
                )
            finally:
                if temp_file.exists():
                    temp_file.unlink(missing_ok=True)

        dups = rebuild_duplicate_groups_for_user(user)
        session.duplicate_files = dups
        if session.status != 'cancelled':
            session.status = 'completed'
        session.completed_at = timezone.now()
        session.save()
    except Exception as exc:
        logger.exception('Upload scan failed: %s', exc)
        session.status = 'failed'
        session.error_message = str(exc)
        session.completed_at = timezone.now()
        session.save()

    return session


def scan_local_folder(user, folder_path_str: str, source_type='local_folder') -> ScanSession:
    target = Path(folder_path_str).expanduser()
    if not target.exists() or not target.is_dir():
        return ScanSession.objects.create(
            user=user,
            source_type=source_type,
            source_label=folder_path_str[:255],
            status='failed',
            error_message='Selected folder does not exist or is not accessible.',
            completed_at=timezone.now(),
        )

    if is_restricted_system_path(target):
        return ScanSession.objects.create(
            user=user,
            source_type=source_type,
            source_label=folder_path_str[:255],
            status='failed',
            error_message='Scanning restricted system directories is not permitted.',
            completed_at=timezone.now(),
        )

    allowed_exts = settings.ALLOWED_IMAGE_EXTENSIONS | settings.ALLOWED_VIDEO_EXTENSIONS
    max_depth = getattr(user.profile, 'scan_max_depth', 5)
    discovered: list[Path] = []
    base_parts = len(target.resolve().parts)

    for root, dirs, files in os.walk(target):
        current_depth = len(Path(root).resolve().parts) - base_parts
        if current_depth >= max_depth:
            dirs[:] = []
        for name in files:
            p = Path(root) / name
            if p.suffix.lower() in allowed_exts:
                if p.stat().st_size <= settings.MAX_UPLOAD_SIZE_BYTES:
                    discovered.append(p)

    session = ScanSession.objects.create(
        user=user,
        source_type=source_type,
        source_label=str(target)[:255],
        status='running',
        total_files=len(discovered),
    )

    try:
        for file_path in discovered:
            session.refresh_from_db()
            if session.status == 'cancelled':
                break
            _register_file(
                user=user,
                session=session,
                original_name=file_path.name,
                source_path=str(file_path),
                temp_or_src_path=file_path,
                is_backup_copy=(source_type == 'backup'),
            )

        session.duplicate_files = rebuild_duplicate_groups_for_user(user)
        if session.status != 'cancelled':
            session.status = 'completed'
        session.completed_at = timezone.now()
        session.save()
    except Exception as exc:
        logger.exception('Folder scan failed: %s', exc)
        session.status = 'failed'
        session.error_message = str(exc)
        session.completed_at = timezone.now()
        session.save()

    return session


def scan_backup_archive(user, archive_file) -> ScanSession:
    """Safely extract and scan a user-provided ZIP backup archive (ZipSlip-protected)."""
    temp_root = Path(settings.MEDIA_ROOT) / 'temp' / f'user_{user.id}' / f'zip_{uuid.uuid4().hex}'
    temp_root.mkdir(parents=True, exist_ok=True)
    zip_path = temp_root / 'backup.zip'

    try:
        if archive_file.size > settings.MAX_UPLOAD_SIZE_BYTES:
            raise ValueError(f'Archive exceeds maximum limit of {settings.MAX_UPLOAD_SIZE_MB} MB.')

        with open(zip_path, 'wb') as out:
            for chunk in archive_file.chunks():
                out.write(chunk)

        extract_dir = temp_root / 'extracted'
        extract_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_path, 'r') as zf:
            for member in zf.infolist():
                if member.is_dir():
                    continue
                target_member = (extract_dir / member.filename).resolve()
                if not str(target_member).startswith(str(extract_dir.resolve())):
                    raise ValueError('Unsafe archive path detected (path traversal blocked).')
                if member.file_size > settings.MAX_UPLOAD_SIZE_BYTES:
                    continue
                target_member.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member) as src, open(target_member, 'wb') as dst:
                    shutil.copyfileobj(src, dst)

        session = scan_local_folder(user, str(extract_dir), source_type='backup')
        session.source_label = Path(archive_file.name).name[:255]
        session.save()
        return session
    except Exception as exc:
        return ScanSession.objects.create(
            user=user,
            source_type='backup',
            source_label=Path(archive_file.name).name[:255],
            status='failed',
            error_message=str(exc),
            completed_at=timezone.now(),
        )
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)
