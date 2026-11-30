from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render

from duplicate_detector.models import DuplicateMember
from media_analyzer.models import FileIntegrityResult
from scanner.models import ScanSession, ScannedMediaFile


def landing_view(request):
    return render(request, 'dashboard/landing.html', {'hide_sidebar': True})


@login_required
def home_view(request):
    user_files = ScannedMediaFile.objects.filter(user=request.user)
    total_scanned = user_files.count()
    photos_found = user_files.filter(media_type='image').count()
    videos_found = user_files.filter(media_type='video').count()

    valid_files = FileIntegrityResult.objects.filter(
        media_file__user=request.user,
        status='valid',
    ).count()
    corrupted_files = FileIntegrityResult.objects.filter(
        media_file__user=request.user,
        status__in=['corrupted', 'partially_readable', 'unsupported'],
    ).count()
    duplicate_files = DuplicateMember.objects.filter(
        group__user=request.user,
    ).values('media_file_id').distinct().count()

    recent_scans = ScanSession.objects.filter(user=request.user)[:6]

    source_counts_qs = (
        ScanSession.objects.filter(user=request.user)
        .values('source_type')
        .annotate(count=Count('id'))
    )
    source_map = {row['source_type']: row['count'] for row in source_counts_qs}

    stats = {
        'total_scanned': total_scanned,
        'photos_found': photos_found,
        'videos_found': videos_found,
        'valid_files': valid_files,
        'corrupted_files': corrupted_files,
        'duplicate_files': duplicate_files,
    }

    return render(
        request,
        'dashboard/home.html',
        {
            'stats': stats,
            'recent_scans': recent_scans,
            'source_map': source_map,
        },
    )
