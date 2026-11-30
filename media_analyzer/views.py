from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.contrib import messages

from scanner.models import ScannedMediaFile
from .models import FileIntegrityResult, MediaMetadata
from .services import analyze_media_file


@login_required
def integrity_view(request):
    status_filter = request.GET.get('status', '').strip()
    results = FileIntegrityResult.objects.filter(
        media_file__user=request.user
    ).select_related('media_file').order_by('-checked_at')

    if status_filter:
        results = results.filter(status=status_filter)

    return render(
        request,
        'analyzer/integrity.html',
        {
            'results': results[:100],
            'status_filter': status_filter,
        },
    )


@login_required
def metadata_view(request):
    selected_id = request.GET.get('file_id')
    files = ScannedMediaFile.objects.filter(user=request.user).select_related('metadata', 'integrity')[:100]
    selected_file = None
    if selected_id:
        selected_file = get_object_or_404(ScannedMediaFile, id=selected_id, user=request.user)
    elif files:
        selected_file = files[0]

    return render(
        request,
        'analyzer/metadata.html',
        {
            'files': files,
            'selected_file': selected_file,
        },
    )


@login_required
@require_POST
def recheck_file_view(request, file_id):
    media_file = get_object_or_404(ScannedMediaFile, id=file_id, user=request.user)
    analyze_media_file(media_file)
    messages.success(request, f'Re-analyzed {media_file.original_filename} without modifying the original file.')
    return redirect('media_analyzer:integrity')
