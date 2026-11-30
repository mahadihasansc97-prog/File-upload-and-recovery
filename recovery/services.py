import io
import shutil
import zipfile
from pathlib import Path
from django.conf import settings

from .models import RecoveryExportRecord


def _safe_export_dir(user, subfolder: str = '') -> Path:
    """Resolve a safe user-isolated export directory preventing path traversal."""
    base = (Path(settings.MEDIA_ROOT) / 'exports' / f'user_{user.id}').resolve()
    clean_sub = ''.join(c for c in subfolder if c.isalnum() or c in ('-', '_')).strip()
    target = (base / clean_sub).resolve() if clean_sub else base
    if not str(target).startswith(str(base)):
        target = base
    target.mkdir(parents=True, exist_ok=True)
    return target


def export_media_files_to_folder(user, media_files, subfolder: str = '') -> list[RecoveryExportRecord]:
    """Copy accessible media files to the user's export folder without modifying originals."""
    dest_dir = _safe_export_dir(user, subfolder)
    records = []

    for mf in media_files:
        safe_name = Path(mf.original_filename).name
        target_path = dest_dir / safe_name
        if target_path.exists():
            stem = target_path.stem
            suffix = target_path.suffix
            target_path = dest_dir / f"{stem}_{mf.id}{suffix}"

        try:
            shutil.copy2(mf.stored_file.path, target_path)
            rec = RecoveryExportRecord.objects.create(
                user=user,
                media_file=mf,
                export_destination=str(dest_dir),
                exported_filename=target_path.name,
                status='exported',
                notes='Backup copy exported' if mf.is_backup_copy else 'Accessible media exported',
            )
        except Exception as exc:
            rec = RecoveryExportRecord.objects.create(
                user=user,
                media_file=mf,
                export_destination=str(dest_dir),
                exported_filename=safe_name,
                status='failed',
                notes=str(exc),
            )
        records.append(rec)

    return records


def build_export_zip(user, media_files) -> io.BytesIO:
    """Bundle selected accessible files into an in-memory ZIP and log export records."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for mf in media_files:
            arcname = f"{mf.id}_{Path(mf.original_filename).name}"
            try:
                zf.write(mf.stored_file.path, arcname=arcname)
                RecoveryExportRecord.objects.create(
                    user=user,
                    media_file=mf,
                    export_destination='browser_zip_download',
                    exported_filename=arcname,
                    status='exported',
                    notes='Downloaded via ZIP export',
                )
            except Exception as exc:
                RecoveryExportRecord.objects.create(
                    user=user,
                    media_file=mf,
                    export_destination='browser_zip_download',
                    exported_filename=arcname,
                    status='failed',
                    notes=str(exc),
                )
    buf.seek(0)
    return buf
