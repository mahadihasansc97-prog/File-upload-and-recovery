from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from recovery.models import RecoveryExportRecord
from scanner.models import ScanSession
from .models import GeneratedReport
from .services import generate_pdf_report


@login_required
def index_view(request):
    reports = GeneratedReport.objects.filter(user=request.user)
    scans = ScanSession.objects.filter(user=request.user)[:20]
    exports = RecoveryExportRecord.objects.filter(user=request.user).select_related('media_file')[:20]
    return render(
        request,
        'reports/index.html',
        {
            'reports': reports,
            'scans': scans,
            'exports': exports,
        },
    )


@login_required
def history_view(request):
    scans = ScanSession.objects.filter(user=request.user)
    exports = RecoveryExportRecord.objects.filter(user=request.user).select_related('media_file')[:50]
    return render(
        request,
        'reports/history.html',
        {
            'scans': scans,
            'exports': exports,
        },
    )


@login_required
@require_POST
def create_report_view(request):
    scan_id = request.POST.get('scan_id', '').strip()
    scan_session = None
    if scan_id.isdigit():
        scan_session = get_object_or_404(ScanSession, id=int(scan_id), user=request.user)

    report = generate_pdf_report(request.user, scan_session=scan_session)
    messages.success(request, f'Generated PDF report "{report.title}".')
    return redirect('reports:index')


@login_required
def download_report_view(request, report_id):
    report = get_object_or_404(GeneratedReport, id=report_id, user=request.user)
    return FileResponse(report.pdf_file.open('rb'), as_attachment=True, filename=f'deeprecover_report_{report.id}.pdf')
