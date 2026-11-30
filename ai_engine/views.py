from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import AnalysisResult, FeasibilityAssessment
from .services import evaluate_recovery_feasibility


@login_required
def index_view(request):
    results = AnalysisResult.objects.filter(
        media_file__user=request.user
    ).select_related('media_file').order_by('-analyzed_at')[:100]
    return render(request, 'ai_engine/index.html', {'results': results})


@login_required
def feasibility_view(request):
    latest = None
    if request.method == 'POST':
        storage_source = request.POST.get('storage_source', 'android_internal')
        android_version = request.POST.get('android_version', '').strip()
        has_backup = request.POST.get('has_backup') == 'on'
        is_accessible = request.POST.get('is_accessible') == 'on'
        is_sdcard = request.POST.get('is_sdcard') == 'on' or storage_source == 'sd_card'
        is_damaged = request.POST.get('is_damaged') == 'on'

        category, explanation = evaluate_recovery_feasibility(
            storage_source=storage_source,
            android_version=android_version,
            has_backup=has_backup,
            is_accessible=is_accessible,
            is_sdcard=is_sdcard,
            is_damaged=is_damaged,
        )
        latest = FeasibilityAssessment.objects.create(
            user=request.user,
            storage_source=storage_source,
            android_version=android_version,
            has_backup=has_backup,
            is_accessible=is_accessible,
            is_sdcard=is_sdcard,
            is_damaged=is_damaged,
            category=category,
            explanation=explanation,
        )

    history = FeasibilityAssessment.objects.filter(user=request.user)[:10]
    return render(
        request,
        'ai_engine/feasibility.html',
        {
            'latest': latest,
            'history': history,
            'storage_choices': FeasibilityAssessment.STORAGE_CHOICES,
        },
    )
