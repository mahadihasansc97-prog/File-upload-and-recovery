from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import ScanSession
from .services import process_uploaded_files, scan_backup_archive, scan_local_folder


@login_required
def index_view(request):
    recent_scans = ScanSession.objects.filter(user=request.user)[:10]
    prefill_folder = request.session.pop('last_imported_folder', '')
    return render(
        request,
        'scanner/index.html',
        {
            'recent_scans': recent_scans,
            'prefill_folder': prefill_folder,
        },
    )


@login_required
@require_POST
def upload_scan_view(request):
    files = request.FILES.getlist('media_files')
    if not files:
        messages.error(request, 'Please select at least one photo or video file to upload.')
        return redirect('scanner:index')

    session = process_uploaded_files(request.user, files)
    messages.success(
        request,
        f"Scan #{session.id} finished ({session.get_status_display()}): "
        f"{session.photos_found} photos, {session.videos_found} videos.",
    )
    return redirect('scanner:index')


@login_required
@require_POST
def folder_scan_view(request):
    folder_path = request.POST.get('folder_path', '').strip()
    source_type = request.POST.get('source_type', 'local_folder')
    if source_type not in ('local_folder', 'sdcard', 'adb'):
        source_type = 'local_folder'

    if not folder_path:
        messages.error(request, 'Please enter an accessible folder or SD card path.')
        return redirect('scanner:index')

    session = scan_local_folder(request.user, folder_path, source_type=source_type)
    if session.status == 'failed':
        messages.error(request, f"Scan failed: {session.error_message}")
    else:
        messages.success(
            request,
            f"Folder scan #{session.id} completed: {session.total_files} files processed.",
        )
    return redirect('scanner:index')


@login_required
@require_POST
def backup_scan_view(request):
    archive = request.FILES.get('backup_archive')
    if not archive:
        messages.error(request, 'Please select a .zip backup archive.')
        return redirect('scanner:index')

    session = scan_backup_archive(request.user, archive)
    if session.status == 'failed':
        messages.error(request, f"Backup scan failed: {session.error_message}")
    else:
        messages.success(
            request,
            f"Backup archive scan #{session.id} completed: {session.total_files} media files found.",
        )
    return redirect('scanner:index')


@login_required
@require_POST
def cancel_scan_view(request, scan_id):
    session = get_object_or_404(ScanSession, id=scan_id, user=request.user)
    if session.status in ('pending', 'running'):
        session.status = 'cancelled'
        session.completed_at = timezone.now()
        session.save()
        messages.info(request, f'Scan #{session.id} has been safely cancelled.')
    return redirect('scanner:index')


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def scan_progress_api(request, scan_id):
    session = get_object_or_404(ScanSession, id=scan_id, user=request.user)
    return Response({
        'id': session.id,
        'status': session.status,
        'progress_percent': session.progress_percent,
        'total_files': session.total_files,
        'processed_files': session.processed_files,
        'photos_found': session.photos_found,
        'videos_found': session.videos_found,
        'valid_files': session.valid_files,
        'corrupted_files': session.corrupted_files,
    })
