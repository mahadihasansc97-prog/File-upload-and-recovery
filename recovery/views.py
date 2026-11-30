from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from scanner.models import ScannedMediaFile
from .models import RecoveryExportRecord
from .services import build_export_zip, export_media_files_to_folder


def _filter_media(request, media_type: str):
    qs = ScannedMediaFile.objects.filter(
        user=request.user,
        media_type=media_type,
    ).select_related('integrity', 'metadata')

    q = request.GET.get('q', '').strip()
    fmt = request.GET.get('format', '').strip().upper()
    min_kb = request.GET.get('min_kb', '').strip()
    max_kb = request.GET.get('max_kb', '').strip()
    date_from = request.GET.get('date_from', '').strip()

    if q:
        qs = qs.filter(original_filename__icontains=q)
    if fmt:
        qs = qs.filter(detected_format__iexact=fmt)
    if min_kb.isdigit():
        qs = qs.filter(file_size__gte=int(min_kb) * 1024)
    if max_kb.isdigit():
        qs = qs.filter(file_size__lte=int(max_kb) * 1024)
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)

    return qs, {'q': q, 'format': fmt, 'min_kb': min_kb, 'max_kb': max_kb, 'date_from': date_from}


@login_required
def photos_view(request):
    photos, filters = _filter_media(request, 'image')
    export_history = RecoveryExportRecord.objects.filter(
        user=request.user,
        media_file__media_type='image',
    ).select_related('media_file')[:15]

    return render(
        request,
        'recovery/photos.html',
        {
            'photos': photos[:120],
            'filters': filters,
            'export_history': export_history,
            'formats': ['JPEG', 'PNG', 'WEBP', 'GIF', 'BMP', 'TIFF'],
        },
    )


@login_required
def videos_view(request):
    videos, filters = _filter_media(request, 'video')
    export_history = RecoveryExportRecord.objects.filter(
        user=request.user,
        media_file__media_type='video',
    ).select_related('media_file')[:15]

    return render(
        request,
        'recovery/videos.html',
        {
            'videos': videos[:120],
            'filters': filters,
            'export_history': export_history,
            'formats': ['MP4', 'MOV', 'AVI', 'MKV', '3GP'],
        },
    )


@login_required
@require_POST
def export_selected_view(request):
    file_ids = request.POST.getlist('file_ids')
    action = request.POST.get('export_action', 'folder')
    redirect_to = request.POST.get('next_page', 'recovery:photos')

    if not file_ids:
        messages.error(request, 'Please select at least one file to export.')
        return redirect(redirect_to)

    selected = ScannedMediaFile.objects.filter(user=request.user, id__in=file_ids)
    if not selected.exists():
        messages.error(request, 'No valid accessible files were selected.')
        return redirect(redirect_to)

    if action == 'zip':
        zip_buf = build_export_zip(request.user, selected)
        response = HttpResponse(zip_buf.getvalue(), content_type='application/zip')
        response['Content-Disposition'] = 'attachment; filename="deeprecover_export.zip"'
        return response

    subfolder = getattr(request.user.profile, 'default_export_directory', '')
    records = export_media_files_to_folder(request.user, selected, subfolder=subfolder)
    ok_count = sum(1 for r in records if r.status == 'exported')
    messages.success(
        request,
        f'Safely exported {ok_count} of {len(records)} selected file(s) without altering originals.',
    )
    return redirect(redirect_to)
